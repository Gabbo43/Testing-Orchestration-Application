import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from opdvertex.modules.patients.models import IN_CONSULTATION, WAITING, Booking, Patient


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


def create_booking(db: Session, *, patient_id: uuid.UUID, reason_for_visit: str) -> Booking:
    booking = Booking(patient_id=patient_id, reason_for_visit=reason_for_visit, status=WAITING)
    db.add(booking)
    db.flush()
    return booking


def get_waiting_queue(db: Session) -> list[tuple[Booking, Patient, int]]:
    """Returns (booking, patient, queue_position) for all waiting bookings, FIFO order."""
    position = (
        func.row_number()
        .over(order_by=(Booking.booked_at, Booking.id))
        .label("queue_position")
    )
    stmt = (
        select(Booking, Patient, position)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(Booking.status == WAITING)
        .order_by(Booking.booked_at, Booking.id)
    )
    return list(db.execute(stmt).all())


def get_queue_position(db: Session, booking_id: uuid.UUID) -> int | None:
    for booking, _patient, position in get_waiting_queue(db):
        if booking.id == booking_id:
            return position
    return None


def get_next_waiting_booking(db: Session) -> tuple[Booking, Patient] | None:
    """The booking at the front of the FIFO waiting queue, or None if empty."""
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(Booking.status == WAITING)
        .order_by(Booking.booked_at, Booking.id)
        .limit(1)
    )
    row = db.execute(stmt).first()
    return (row[0], row[1]) if row else None


def start_consultation(db: Session, booking: Booking) -> Booking:
    booking.status = IN_CONSULTATION
    db.flush()
    return booking


def get_in_consultation(db: Session) -> list[tuple[Booking, Patient]]:
    """(booking, patient) for all bookings currently in consultation, in call order."""
    stmt = (
        select(Booking, Patient)
        .join(Patient, Patient.id == Booking.patient_id)
        .where(Booking.status == IN_CONSULTATION)
        .order_by(Booking.updated_at, Booking.id)
    )
    return list(db.execute(stmt).all())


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
