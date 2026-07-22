import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from opdvertex.core.database import Base

SCHEDULED = "scheduled"
IN_CONSULTATION = "in_consultation"
COMPLETED = "completed"
CANCELLED = "cancelled"
BOOKING_STATUSES = (SCHEDULED, IN_CONSULTATION, COMPLETED, CANCELLED)


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (
        CheckConstraint(
            "contact_phone IS NOT NULL OR contact_email IS NOT NULL",
            name="patients_contact_required",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(String(30))
    contact_email: Mapped[str | None] = mapped_column(String(255))
    # Set only when this Patient row was created via patient self-registration
    # (KAN-31) - admin-created rows (via booking) leave this null, since the
    # admin isn't the patient. Nullable/unique: at most one profile per user.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)

    bookings: Mapped[list["Booking"]] = relationship(back_populates="patient")


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            f"status IN {BOOKING_STATUSES}",
            name="bookings_status_valid",
        ),
        Index("ix_bookings_status_booked_at", "status", "booked_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    # Nullable - pre-scheduling-era rows (if any) have no doctor assigned;
    # every new booking requires one at the service layer.
    doctor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    # The chosen appointment date/time - distinct from booked_at (when the
    # booking record itself was created). Nullable for the same
    # pre-scheduling-era reason as doctor_id.
    scheduled_at: Mapped[datetime | None] = mapped_column(nullable=True)
    reason_for_visit: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=SCHEDULED)
    # clock_timestamp() (not now()) so creation-order is correct even when
    # multiple bookings are created within the same DB transaction (now() is
    # frozen per-transaction).
    booked_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp(), nullable=False)
    # onupdate uses clock_timestamp() for the same reason as booked_at: it's used
    # to order the in-consultation call list, so it must not be frozen per-transaction.
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.clock_timestamp(), nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="bookings")
