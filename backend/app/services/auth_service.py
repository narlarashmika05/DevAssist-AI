"""Registration, login and logout logic (no HTTP details here)."""
import logging
from datetime import datetime, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import (
    AccessToken,
    burn_verify_time,
    create_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.models import RevokedToken, User
from app.schemas.auth import RegisterRequest

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def register_user(db: Session, data: RegisterRequest) -> User:
    taken = db.scalars(
        select(User).where(or_(User.username == data.username, User.email == data.email))
    ).first()
    if taken:
        field = "Username" if taken.username == data.username else "Email"
        raise AppError(409, f"{field} is already registered")

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # race: same username registered concurrently
        db.rollback()
        raise AppError(409, "Username or email is already registered")
    db.refresh(user)
    logger.info("Registered user id=%s", user.id)
    return user


def authenticate(db: Session, username_or_email: str, password: str) -> User:
    ident = username_or_email.strip()
    user = db.scalars(
        select(User).where(or_(User.username == ident, User.email == ident.lower()))
    ).first()

    if user is None:
        burn_verify_time()
        raise AppError(401, "Incorrect username or password")
    if not verify_password(password, user.password_hash):
        raise AppError(401, "Incorrect username or password")
    if not user.is_active:
        raise AppError(403, "Account is disabled")

    if needs_rehash(user.password_hash):  # transparently upgrade old hashes
        user.password_hash = hash_password(password)
        db.commit()
    return user


def login(db: Session, username_or_email: str, password: str) -> tuple[User, AccessToken]:
    user = authenticate(db, username_or_email, password)
    token = create_access_token(user.id)
    logger.info("User id=%s logged in", user.id)
    return user, token


def is_token_revoked(db: Session, jti: str) -> bool:
    return db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti)) is not None


def revoke_token(db: Session, jti: str, user_id: int, expires_at: datetime) -> None:
    if not is_token_revoked(db, jti):
        db.add(RevokedToken(jti=jti, user_id=user_id, expires_at=expires_at))
    # Housekeeping: expired tokens are rejected anyway, no need to remember them.
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < _utcnow_naive()))
    db.commit()
