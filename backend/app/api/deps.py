"""Shared FastAPI dependencies.

Any route that declares `current_user: User = Depends(get_current_user)`
is protected: no valid, non-revoked token -> 401 before the route runs.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User
from app.services.auth_service import is_token_revoked

# tokenUrl powers the "Authorize" button in Swagger UI (/docs).
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/token", auto_error=False
)


class AuthError(AppError):
    def __init__(self, detail: str = "Could not validate credentials"):
        super().__init__(401, detail, "UNAUTHORIZED")


@dataclass
class TokenData:
    user_id: int
    jti: str
    expires_at: datetime  # naive UTC, matches DB column


def get_token_data(
    token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> TokenData:
    if not token:
        raise AuthError("Not authenticated")
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired")
    except (jwt.PyJWTError, ValueError, KeyError):
        raise AuthError()

    if is_token_revoked(db, payload["jti"]):
        raise AuthError("Token has been revoked")

    exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc).replace(tzinfo=None)
    return TokenData(user_id=user_id, jti=payload["jti"], expires_at=exp)


def get_current_user(
    token_data: TokenData = Depends(get_token_data), db: Session = Depends(get_db)
) -> User:
    user = db.get(User, token_data.user_id)
    if user is None:
        raise AuthError()
    if not user.is_active:
        raise AppError(403, "Account is disabled")
    return user
