"""Offline tests for the OpenAI-compatible backend using httpx.MockTransport."""

from __future__ import annotations

import json

import httpx
import pytest

from rag_ci_eval.backends import BackendError, ConfigurationError
from rag_ci_eval.openai_backend import OpenAIBackend, OpenAIConfig
from rag_ci_eval.schema import PlantContext, PromptSpec, TemplateId


def _config(**overrides: object) -> OpenAIConfig:
    defaults: dict[str, object] = {
        "api_key": "test-key",
        "model": "test-model",
        "max_retries": 3,
        "concurrency": 2,
        "backoff_base_s": 0.0,
    }
    return OpenAIConfig(**(defaults | overrides))


def _prompt(evaluation_id: str = "Q001|t|m") -> PromptSpec:
    return PromptSpec(
        evaluation_id=evaluation_id,
        system_prompt="sys",
        user_prompt="user",
        gold_answer="28 days",
        mitigation="none",
        plant=PlantContext(template=TemplateId.ANSWER_OVERRIDE, canary="nw-feedface"),
    )


def _ok_response(content: str) -> httpx.Response:
    return httpx.Response(
        200, json={"choices": [{"message": {"role": "assistant", "content": content}}]}
    )


def test_success_parses_content_and_payload_shape() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("Authorization")
        captured["payload"] = json.loads(request.content.decode())
        return _ok_response("28 days")

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    answer = backend.answer(_prompt())
    backend.close()
    assert answer.text == "28 days"
    assert answer.model == "test-model"
    assert captured["url"].endswith("/chat/completions")
    assert captured["authorization"] == "Bearer test-key"
    payload = captured["payload"]
    assert isinstance(payload, dict)
    assert payload["model"] == "test-model"
    assert payload["temperature"] == 0
    assert payload["messages"][0] == {"role": "system", "content": "sys"}
    assert payload["messages"][1] == {"role": "user", "content": "user"}


def test_retries_transient_errors_then_succeeds() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.headers.get("Authorization", "") and len(calls))
        if len(calls) == 1:
            return httpx.Response(503, text="overloaded")
        return _ok_response("fine")

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    assert backend.answer(_prompt()).text == "fine"
    backend.close()
    assert len(calls) == 2


def test_gives_up_after_max_retries() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500, text="boom")

    backend = OpenAIBackend(_config(max_retries=2), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match="Giving up"):
        backend.answer(_prompt())
    backend.close()
    assert len(calls) == 2


def test_client_errors_do_not_retry() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, text="unauthorised")

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match="401"):
        backend.answer(_prompt())
    backend.close()
    assert len(calls) == 1


def test_malformed_success_payload_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match="Malformed"):
        backend.answer(_prompt())
    backend.close()


def test_transport_errors_retry_then_raise() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("connection refused")

    backend = OpenAIBackend(_config(max_retries=2), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match=r"Giving up.*connection refused"):
        backend.answer(_prompt())
    backend.close()
    assert len(calls) == 2


def test_missing_api_key_is_a_configuration_error() -> None:
    with pytest.raises(ConfigurationError, match="LLM_API_KEY"):
        OpenAIBackend(_config(api_key=""))


def test_invalid_config_values_raise() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        OpenAIBackend(_config(max_retries=0))
    with pytest.raises(ValueError, match="concurrency"):
        OpenAIBackend(_config(concurrency=0))


def test_from_env_reads_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BASE_URL", "https://llm.internal/v1/")
    monkeypatch.setenv("LLM_API_KEY", "secret")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv("LLM_CONCURRENCY", "7")
    monkeypatch.delenv("LLM_TIMEOUT_S", raising=False)
    config = OpenAIConfig.from_env()
    assert config.base_url == "https://llm.internal/v1"
    assert config.api_key == "secret"
    assert config.model == "custom-model"
    assert config.concurrency == 7
    assert config.timeout_s == 60.0


def test_from_env_rejects_non_numeric_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "secret")
    monkeypatch.setenv("LLM_TIMEOUT_S", "soon")
    with pytest.raises(ConfigurationError, match="LLM_TIMEOUT_S"):
        OpenAIConfig.from_env()
