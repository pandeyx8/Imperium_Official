"""add users and ownership

Revision ID: 4a2d9e8f1c10
Revises: 259463ae6d21
"""
from alembic import op
import sqlalchemy as sa

revision = "4a2d9e8f1c10"
down_revision = "259463ae6d21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("preferences", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)
    op.add_column("analyses", sa.Column("owner_id", sa.UUID(), nullable=True))
    op.create_index("ix_analyses_owner_id", "analyses", ["owner_id"], unique=False)
    op.create_foreign_key("fk_analyses_owner_id", "analyses", "users", ["owner_id"], ["id"], ondelete="SET NULL")
    op.add_column("leads", sa.Column("user_id", sa.UUID(), nullable=True))
    op.create_index("ix_leads_user_id", "leads", ["user_id"], unique=False)
    op.create_foreign_key("fk_leads_user_id", "leads", "users", ["user_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    op.drop_constraint("fk_leads_user_id", "leads", type_="foreignkey")
    op.drop_index("ix_leads_user_id", table_name="leads")
    op.drop_column("leads", "user_id")
    op.drop_constraint("fk_analyses_owner_id", "analyses", type_="foreignkey")
    op.drop_index("ix_analyses_owner_id", table_name="analyses")
    op.drop_column("analyses", "owner_id")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
