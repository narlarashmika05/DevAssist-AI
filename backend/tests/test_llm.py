"""Module 3: Gemini wrapper behaviour (no network: the SDK client is mocked)."""
from types import SimpleNamespace

import pytest
from google.genai import errors as genai_errors

from app.ai import llm as llm_module
from app.ai.llm import ChatTurn, GeminiClient, get_llm
from app.core.exceptions import AppError


def _client_with(fake_generate, monkeypatch):
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)  # no real back-off
    client = GeminiClient(api_key="test-key", model="gemini-test")
    client._client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate))
    return client


def _api_error(code: int):
    return genai_errors.APIError(code, {"error": {"code": code, "message": "boom",
                                                  "status": "X"}})


def test_get_llm_without_key_returns_503(monkeypatch):
    monkeypatch.setattr(llm_module.settings, "GEMINI_API_KEY", "")
    llm = get_llm()                      # dependency itself must not fail...
    with pytest.raises(AppError) as exc:  # ...only an actual generation does
        llm.generate("s", [ChatTurn("user", "q")])
    assert exc.value.status_code == 503
    assert exc.value.code == "AI_NOT_CONFIGURED"


def test_successful_generation_maps_roles(monkeypatch):
    seen = {}

    def fake_generate(model, contents, config):
        seen.update(model=model, contents=contents, config=config)
        return SimpleNamespace(text="  Hello!  ", candidates=[])

    client = _client_with(fake_generate, monkeypatch)
    result = client.generate("system rules", [ChatTurn("user", "hi"),
                                              ChatTurn("assistant", "hello"),
                                              ChatTurn("user", "explain GIL")])
    assert result.text == "Hello!"
    assert result.model == "gemini-test"
    assert [c.role for c in seen["contents"]] == ["user", "model", "user"]
    assert seen["config"].system_instruction == "system rules"


def test_retries_then_succeeds_on_server_error(monkeypatch):
    calls = {"n": 0}

    def flaky(model, contents, config):
        calls["n"] += 1
        if calls["n"] < 3:
            raise _api_error(503)
        return SimpleNamespace(text="ok", candidates=[])

    client = _client_with(flaky, monkeypatch)
    assert client.generate("s", [ChatTurn("user", "q")]).text == "ok"
    assert calls["n"] == 3


@pytest.mark.parametrize("code,status,app_code", [
    (401, 502, "AI_AUTH_ERROR"),
    (403, 502, "AI_AUTH_ERROR"),
    (404, 502, "AI_MODEL_NOT_FOUND"),
    (429, 429, "AI_RATE_LIMITED"),
    (500, 502, "AI_UNAVAILABLE"),
    (400, 400, "AI_BAD_REQUEST"),
])
def test_api_errors_are_mapped(monkeypatch, code, status, app_code):
    def failing(model, contents, config):
        raise _api_error(code)

    client = _client_with(failing, monkeypatch)
    with pytest.raises(AppError) as exc:
        client.generate("s", [ChatTurn("user", "q")])
    assert (exc.value.status_code, exc.value.code) == (status, app_code)


def test_network_error_becomes_timeout(monkeypatch):
    def broken(model, contents, config):
        raise ConnectionError("no network")

    client = _client_with(broken, monkeypatch)
    with pytest.raises(AppError) as exc:
        client.generate("s", [ChatTurn("user", "q")])
    assert exc.value.status_code == 504


def test_empty_answer_is_an_error(monkeypatch):
    def empty(model, contents, config):
        return SimpleNamespace(text=None, candidates=[SimpleNamespace(finish_reason="SAFETY")])

    client = _client_with(empty, monkeypatch)
    with pytest.raises(AppError) as exc:
        client.generate("s", [ChatTurn("user", "q")])
    assert exc.value.code == "AI_EMPTY_RESPONSE"
    assert "SAFETY" in exc.value.detail


# ---------- model fallback ----------

def _multi_model_client(monkeypatch, behaviour):
    """behaviour: dict model -> exception to raise, or text to return."""
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)
    calls = []

    def fake_generate(model, contents, config):
        calls.append(model)
        outcome = behaviour[model]
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(text=outcome, candidates=[])

    client = GeminiClient(api_key="k", model="main", fallback_models=("backup", "last"))
    client._client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate))
    return client, calls


def test_falls_back_when_main_model_is_overloaded(monkeypatch):
    client, calls = _multi_model_client(monkeypatch, {"main": _api_error(503), "backup": "from backup",
                                                      "last": "unused"})
    result = client.generate("s", [ChatTurn("user", "q")])
    assert result.text == "from backup" and result.model == "backup"
    assert calls == ["main", "backup"]            # one try on main, then switch at once


def test_falls_back_on_quota_and_missing_model(monkeypatch):
    client, calls = _multi_model_client(monkeypatch, {"main": _api_error(429), "backup": _api_error(404),
                                                      "last": "from last"})
    assert client.generate("s", [ChatTurn("user", "q")]).model == "last"
    assert calls == ["main", "backup", "last"]      # quota error: no wasted retries


def test_no_fallback_on_bad_api_key(monkeypatch):
    client, calls = _multi_model_client(monkeypatch, {"main": _api_error(401), "backup": "x", "last": "x"})
    with pytest.raises(AppError) as exc:
        client.generate("s", [ChatTurn("user", "q")])
    assert exc.value.code == "AI_AUTH_ERROR" and calls == ["main"]   # key problem: don't hide it


def test_all_models_failing_reports_last_error(monkeypatch):
    client, calls = _multi_model_client(monkeypatch, {m: _api_error(503) for m in ("main", "backup", "last")})
    with pytest.raises(AppError) as exc:
        client.generate("s", [ChatTurn("user", "q")])
    assert exc.value.code == "AI_UNAVAILABLE"
    assert calls == ["main", "backup", "last", "last", "last"]   # only the last model is retried


def test_failing_model_is_skipped_during_cooldown(monkeypatch):
    behaviour = {"main": _api_error(503), "backup": "from backup", "last": "unused"}
    client, calls = _multi_model_client(monkeypatch, behaviour)
    client.generate("s", [ChatTurn("user", "q")])
    calls.clear()
    # Next request goes straight to the healthy model, no time wasted on "main"
    assert client.generate("s", [ChatTurn("user", "q")]).model == "backup"
    assert calls == ["backup"]
    # After the cooldown expires, the main model is tried first again
    client._cooldown_until["main"] = 0
    behaviour["main"] = "main is back"
    assert client.generate("s", [ChatTurn("user", "q")]).model == "main"


def test_sdk_hidden_retries_disabled_and_timeout_set(monkeypatch):
    seen = {}

    def fake_generate(model, contents, config):
        seen["http"] = config.http_options
        return SimpleNamespace(text="ok", candidates=[])

    client = _client_with(fake_generate, monkeypatch)
    client.generate("s", [ChatTurn("user", "q")])
    assert seen["http"].retry_options.attempts == 1
    assert 0 < seen["http"].timeout <= llm_module.settings.GEMINI_TIMEOUT_SECONDS * 1000


def test_time_budget_stops_further_attempts(monkeypatch):
    monkeypatch.setattr(llm_module.settings, "GEMINI_TOTAL_TIMEOUT_SECONDS", 10)
    clock = {"t": 1000.0}
    monkeypatch.setattr(llm_module.time, "monotonic", lambda: clock["t"])
    calls = []

    def slow_failure(model, contents, config):
        calls.append(model)
        clock["t"] += 9          # each call eats 9 of the 10 budget seconds
        raise _api_error(503)

    client, _ = _multi_model_client(monkeypatch, {})
    client._client = SimpleNamespace(models=SimpleNamespace(generate_content=slow_failure))
    with pytest.raises(AppError):
        client.generate("s", [ChatTurn("user", "q")])
    assert calls == ["main"]     # 1 s left < minimum: no hopeless second attempt
