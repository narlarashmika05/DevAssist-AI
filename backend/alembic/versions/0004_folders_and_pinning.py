"""folders + conversation folder/pin columns (Module 13)

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-22
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "folders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("uq_folders_user_name", "folders", ["user_id", "name"], unique=True)

    op.add_column("conversations", sa.Column("folder_id", sa.Integer(), nullable=True))
    op.add_column("conversations", sa.Column("is_pinned", sa.Boolean(),
                                             server_default="0", nullable=False))
    op.create_index("ix_conversations_folder_id", "conversations", ["folder_id"])
    op.create_foreign_key("fk_conversations_folder_id", "conversations", "folders",
                          ["folder_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    op.drop_constraint("fk_conversations_folder_id", "conversations", type_="foreignkey")
    op.drop_index("ix_conversations_folder_id", table_name="conversations")
    op.drop_column("conversations", "is_pinned")
    op.drop_column("conversations", "folder_id")
    op.drop_table("folders")
