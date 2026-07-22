"""scheduled appointments: doctor_id/scheduled_at on bookings, full_name on users

Revision ID: 0006
Revises: 0005
Create Date: 2026-07-22

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from opdvertex.core.config import settings

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

users = sa.table(
    "users",
    sa.column("email", sa.String),
    sa.column("full_name", sa.String),
)


def upgrade() -> None:
    op.add_column("users", sa.Column("full_name", sa.String(200), nullable=True))

    op.add_column(
        "bookings",
        sa.Column(
            "doctor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True
        ),
    )
    op.add_column(
        "bookings", sa.Column("scheduled_at", sa.TIMESTAMP(timezone=True), nullable=True)
    )

    # "waiting" no longer describes a timed appointment - rename to
    # "scheduled" before tightening the constraint to the new value set.
    op.execute("UPDATE bookings SET status = 'scheduled' WHERE status = 'waiting'")
    op.drop_constraint("bookings_status_valid", "bookings", type_="check")
    op.create_check_constraint(
        "bookings_status_valid",
        "bookings",
        "status IN ('scheduled', 'in_consultation', 'completed', 'cancelled')",
    )
    op.alter_column("bookings", "status", server_default="scheduled")

    # Same local/dev-only convenience as KAN-24/31's seed accounts - skip
    # silently if unset.
    if settings.seed_doctor_password:
        op.execute(
            users.update()
            .where(users.c.email == settings.seed_doctor_email)
            .values(full_name="Dr. Demo Doctor")
        )


def downgrade() -> None:
    op.execute("UPDATE bookings SET status = 'waiting' WHERE status = 'scheduled'")
    op.drop_constraint("bookings_status_valid", "bookings", type_="check")
    op.create_check_constraint(
        "bookings_status_valid",
        "bookings",
        "status IN ('waiting', 'in_consultation', 'completed', 'cancelled')",
    )
    op.alter_column("bookings", "status", server_default="waiting")

    op.drop_column("bookings", "scheduled_at")
    op.drop_column("bookings", "doctor_id")
    op.drop_column("users", "full_name")
