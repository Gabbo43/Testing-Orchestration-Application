"""seed demo doctor and patient accounts (KAN-24)

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-14

"""
import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from opdvertex.core.config import settings
from opdvertex.modules.auth import security

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


users = sa.table(
    "users",
    sa.column("id", postgresql.UUID(as_uuid=True)),
    sa.column("email", sa.String),
    sa.column("password_hash", sa.String),
    sa.column("role", sa.String),
)


def upgrade() -> None:
    # Unlike the mandatory admin bootstrap (migration 0002), these demo
    # accounts are a local/dev convenience only - skip silently, rather
    # than raising, when unset (e.g. in production).
    if settings.seed_doctor_password:
        op.execute(
            users.insert().values(
                id=uuid.uuid4(),
                email=settings.seed_doctor_email,
                password_hash=security.hash_password(settings.seed_doctor_password),
                role="doctor",
            )
        )

    if settings.seed_patient_password:
        op.execute(
            users.insert().values(
                id=uuid.uuid4(),
                email=settings.seed_patient_email,
                password_hash=security.hash_password(settings.seed_patient_password),
                role="patient",
            )
        )


def downgrade() -> None:
    if settings.seed_doctor_password:
        op.execute(users.delete().where(users.c.email == settings.seed_doctor_email))

    if settings.seed_patient_password:
        op.execute(users.delete().where(users.c.email == settings.seed_patient_email))
