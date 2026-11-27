"""microsecond timestamps for conversations and messages

Plain DATETIME stores whole seconds, so activity in the same second tied
when ordering the conversation list.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-22
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

COLUMNS = [("conversations", "created_at"), ("conversations", "updated_at"),
           ("messages", "created_at")]


def upgrade() -> None:
    for table, column in COLUMNS:
        op.alter_column(table, column, existing_type=mysql.DATETIME(),
                        type_=mysql.DATETIME(fsp=6), existing_nullable=False,
                        server_default=sa.text("CURRENT_TIMESTAMP(6)"))


def downgrade() -> None:
    for table, column in COLUMNS:
        op.alter_column(table, column, existing_type=mysql.DATETIME(fsp=6),
                        type_=mysql.DATETIME(), existing_nullable=False,
                        server_default=sa.text("CURRENT_TIMESTAMP"))
