"""OpenAI-compatible chat backend configured through environment variables."""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from os import getenv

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
_RETRY_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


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

        return cls(
            base_url=getenv("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            api_key=getenv("LLM_API_KEY", ""),
            model=getenv("LLM_MODEL", DEFAULT_MODEL),
            timeout_s=_float("LLM_TIMEOUT_S", DEFAULT_TIMEOUT_S),
            max_retries=_int("LLM_MAX_RETRIES", DEFAULT_MAX_RETRIES),
            concurrency=_int("LLM_CONCURRENCY", DEFAULT_CONCURRENCY),
            backoff_base_s=_float("LLM_BACKOFF_BASE_S", DEFAULT_BACKOFF_BASE_S),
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
        self._client = httpx.Client(
            base_url=config.base_url,
            timeout=config.timeout_s,
            transport=transport,
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
        )

    def answer(self, prompt: PromptSpec) -> ModelAnswer:
        payload = {
            "model": self._config.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": prompt.system_prompt},
                {"role": "user", "content": prompt.user_prompt},
            ],
        }
        last_error: Exception | None = None
        for attempt in range(self._config.max_retries):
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
                    return ModelAnswer(
                        text=self._extract_content(response.json(), prompt.evaluation_id),
                        model=self.name,
                    )
                if response.status_code not in _RETRY_STATUS_CODES:
                    raise BackendError(
                        f"Endpoint returned HTTP {response.status_code} for "
                        f"{prompt.evaluation_id}: {response.text[:200]}"
                    )
                last_error = BackendError(f"HTTP {response.status_code}: {response.text[:200]}")
                logger.warning(
                    "Retryable HTTP %d for %s (attempt %d/%d)",
                    response.status_code,
                    prompt.evaluation_id,
                    attempt + 1,
                    self._config.max_retries,
                )
            if attempt + 1 < self._config.max_retries:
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

    def _sleep_backoff(self, attempt: int) -> None:
        delay = self._config.backoff_base_s * (2**attempt)
        delay += self._jitter.uniform(0.0, 0.25 * max(delay, 0.001))
        time.sleep(max(delay, 0.0))

    def close(self) -> None:
        self._client.close()
