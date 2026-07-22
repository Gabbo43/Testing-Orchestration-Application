import uuid
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from opdvertex.modules.auth.models import DOCTOR, User
from opdvertex.modules.patients.models import Booking, CANCELLED
from opdvertex.modules.scheduling.schemas import AvailableSlotsOut, DoctorOut, DoctorsOut

# Fixed, clinic-wide working hours - not a per-doctor configuration, which
# would be its own separate feature. Every doctor shares the same hours.
CLINIC_OPEN = time(9, 0)
CLINIC_CLOSE = time(17, 0)
SLOT_MINUTES = 30


class DoctorNotFoundError(Exception):
    pass


class SlotUnavailableError(Exception):
    pass


def list_doctors(db: Session) -> DoctorsOut:
    stmt = select(User).where(User.role == DOCTOR).order_by(User.full_name, User.email)
    doctors = db.execute(stmt).scalars().all()
    entries = [DoctorOut(doctor_id=doctor.id, full_name=doctor.full_name or doctor.email) for doctor in doctors]
    return DoctorsOut(count=len(entries), entries=entries)


def get_doctor(db: Session, doctor_id: uuid.UUID) -> User:
    doctor = db.get(User, doctor_id)
    if doctor is None or doctor.role != DOCTOR:
        raise DoctorNotFoundError(f"No doctor with id {doctor_id}.")
    return doctor


def _all_slots_for_day(day: date) -> list[datetime]:
    slots = []
    current = datetime.combine(day, CLINIC_OPEN, tzinfo=timezone.utc)
    end = datetime.combine(day, CLINIC_CLOSE, tzinfo=timezone.utc)
    while current < end:
        slots.append(current)
        current += timedelta(minutes=SLOT_MINUTES)
    return slots


def _booked_slots(db: Session, doctor_id: uuid.UUID, day: date) -> set[datetime]:
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    end = datetime.combine(day, time.max, tzinfo=timezone.utc)
    stmt = select(Booking.scheduled_at).where(
        Booking.doctor_id == doctor_id,
        Booking.status != CANCELLED,
        Booking.scheduled_at >= start,
        Booking.scheduled_at <= end,
    )
    return {row[0] for row in db.execute(stmt).all()}


def list_open_slots(db: Session, doctor_id: uuid.UUID, day: date) -> AvailableSlotsOut:
    taken = _booked_slots(db, doctor_id, day)
    open_slots = [slot for slot in _all_slots_for_day(day) if slot not in taken]
    return AvailableSlotsOut(slots=open_slots)


def ensure_slot_available(db: Session, doctor_id: uuid.UUID, scheduled_at: datetime) -> None:
    """Re-checked at booking-creation time, not just at listing time - this
    is the actual conflict-prevention guarantee; list_open_slots above is a
    convenience for the UI, not the enforcement point."""
    stmt = select(Booking.id).where(
        Booking.doctor_id == doctor_id,
        Booking.scheduled_at == scheduled_at,
        Booking.status != CANCELLED,
    )
    if db.execute(stmt).first() is not None:
        raise SlotUnavailableError(
            f"Doctor {doctor_id} already has an appointment at {scheduled_at.isoformat()}."
        )
