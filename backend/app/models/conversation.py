from datetime import datetime

from sqlalchemy import (JSON, Boolean, DateTime, ForeignKey, Index, Integer, String,
                        Text, func)
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import NOW_PRECISE, Base, PreciseDateTime

LongText = Text().with_variant(mysql.LONGTEXT(), "mysql")


class Folder(Base):
    """User-defined group for organising conversations (Module 13)."""

    __tablename__ = "folders"
    __table_args__ = (Index("uq_folders_user_name", "user_id", "name", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (Index("ix_conversations_user_updated", "user_id", "updated_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(PreciseDateTime, server_default=NOW_PRECISE)
    # "Last activity": set by chat_service on every new message (not on rename/pin),
    # drives the sidebar's most-recent-first ordering.
    updated_at: Mapped[datetime] = mapped_column(PreciseDateTime, server_default=NOW_PRECISE)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200), default="New conversation")
    folder_id: Mapped[int | None] = mapped_column(
        ForeignKey("folders.id", ondelete="SET NULL"), index=True
    )
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.id",
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
        Index("ix_messages_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    # Denormalised owner: cheap per-user analytics + defence-in-depth isolation.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(10))          # user | assistant
    content: Mapped[str] = mapped_column(LongText)
    mode: Mapped[str] = mapped_column(String(20), default="chat")  # chat|explain|debug|generate
    language: Mapped[str | None] = mapped_column(String(30))
    topic: Mapped[str | None] = mapped_column(String(30))
    # Citations for RAG answers. none_as_null: store SQL NULL (not JSON 'null')
    # so "answers with sources" can be counted with IS NOT NULL.
    sources: Mapped[list | None] = mapped_column(JSON(none_as_null=True))
    model: Mapped[str | None] = mapped_column(String(60))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(PreciseDateTime, server_default=NOW_PRECISE)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
