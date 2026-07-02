import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from opdvertex.modules.patients import repository
from opdvertex.modules.patients.schemas import BookingCreate, BookingOut, QueueOut


def compute_fifo_position(entries: list[tuple[uuid.UUID, datetime]], target_id: uuid.UUID) -> int:
    """1-indexed FIFO position of target_id within entries, ordered by (booked_at, id)."""
    ordered = sorted(entries, key=lambda entry: (entry[1], entry[0]))
    for index, (entry_id, _booked_at) in enumerate(ordered, start=1):
        if entry_id == target_id:
            return index
    raise ValueError(f"{target_id} not found in queue entries")


def book_patient(db: Session, data: BookingCreate) -> BookingOut:
    patient = repository.create_patient(
        db,
        full_name=data.full_name,
        date_of_birth=data.date_of_birth,
        contact_phone=data.contact_phone,
        contact_email=data.contact_email,
    )
    booking = repository.create_booking(
        db, patient_id=patient.id, reason_for_visit=data.reason_for_visit
    )
    position = repository.get_queue_position(db, booking.id)
    db.commit()
    return BookingOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        booked_at=booking.booked_at,
        queue_position=position,
    )


def get_queue(db: Session) -> QueueOut:
    rows = repository.get_waiting_queue(db)
    entries = [
        BookingOut(
            booking_id=booking.id,
            patient_id=patient.id,
            full_name=patient.full_name,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            booked_at=booking.booked_at,
            queue_position=position,
        )
        for booking, patient, position in rows
    ]
    return QueueOut(count=len(entries), entries=entries)
