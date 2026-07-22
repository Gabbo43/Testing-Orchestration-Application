import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from opdvertex.modules.patients.models import IN_CONSULTATION, SCHEDULED, Booking, Patient


def create_patient(
    db: Session,
    *,
    full_name: str,
    date_of_birth: date,
    contact_phone: str | None,
    contact_email: str | None,
    user_id: uuid.UUID | None = None,
) -> Patient:
    patient = Patient(
        full_name=full_name,
        date_of_birth=date_of_birth,
        contact_phone=contact_phone,
        contact_email=contact_email,
        user_id=user_id,
    )
    db.add(patient)
    db.flush()
    return patient


def get_patient_by_user_id(db: Session, user_id: uuid.UUID) -> Patient | None:
    return db.execute(select(Patient).where(Patient.user_id == user_id)).scalar_one_or_none()


def create_booking(
    db: Session,
    *,
    patient_id: uuid.UUID,
    doctor_id: uuid.UUID,
    scheduled_at: datetime,
    reason_for_visit: str,
) -> Booking:
    booking = Booking(
        patient_id=patient_id,
        doctor_id=doctor_id,
        scheduled_at=scheduled_at,
        reason_for_visit=reason_for_visit,
        status=SCHEDULED,
    )
    db.add(booking)
    db.flush()
    return booking


def get_scheduled_appointments(
    db: Session, doctor_id: uuid.UUID, day: date, statuses: tuple[str, ...] | None = None
) -> list[tuple[Booking, Patient]]:
    """(booking, patient) for a doctor's appointments on a given day, in
    chronological order - powers both the calendar (all statuses) and the
    in-consultation list (filtered)."""
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    end = datetime.combine(day, time.max, tzinfo=timezone.utc)
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(
            Booking.doctor_id == doctor_id,
            Booking.scheduled_at >= start,
            Booking.scheduled_at <= end,
        )
    )
    if statuses:
        stmt = stmt.where(Booking.status.in_(statuses))
    stmt = stmt.order_by(Booking.scheduled_at)
    return list(db.execute(stmt).all())


def start_consultation(db: Session, booking: Booking) -> Booking:
    booking.status = IN_CONSULTATION
    db.flush()
    return booking


def get_booking_by_id(db: Session, booking_id: uuid.UUID) -> tuple[Booking, Patient] | None:
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(Booking.id == booking_id)
    )
    row = db.execute(stmt).first()
    return (row[0], row[1]) if row else None


def get_bookings_for_email(db: Session, email: str) -> list[tuple[Booking, Patient]]:
    """(booking, patient) for every booking whose patient's contact_email matches
    the given email case-insensitively, most recent first."""
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(func.lower(Patient.contact_email) == email.lower())
        .order_by(Booking.booked_at.desc())
    )
    return list(db.execute(stmt).all())


def get_all_bookings(db: Session) -> list[tuple[Booking, Patient]]:
    """(booking, patient) for every booking regardless of status, most recent first."""
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .order_by(Booking.booked_at.desc())
    )
    return list(db.execute(stmt).all())


def get_all_patients(db: Session) -> list[Patient]:
    stmt = select(Patient).order_by(Patient.full_name)
    return list(db.execute(stmt).scalars().all())
