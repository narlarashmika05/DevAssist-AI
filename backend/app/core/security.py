"""Password hashing (Argon2) and JWT access tokens.

Argon2id is the winner of the Password Hashing Competition: it is deliberately
slow and memory-hungry, so brute-forcing a leaked hash is expensive. Each hash
embeds its own random salt and parameters, e.g. "$argon2id$v=19$m=65536,t=3,p=4$...".
"""
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher()

# Used to spend the same time on "unknown user" as on "wrong password",
# so response timing does not reveal which usernames exist.
_DUMMY_HASH = _hasher.hash("timing-equalizer-not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with weaker parameters than the current ones."""
    return _hasher.check_needs_rehash(password_hash)


def burn_verify_time() -> None:
    verify_password("x", _DUMMY_HASH)


@dataclass(frozen=True)
class AccessToken:
    token: str
    jti: str
    expires_at: datetime  # timezone-aware UTC
    expires_in: int       # seconds


def create_access_token(user_id: int) -> AccessToken:
    """JWT claims: sub = user id, jti = unique token id (used for logout), iat/exp."""
    now = datetime.now(timezone.utc)
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    exp = now + timedelta(seconds=expires_in)
    jti = uuid.uuid4().hex
    payload = {"sub": str(user_id), "jti": jti, "iat": now, "exp": exp, "type": "access"}
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return AccessToken(token=token, jti=jti, expires_at=exp, expires_in=expires_in)


def decode_access_token(token: str) -> dict:
    """Verify signature + expiry. Raises jwt.PyJWTError if invalid."""
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],  # never accept "none" or other algs
        options={"require": ["sub", "jti", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Wrong token type")
    return payload
