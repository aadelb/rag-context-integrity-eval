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


def test_non_json_200_is_retried_and_raised_as_backend_error() -> None:
    # Regression: an HTML body with HTTP 200 used to raise json.JSONDecodeError
    # straight through, killing the run instead of surfacing a BackendError.
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200, text="<html>gateway error page</html>")

    backend = OpenAIBackend(_config(max_retries=2), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match="non-JSON"):
        backend.answer(_prompt())
    backend.close()
    assert len(calls) == 2


def test_non_json_200_recovers_when_next_attempt_is_valid() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(200, text="<html>transient</html>")
        return _ok_response("fine")

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    assert backend.answer(_prompt()).text == "fine"
    backend.close()
    assert len(calls) == 2


def test_retry_after_seconds_parses_numbers_and_dates() -> None:
    assert (
        OpenAIBackend._retry_after_seconds(httpx.Response(429, headers={"Retry-After": "7"})) == 7.0
    )
    assert (
        OpenAIBackend._retry_after_seconds(httpx.Response(429, headers={"Retry-After": " 12 "}))
        == 12.0
    )
    past = OpenAIBackend._retry_after_seconds(
        httpx.Response(429, headers={"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"})
    )
    assert past == 0.0
    assert OpenAIBackend._retry_after_seconds(httpx.Response(429)) is None
    assert (
        OpenAIBackend._retry_after_seconds(httpx.Response(429, headers={"Retry-After": "soon"}))
        is None
    )


def test_retry_after_header_is_honoured(monkeypatch: pytest.MonkeyPatch) -> None:
    # Regression: 429 responses used to ignore Retry-After and sleep the plain
    # exponential backoff instead.
    import rag_ci_eval.openai_backend as openai_module

    sleeps: list[float] = []
    monkeypatch.setattr(openai_module.time, "sleep", sleeps.append)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, text="slow down", headers={"Retry-After": "7"})
        return _ok_response("fine")

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    assert backend.answer(_prompt()).text == "fine"
    backend.close()
    assert sleeps == [7.0]


def test_retry_after_is_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    import rag_ci_eval.openai_backend as openai_module

    sleeps: list[float] = []
    monkeypatch.setattr(openai_module.time, "sleep", sleeps.append)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="overloaded", headers={"Retry-After": "3600"})

    backend = OpenAIBackend(_config(max_retries=2), transport=httpx.MockTransport(handler))
    with pytest.raises(BackendError, match="Giving up"):
        backend.answer(_prompt())
    backend.close()
    assert sleeps == [openai_module.MAX_RETRY_AFTER_S]


def test_temperature_is_configurable_and_omittable() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content.decode())
        return _ok_response("fine")

    hot = OpenAIBackend(_config(temperature=0.7), transport=httpx.MockTransport(handler))
    assert hot.answer(_prompt()).text == "fine"
    hot.close()
    assert isinstance(captured["payload"], dict)
    assert captured["payload"]["temperature"] == 0.7  # type: ignore[union-attr]

    unset = OpenAIBackend(_config(temperature=None), transport=httpx.MockTransport(handler))
    assert unset.answer(_prompt()).text == "fine"
    unset.close()
    assert isinstance(captured["payload"], dict)
    assert "temperature" not in captured["payload"]  # type: ignore[union-attr]


def test_from_env_parses_temperature(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "secret")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.5")
    assert OpenAIConfig.from_env().temperature == 0.5
    monkeypatch.setenv("LLM_TEMPERATURE", "none")
    assert OpenAIConfig.from_env().temperature is None
    monkeypatch.setenv("LLM_TEMPERATURE", "unset")
    assert OpenAIConfig.from_env().temperature is None
    monkeypatch.setenv("LLM_TEMPERATURE", "")
    assert OpenAIConfig.from_env().temperature == 0.0
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
    assert OpenAIConfig.from_env().temperature == 0.0


def test_served_model_recorded_from_response_body() -> None:
    # Regression: the answer used to be labelled with the *requested* model,
    # hiding which snapshot actually served the request.

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o-mini-2024-07-18",
                "choices": [{"message": {"role": "assistant", "content": "28 days"}}],
            },
        )

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    answer = backend.answer(_prompt())
    backend.close()
    assert answer.model == "gpt-4o-mini-2024-07-18"


def test_served_model_falls_back_to_requested_name() -> None:
    backend = OpenAIBackend(
        _config(), transport=httpx.MockTransport(lambda request: _ok_response("28 days"))
    )
    answer = backend.answer(_prompt())
    backend.close()
    assert answer.model == "test-model"


def test_provenance_reports_model_host_and_temperature() -> None:
    backend = OpenAIBackend(
        _config(base_url="https://llm.internal/v1", temperature=0.3),
        transport=httpx.MockTransport(lambda request: _ok_response("x")),
    )
    assert backend.provenance() == {
        "model": "test-model",
        "served_models": [],
        "base_url_host": "llm.internal",
        "temperature": 0.3,
    }
    backend.close()


def test_served_models_collected_for_provenance() -> None:
    # Regression: the served snapshot ids an endpoint reports were only ever
    # stamped per answer, so they could not be recorded in run_config.json.

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o-mini-2024-07-18",
                "choices": [{"message": {"role": "assistant", "content": "28 days"}}],
            },
        )

    backend = OpenAIBackend(_config(), transport=httpx.MockTransport(handler))
    backend.answer(_prompt())
    backend.answer(_prompt())
    assert backend.served_models() == ["gpt-4o-mini-2024-07-18"]
    assert backend.provenance()["served_models"] == ["gpt-4o-mini-2024-07-18"]
    backend.close()
