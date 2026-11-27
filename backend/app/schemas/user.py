from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator

USERNAME_PATTERN = r"^[A-Za-z0-9_]+$"


def validate_password_strength(v: str) -> str:
    """Minimum policy: 8+ chars, at least one letter and one digit."""
    if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
        raise ValueError("Password must contain at least one letter and one digit")
    return v


# Reusable type: length limits + strength rule.
StrongPassword = Annotated[
    str, Field(min_length=8, max_length=128), AfterValidator(validate_password_strength)
]


class UserOut(BaseModel):
    """Public view of a user — never includes password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    full_name: str | None
    preferred_language: str | None
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    """PATCH /users/me — only provided fields change."""

    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=100)
    preferred_language: str | None = Field(default=None, max_length=30)

    @field_validator("full_name", "preferred_language")
    @classmethod
    def strip_text(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: StrongPassword
