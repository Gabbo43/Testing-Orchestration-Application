"""link patients to user accounts, seed demo patient profile (KAN-31)

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-21

"""
import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from opdvertex.core.config import settings

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


users = sa.table(
    "users",
    sa.column("id", postgresql.UUID(as_uuid=True)),
    sa.column("email", sa.String),
)

patients = sa.table(
    "patients",
    sa.column("id", postgresql.UUID(as_uuid=True)),
    sa.column("full_name", sa.String),
    sa.column("date_of_birth", sa.Date),
    sa.column("contact_phone", sa.String),
    sa.column("contact_email", sa.String),
    sa.column("user_id", postgresql.UUID(as_uuid=True)),
)


def upgrade() -> None:
    op.add_column(
        "patients",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_unique_constraint("patients_user_id_unique", "patients", ["user_id"])

    # Same local/dev-only convenience as KAN-24's demo accounts (migration
    # 0004) - skip silently if unset, so the demo patient can exercise the
    # Registration/Booking tabs without a fresh self-registration each time.
    if settings.seed_patient_password:
        bind = op.get_bind()
        seed_user_id = bind.execute(
            sa.select(users.c.id).where(users.c.email == settings.seed_patient_email)
        ).scalar_one()
        op.execute(
            patients.insert().values(
                id=uuid.uuid4(),
                full_name="Demo Patient",
                date_of_birth="1990-01-01",
                contact_phone=None,
                contact_email=settings.seed_patient_email,
                user_id=seed_user_id,
            )
        )


def downgrade() -> None:
    if settings.seed_patient_password:
        op.execute(patients.delete().where(patients.c.contact_email == settings.seed_patient_email))

    op.drop_constraint("patients_user_id_unique", "patients", type_="unique")
    op.drop_column("patients", "user_id")
