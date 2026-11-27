from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

LANG_PATTERN = r"^[A-Za-z0-9+#. -]{1,30}$"

_ALIASES = {"c++": "cpp", "js": "javascript", "py": "python", "c#": "csharp",
            "ts": "typescript", "golang": "go"}


def _not_blank(v: str) -> str:
    if not v.strip():
        raise ValueError("Field cannot be empty")
    return v


def _norm_lang(v: str) -> str:
    v = v.strip().lower()
    return _ALIASES.get(v, v)


Code = Annotated[str, Field(min_length=1, max_length=20000), AfterValidator(_not_blank)]
Language = Annotated[str, Field(pattern=LANG_PATTERN), AfterValidator(_norm_lang)]


class ExplainRequest(BaseModel):
    code: Code
    language: Language | None = None
    conversation_id: int | None = Field(default=None, gt=0)


class DebugRequest(BaseModel):
    code: Code
    error_message: str | None = Field(default=None, max_length=10000)
    expected_behavior: str | None = Field(default=None, max_length=2000)
    language: Language | None = None
    conversation_id: int | None = Field(default=None, gt=0)


class GenerateRequest(BaseModel):
    requirement: Annotated[str, Field(min_length=5, max_length=5000),
                           AfterValidator(_not_blank)]
    language: Language = "python"
    notes: str | None = Field(default=None, max_length=2000,
                              description="Constraints, e.g. 'no external libraries'")
    conversation_id: int | None = Field(default=None, gt=0)
