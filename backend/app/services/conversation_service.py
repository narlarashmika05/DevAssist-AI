"""Conversation + folder management. Every query is scoped by user_id; a
resource owned by someone else is reported as 404 (never 403) so its
existence is not leaked."""
from sqlalchemy import exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models import Conversation, Folder, Message, User
from app.schemas.conversation import (ConversationCreate, ConversationOut,
                                      ConversationUpdate, FolderCreate, FolderOut)


def _like(q: str) -> str:
    q = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{q}%"


# ---------------- conversations ----------------

def get_owned(db: Session, user_id: int, conversation_id: int) -> Conversation:
    conv = db.scalar(select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id))
    if conv is None:
        raise AppError(404, "Conversation not found")
    return conv


def _folder_owned(db: Session, user_id: int, folder_id: int) -> Folder:
    folder = db.scalar(select(Folder).where(Folder.id == folder_id, Folder.user_id == user_id))
    if folder is None:
        raise AppError(404, "Folder not found")
    return folder


def create(db: Session, user: User, data: ConversationCreate) -> Conversation:
    if data.folder_id:
        _folder_owned(db, user.id, data.folder_id)
    conv = Conversation(user_id=user.id, title=data.title or "New conversation",
                        folder_id=data.folder_id)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def _summary_columns():
    count = (select(func.count(Message.id))
             .where(Message.conversation_id == Conversation.id)
             .correlate(Conversation).scalar_subquery())
    preview = (select(func.substr(Message.content, 1, 140))
               .where(Message.conversation_id == Conversation.id)
               .order_by(Message.id.desc()).limit(1)
               .correlate(Conversation).scalar_subquery())
    return count.label("message_count"), preview.label("preview")


def to_out(conv: Conversation, message_count: int = 0,
           preview: str | None = None) -> ConversationOut:
    out = ConversationOut.model_validate(conv)
    out.message_count = message_count or 0
    out.last_message_preview = " ".join(preview.split())[:120] if preview else None
    return out


def list_for_user(db: Session, user_id: int, *, q: str | None = None,
                  folder_id: int | None = None, unfiled: bool = False,
                  pinned: bool | None = None, limit: int = 50,
                  offset: int = 0) -> tuple[list[ConversationOut], int]:
    conds = [Conversation.user_id == user_id]
    if q and q.strip():
        pattern = _like(q.strip())
        conds.append(or_(
            Conversation.title.like(pattern, escape="\\"),
            exists().where(Message.conversation_id == Conversation.id,
                           Message.content.like(pattern, escape="\\")),
        ))
    if folder_id is not None:
        conds.append(Conversation.folder_id == folder_id)
    elif unfiled:
        conds.append(Conversation.folder_id.is_(None))
    if pinned is not None:
        conds.append(Conversation.is_pinned.is_(pinned))

    total = db.scalar(select(func.count(Conversation.id)).where(*conds)) or 0
    count_col, preview_col = _summary_columns()
    rows = db.execute(
        select(Conversation, count_col, preview_col).where(*conds)
        .order_by(Conversation.is_pinned.desc(), Conversation.updated_at.desc(),
                  Conversation.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return [to_out(c, n, p) for c, n, p in rows], total


def get_with_summary(db: Session, user_id: int, conversation_id: int) -> ConversationOut:
    count_col, preview_col = _summary_columns()
    row = db.execute(select(Conversation, count_col, preview_col).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id)).first()
    if row is None:
        raise AppError(404, "Conversation not found")
    return to_out(*row)


def get_messages(db: Session, user_id: int, conversation_id: int, *,
                 limit: int = 100, before_id: int | None = None) -> list[Message]:
    get_owned(db, user_id, conversation_id)
    stmt = select(Message).where(Message.conversation_id == conversation_id,
                                 Message.user_id == user_id)
    if before_id:
        stmt = stmt.where(Message.id < before_id)
    msgs = db.scalars(stmt.order_by(Message.id.desc()).limit(limit)).all()
    return list(reversed(msgs))


def update(db: Session, user_id: int, conversation_id: int,
           data: ConversationUpdate) -> ConversationOut:
    conv = get_owned(db, user_id, conversation_id)
    fields = data.model_fields_set
    if "title" in fields:
        if data.title is None:
            raise AppError(422, "Title cannot be empty")
        conv.title = data.title
    if "is_pinned" in fields and data.is_pinned is not None:
        conv.is_pinned = data.is_pinned
    if "folder_id" in fields:
        if data.folder_id is not None:
            _folder_owned(db, user_id, data.folder_id)
        conv.folder_id = data.folder_id
    db.commit()
    return get_with_summary(db, user_id, conversation_id)


def delete(db: Session, user_id: int, conversation_id: int) -> None:
    conv = get_owned(db, user_id, conversation_id)
    db.delete(conv)
    db.commit()


# ---------------- folders ----------------

def list_folders(db: Session, user_id: int) -> list[FolderOut]:
    count = (select(func.count(Conversation.id))
             .where(Conversation.folder_id == Folder.id)
             .correlate(Folder).scalar_subquery())
    rows = db.execute(select(Folder, count).where(Folder.user_id == user_id)
                      .order_by(Folder.name)).all()
    out = []
    for f, n in rows:
        fo = FolderOut.model_validate(f)
        fo.conversation_count = n or 0
        out.append(fo)
    return out


def create_folder(db: Session, user_id: int, data: FolderCreate) -> FolderOut:
    folder = Folder(user_id=user_id, name=data.name)
    db.add(folder)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A folder with this name already exists")
    db.refresh(folder)
    return FolderOut.model_validate(folder)


def rename_folder(db: Session, user_id: int, folder_id: int, data: FolderCreate) -> FolderOut:
    folder = _folder_owned(db, user_id, folder_id)
    folder.name = data.name
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A folder with this name already exists")
    return next(f for f in list_folders(db, user_id) if f.id == folder_id)


def delete_folder(db: Session, user_id: int, folder_id: int) -> None:
    """Conversations in the folder are kept (folder_id -> NULL via FK)."""
    folder = _folder_owned(db, user_id, folder_id)
    db.query(Conversation).filter(Conversation.folder_id == folder_id,
                                  Conversation.user_id == user_id) \
        .update({Conversation.folder_id: None}, synchronize_session=False)
    db.delete(folder)
    db.commit()
