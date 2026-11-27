"""LLM provider layer.

Everything above this file talks to the `LLMClient` interface, so the
provider (Gemini) can be swapped or replaced by a fake in tests.
"""
import logging
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal, Protocol

from app.core.config import settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    latency_ms: int


class LLMClient(Protocol):
    model: str

    def generate(self, system: str, turns: list[ChatTurn]) -> LLMResult: ...


# Errors worth switching to a fallback model for: the model is overloaded,
# rate-limited, slow, or unavailable. Auth/bad-request errors are not.
FALLBACK_CODES = {"AI_RATE_LIMITED", "AI_UNAVAILABLE", "AI_TIMEOUT", "AI_MODEL_NOT_FOUND"}


_MIN_ATTEMPT_SECONDS = 3  # don't start an attempt with less time than this left


def _timeout_error() -> AppError:
    return AppError(504, "The AI service did not respond in time. Please try again.",
                    "AI_TIMEOUT")


class GeminiClient:
    """Wrapper around the google-genai SDK.

    Reliability rules (all retrying is done here; the SDK's own hidden retries
    are switched off, otherwise one "attempt" could silently take 90 s):
      - Each request has a total time budget (GEMINI_TOTAL_TIMEOUT_SECONDS) that
        is shorter than the frontend's 120 s timeout, so the user always gets a
        real answer or a clear error.
      - When a backup model exists, a failing model gets ONE attempt, then we
        switch. Only the last model in the chain is retried.
      - A model that was overloaded / rate-limited / timed out is put on a short
        cooldown and tried last, so later requests go straight to a working model.
    """

    def __init__(self, api_key: str, model: str, fallback_models: tuple[str, ...] = ()):
        from google import genai
        from google.genai import types

        self._types = types
        self.model = model
        self.models = [model] + [m for m in fallback_models if m and m != model]
        self._cooldown_until: dict[str, float] = {}
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000,
                retry_options=types.HttpRetryOptions(attempts=1),  # no hidden SDK retries
            ),
        )

    def _contents(self, turns: list[ChatTurn]):
        t = self._types
        return [
            t.Content(role="user" if x.role == "user" else "model", parts=[t.Part(text=x.content)])
            for x in turns
        ]

    def _ordered_models(self) -> list[str]:
        """Healthy models first (configured order), cooling-down models last."""
        now = time.monotonic()
        healthy = [m for m in self.models if self._cooldown_until.get(m, 0) <= now]
        cooling = [m for m in self.models if m not in healthy]
        return healthy + cooling

    def generate(self, system: str, turns: list[ChatTurn]) -> LLMResult:
        """Try each model in order until one answers or the time budget runs out."""
        start = time.monotonic()
        deadline = start + settings.GEMINI_TOTAL_TIMEOUT_SECONDS
        models = self._ordered_models()
        for i, model in enumerate(models):
            has_backup = i < len(models) - 1
            try:
                text = self._generate_with(model, system, turns, has_backup, deadline)
                self._cooldown_until.pop(model, None)
                return LLMResult(text=text, model=model,
                                 latency_ms=int((time.monotonic() - start) * 1000))
            except AppError as exc:
                if exc.code not in FALLBACK_CODES:
                    raise
                self._cooldown_until[model] = (time.monotonic()
                                               + settings.GEMINI_MODEL_COOLDOWN_SECONDS)
                if not has_backup or deadline - time.monotonic() < _MIN_ATTEMPT_SECONDS:
                    raise
                logger.warning("Model %s failed (%s); falling back to %s",
                               model, exc.code, models[i + 1])
        raise AppError(502, "AI request failed", "AI_ERROR")  # pragma: no cover

    def _generate_with(self, model: str, system: str, turns: list[ChatTurn],
                       has_backup: bool, deadline: float) -> str:
        from google.genai import errors as genai_errors

        attempts = 1 if has_backup else settings.GEMINI_MAX_RETRIES + 1

        for attempt in range(1, attempts + 1):
            remaining = deadline - time.monotonic()
            if remaining < _MIN_ATTEMPT_SECONDS:
                raise _timeout_error()
            timeout_s = min(settings.GEMINI_TIMEOUT_SECONDS, remaining)
            config = self._types.GenerateContentConfig(
                system_instruction=system,
                temperature=settings.GEMINI_TEMPERATURE,
                max_output_tokens=settings.GEMINI_MAX_OUTPUT_TOKENS,
                http_options=self._types.HttpOptions(
                    timeout=int(timeout_s * 1000),
                    retry_options=self._types.HttpRetryOptions(attempts=1),
                ),
            )
            try:
                resp = self._client.models.generate_content(
                    model=model, contents=self._contents(turns), config=config
                )
                text = (resp.text or "").strip()
                if not text:
                    reason = _finish_reason(resp)
                    logger.warning("Gemini returned empty text (finish_reason=%s)", reason)
                    raise AppError(502, "The AI returned an empty answer "
                                        f"({reason}). Try rephrasing the question.",
                                   "AI_EMPTY_RESPONSE")
                return text

            except genai_errors.APIError as exc:
                code = getattr(exc, "code", None) or 0
                retryable = code == 429 or code >= 500
                logger.warning("Gemini API error %s on %s (attempt %s/%s): %s",
                               code, model, attempt, attempts, getattr(exc, "message", exc))
                if retryable and attempt < attempts:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise _map_api_error(code, model) from exc

            except AppError:
                raise

            except Exception as exc:  # network errors, timeouts
                logger.warning("Gemini request to %s failed (attempt %s/%s): %r",
                               model, attempt, attempts, exc)
                if attempt < attempts:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise _timeout_error() from exc

        raise AppError(502, "AI request failed", "AI_ERROR")  # pragma: no cover


def _finish_reason(resp) -> str:
    try:
        return str(resp.candidates[0].finish_reason).split(".")[-1]
    except Exception:
        return "unknown"


def _map_api_error(code: int, model: str) -> AppError:
    if code in (401, 403):
        return AppError(502, "The AI provider rejected the API key. "
                             "Check GEMINI_API_KEY in backend/.env.", "AI_AUTH_ERROR")
    if code == 404:
        return AppError(502, f"Model '{model}' is not available for this API key. "
                             "Check GEMINI_MODEL in backend/.env.", "AI_MODEL_NOT_FOUND")
    if code == 429:
        return AppError(429, "AI rate limit reached. Please wait a moment and retry.",
                        "AI_RATE_LIMITED")
    if code == 400:
        return AppError(400, "The AI provider could not process this request.",
                        "AI_BAD_REQUEST")
    return AppError(502, "The AI service is temporarily unavailable.", "AI_UNAVAILABLE")


@lru_cache
def _gemini_singleton() -> GeminiClient:
    return GeminiClient(settings.GEMINI_API_KEY, settings.GEMINI_MODEL,
                        tuple(settings.gemini_fallback_models))


class NotConfiguredLLM:
    """Placeholder when no API key is set. It fails only when actually used,
    so request validation (422) and ownership checks (404) still run first."""

    model = "not-configured"

    def generate(self, system: str, turns: list[ChatTurn]) -> LLMResult:
        raise AppError(503, "AI is not configured: set GEMINI_API_KEY in backend/.env.",
                       "AI_NOT_CONFIGURED")


def get_llm() -> LLMClient:
    """FastAPI dependency. Tests override this with a fake client."""
    if not settings.GEMINI_API_KEY:
        return NotConfiguredLLM()
    return _gemini_singleton()
