"""prevent double-booking a doctor's slot at the database level

Revision ID: 0007
Revises: 0006
Create Date: 2026-07-22

"""
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

INDEX_NAME = "bookings_doctor_slot_unique"


def upgrade() -> None:
    # The application already checks slot availability before creating a
    # booking (scheduling/service.py's ensure_slot_available), but that
    # check-then-insert is not atomic: two concurrent requests can both pass
    # the check before either commits, both succeeding and double-booking
    # the same doctor+slot. A partial unique index is the actual guarantee -
    # the database rejects the second insert outright. Partial (excluding
    # cancelled) so a cancelled booking never blocks rebooking that slot.
    op.execute(
        f"""
        CREATE UNIQUE INDEX {INDEX_NAME}
        ON bookings (doctor_id, scheduled_at)
        WHERE status != 'cancelled'
        """
    )


def downgrade() -> None:
    op.execute(f"DROP INDEX {INDEX_NAME}")
