from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import TokenData, get_token_data
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.rate_limit import FailureLimiter
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import ErrorResponse
from app.schemas.user import UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# Brute-force protection: N failed attempts per (IP, username) per minute.
login_limiter = FailureLimiter(settings.LOGIN_RATE_LIMIT_PER_MINUTE, 60)


def _login(request: Request, db: Session, username: str, password: str) -> TokenResponse:
    ip = request.client.host if request.client else "unknown"
    key = f"{ip}:{username.strip().lower()}"
    login_limiter.check(key)
    try:
        user, token = auth_service.login(db, username, password)
    except AppError as exc:
        if exc.status_code == 401:
            login_limiter.record_failure(key)
        raise
    return TokenResponse(access_token=token.token, expires_in=token.expires_in,
                         user=UserOut.model_validate(user))


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}},
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Create an account. Password is stored only as an Argon2 hash."""
    return auth_service.register_user(db, data)


@router.post("/login", response_model=TokenResponse,
             responses={401: {"model": ErrorResponse}, 429: {"model": ErrorResponse}})
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Login with username **or** email (JSON body). Returns a JWT access token."""
    return _login(request, db, data.username, data.password)


@router.post("/token", response_model=TokenResponse)
def token_form(request: Request, form: OAuth2PasswordRequestForm = Depends(),
               db: Session = Depends(get_db)):
    """Form-data login used by the Swagger UI 'Authorize' button."""
    return _login(request, db, form.username, form.password)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(token: TokenData = Depends(get_token_data), db: Session = Depends(get_db)):
    """Revoke the current token. Using it again returns 401."""
    auth_service.revoke_token(db, token.jti, token.user_id, token.expires_at)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
