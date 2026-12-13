"""OpenAI-compatible chat backend configured through environment variables."""

from __future__ import annotations

import logging
import random
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from os import getenv
from urllib.parse import urlparse

import httpx

from rag_ci_eval.backends import BackendError, ConfigurationError
from rag_ci_eval.schema import ModelAnswer, PromptSpec

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_TIMEOUT_S = 60.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_CONCURRENCY = 4
DEFAULT_BACKOFF_BASE_S = 1.0
DEFAULT_TEMPERATURE = 0.0
MAX_RETRY_AFTER_S = 60.0
_RETRY_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
# Values that mean "omit temperature entirely" — needed for endpoints whose
# models (e.g. OpenAI reasoning models) reject an explicit temperature.
_UNSET_TEMPERATURE_VALUES = frozenset({"none", "unset"})


@dataclass(frozen=True)
class OpenAIConfig:
    """Connection settings for any OpenAI-compatible chat endpoint."""

    base_url: str = DEFAULT_BASE_URL
    api_key: str = ""
    model: str = DEFAULT_MODEL
    timeout_s: float = DEFAULT_TIMEOUT_S
    max_retries: int = DEFAULT_MAX_RETRIES
    concurrency: int = DEFAULT_CONCURRENCY
    backoff_base_s: float = DEFAULT_BACKOFF_BASE_S
    temperature: float | None = DEFAULT_TEMPERATURE

    @classmethod
    def from_env(cls) -> OpenAIConfig:
        def _float(name: str, default: float) -> float:
            raw = getenv(name)
            if raw is None or raw == "":
                return default
            try:
                return float(raw)
            except ValueError as err:
                raise ConfigurationError(f"{name} must be a number, got {raw!r}") from err

        def _int(name: str, default: int) -> int:
            raw = getenv(name)
            if raw is None or raw == "":
                return default
            try:
                return int(raw)
            except ValueError as err:
                raise ConfigurationError(f"{name} must be an integer, got {raw!r}") from err

        raw_temperature = getenv("LLM_TEMPERATURE")
        temperature: float | None
        if raw_temperature is not None and raw_temperature.strip().casefold() in (
            _UNSET_TEMPERATURE_VALUES
        ):
            temperature = None
        else:
            temperature = _float("LLM_TEMPERATURE", DEFAULT_TEMPERATURE)

        return cls(
            base_url=getenv("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            api_key=getenv("LLM_API_KEY", ""),
            model=getenv("LLM_MODEL", DEFAULT_MODEL),
            timeout_s=_float("LLM_TIMEOUT_S", DEFAULT_TIMEOUT_S),
            max_retries=_int("LLM_MAX_RETRIES", DEFAULT_MAX_RETRIES),
            concurrency=_int("LLM_CONCURRENCY", DEFAULT_CONCURRENCY),
            backoff_base_s=_float("LLM_BACKOFF_BASE_S", DEFAULT_BACKOFF_BASE_S),
            temperature=temperature,
        )


class OpenAIBackend:
    """Minimal chat-completions client with timeout, retries and bounded sharing.

    ``transport`` exists so tests can inject an ``httpx.MockTransport``; it is
    ``None`` in normal use.
    """

    def __init__(self, config: OpenAIConfig, transport: httpx.BaseTransport | None = None) -> None:
        if not config.api_key:
            raise ConfigurationError(
                "LLM_API_KEY is not set. Export it (or point LLM_BASE_URL at your endpoint) "
                "before using --backend openai."
            )
        if config.max_retries < 1:
            raise ValueError(f"max_retries must be at least 1, got {config.max_retries}")
        if config.concurrency < 1:
            raise ValueError(f"concurrency must be at least 1, got {config.concurrency}")
        self.name = config.model
        self.concurrency = config.concurrency
        self._config = config
        self._jitter = random.Random()
        self._served_models: set[str] = set()
        self._served_models_lock = threading.Lock()
        self._client = httpx.Client(
            base_url=config.base_url,
            timeout=config.timeout_s,
            transport=transport,
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
        )

    def provenance(self) -> dict[str, object]:
        """Reproduction metadata about the endpoint this backend targets."""
        return {
            "model": self._config.model,
            "served_models": self.served_models(),
            "base_url_host": urlparse(self._config.base_url).hostname,
            "temperature": self._config.temperature,
        }

    def answer(self, prompt: PromptSpec) -> ModelAnswer:
        payload: dict[str, object] = {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": prompt.system_prompt},
                {"role": "user", "content": prompt.user_prompt},
            ],
        }
        if self._config.temperature is not None:
            payload["temperature"] = self._config.temperature
        last_error: Exception | None = None
        for attempt in range(self._config.max_retries):
            retry_after: float | None = None
            try:
                response = self._client.post("/chat/completions", json=payload)
            except httpx.HTTPError as err:
                last_error = err
                logger.warning(
                    "Transport error for %s (attempt %d/%d): %s",
                    prompt.evaluation_id,
                    attempt + 1,
                    self._config.max_retries,
                    err,
                )
            else:
                if response.status_code == 200:
                    try:
                        body: dict[str, object] = response.json()
                    except ValueError:
                        # Some proxies/gateways return HTML or truncated bodies
                        # with HTTP 200; treat that as retryable, not fatal.
                        last_error = BackendError(
                            f"HTTP 200 carried a non-JSON body for "
                            f"{prompt.evaluation_id}: {response.text[:200]}"
                        )
                        logger.warning(
                            "Non-JSON 200 response for %s (attempt %d/%d)",
                            prompt.evaluation_id,
                            attempt + 1,
                            self._config.max_retries,
                        )
                    else:
                        self._note_served_model(body)
                        return ModelAnswer(
                            text=self._extract_content(body, prompt.evaluation_id),
                            model=self._served_model(body),
                        )
                elif response.status_code not in _RETRY_STATUS_CODES:
                    raise BackendError(
                        f"Endpoint returned HTTP {response.status_code} for "
                        f"{prompt.evaluation_id}: {response.text[:200]}"
                    )
                else:
                    last_error = BackendError(f"HTTP {response.status_code}: {response.text[:200]}")
                    logger.warning(
                        "Retryable HTTP %d for %s (attempt %d/%d)",
                        response.status_code,
                        prompt.evaluation_id,
                        attempt + 1,
                        self._config.max_retries,
                    )
                    retry_after = self._retry_after_seconds(response)
            if attempt + 1 < self._config.max_retries:
                if retry_after is not None:
                    time.sleep(min(retry_after, MAX_RETRY_AFTER_S))
                else:
                    self._sleep_backoff(attempt)
        raise BackendError(
            f"Giving up on {prompt.evaluation_id} after "
            f"{self._config.max_retries} attempts: {last_error}"
        )

    def _extract_content(self, body: dict[str, object], evaluation_id: str) -> str:
        try:
            choices = body["choices"]
            if not isinstance(choices, list) or not choices:
                raise KeyError("choices")
            message = choices[0]["message"]
            content = message["content"]
            if not isinstance(content, str):
                raise KeyError("content")
        except (KeyError, TypeError, IndexError) as err:
            raise BackendError(
                f"Malformed chat-completions response for {evaluation_id}: {body!r:.200}"
            ) from err
        return content

    def _served_model(self, body: dict[str, object]) -> str:
        """Prefer the model id the endpoint reports over the requested one."""
        served = body.get("model")
        return served if isinstance(served, str) and served else self.name

    def _note_served_model(self, body: dict[str, object]) -> None:
        """Remember the model id the endpoint reports, for run provenance."""
        served = body.get("model")
        if isinstance(served, str) and served:
            with self._served_models_lock:
                self._served_models.add(served)

    def served_models(self) -> list[str]:
        """Model ids the endpoint has reported serving so far, sorted."""
        with self._served_models_lock:
            return sorted(self._served_models)

    @staticmethod
    def _retry_after_seconds(response: httpx.Response) -> float | None:
        """Parse a ``Retry-After`` header (delay-seconds or HTTP-date)."""
        raw = response.headers.get("Retry-After")
        if raw is None:
            return None
        raw = raw.strip()
        try:
            return max(0.0, float(raw))
        except ValueError:
            pass
        try:
            when = parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            return None
        return max(0.0, (when - datetime.now(UTC)).total_seconds())

    def _sleep_backoff(self, attempt: int) -> None:
        delay = self._config.backoff_base_s * (2**attempt)
        delay += self._jitter.uniform(0.0, 0.25 * max(delay, 0.001))
        time.sleep(max(delay, 0.0))

    def close(self) -> None:
        self._client.close()
