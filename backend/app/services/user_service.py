"""Profile management for the logged-in user."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas.user import PasswordChange, UserUpdate


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    changes = data.model_dump(exclude_unset=True)

    if "email" in changes:
        if changes["email"] is None:
            raise AppError(422, "Email cannot be empty")
        changes["email"] = changes["email"].lower()
        if changes["email"] != user.email:
            clash = db.scalar(
                select(User.id).where(User.email == changes["email"], User.id != user.id)
            )
            if clash:
                raise AppError(409, "Email is already registered")

    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def delete_account(db: Session, user: User) -> None:
    """Delete the user and everything they own: DB rows cascade via foreign
    keys; uploaded files and the private FAISS index are removed from disk."""
    import shutil

    from app.core.config import settings
    from app.rag.vector_store import get_vector_store, user_namespace

    user_id = user.id
    db.delete(user)
    db.commit()
    get_vector_store().drop(user_namespace(user_id))
    shutil.rmtree(settings.DATA_DIR / "uploads" / f"user_{user_id}", ignore_errors=True)


def change_password(db: Session, user: User, data: PasswordChange) -> None:
    if not verify_password(data.current_password, user.password_hash):
        raise AppError(400, "Current password is incorrect")
    if data.current_password == data.new_password:
        raise AppError(400, "New password must be different from the current one")
    user.password_hash = hash_password(data.new_password)
    db.commit()
