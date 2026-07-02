"""create users and sessions, seed bootstrap admin

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-02

"""
import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from opdvertex.core.config import settings
from opdvertex.modules.auth import security

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if not settings.bootstrap_admin_password:
        raise RuntimeError(
            "BOOTSTRAP_ADMIN_PASSWORD must be set before running this migration "
            "(no admin account can otherwise ever be created, since accounts "
            "are admin-provisioned only)."
        )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("role IN ('admin', 'doctor')", name="users_role_valid"),
    )

    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
    )

    users = sa.table(
        "users",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("email", sa.String),
        sa.column("password_hash", sa.String),
        sa.column("role", sa.String),
    )
    op.execute(
        users.insert().values(
            id=uuid.uuid4(),
            email=settings.bootstrap_admin_email,
            password_hash=security.hash_password(settings.bootstrap_admin_password),
            role="admin",
        )
    )


def downgrade() -> None:
    op.drop_table("sessions")
    op.drop_table("users")
