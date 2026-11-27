"""Declarative base. Every model inherits from Base.

Models are registered in app/models/__init__.py; import `app.models`
(as alembic/env.py does) to load all tables into Base.metadata.
"""
from datetime import datetime

from sqlalchemy import DateTime, func, text
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Microsecond precision for activity timestamps (plain MySQL DATETIME keeps
# whole seconds, so two messages in the same second would tie when sorting).
PreciseDateTime = DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")
NOW_PRECISE = text("CURRENT_TIMESTAMP(6)")


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
