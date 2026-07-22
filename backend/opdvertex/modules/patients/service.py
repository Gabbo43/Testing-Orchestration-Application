import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from opdvertex.modules.patients import repository
from opdvertex.modules.patients.models import WAITING
from opdvertex.modules.patients.schemas import (
    AppointmentsOut,
    BookingCreate,
    BookingDetailOut,
    BookingOut,
    ConsultationOut,
    ConsultationsOut,
    MyBookingOut,
    MyBookingsOut,
    PatientOut,
    PatientProfileOut,
    PatientsOut,
    QueueOut,
)


class NoPatientWaitingError(Exception):
    pass


class BookingNotFoundError(Exception):
    pass


class ProfileNotFoundError(Exception):
    pass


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


def call_next_patient(db: Session) -> ConsultationOut:
    next_up = repository.get_next_waiting_booking(db)
    if next_up is None:
        raise NoPatientWaitingError("No patients waiting.")
    booking, patient = next_up
    repository.start_consultation(db, booking)
    db.commit()
    db.refresh(booking)
    return ConsultationOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        called_at=booking.updated_at,
    )


def get_consultations(db: Session) -> ConsultationsOut:
    rows = repository.get_in_consultation(db)
    entries = [
        ConsultationOut(
            booking_id=booking.id,
            patient_id=patient.id,
            full_name=patient.full_name,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            called_at=booking.updated_at,
        )
        for booking, patient in rows
    ]
    return ConsultationsOut(count=len(entries), entries=entries)


def get_my_bookings(db: Session, email: str) -> MyBookingsOut:
    rows = repository.get_bookings_for_email(db, email)
    entries = [
        MyBookingOut(
            booking_id=booking.id,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            booked_at=booking.booked_at,
            queue_position=(
                repository.get_queue_position(db, booking.id) if booking.status == WAITING else None
            ),
        )
        for booking, _patient in rows
    ]
    return MyBookingsOut(count=len(entries), entries=entries)


def get_booking(db: Session, booking_id: uuid.UUID) -> BookingDetailOut:
    row = repository.get_booking_by_id(db, booking_id)
    if row is None:
        raise BookingNotFoundError(f"Booking {booking_id} not found.")
    booking, patient = row
    return BookingDetailOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        booked_at=booking.booked_at,
    )


def get_all_bookings(db: Session) -> AppointmentsOut:
    rows = repository.get_all_bookings(db)
    entries = [
        BookingDetailOut(
            booking_id=booking.id,
            patient_id=patient.id,
            full_name=patient.full_name,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            booked_at=booking.booked_at,
        )
        for booking, patient in rows
    ]
    return AppointmentsOut(count=len(entries), entries=entries)


def get_all_patients(db: Session) -> PatientsOut:
    patients = repository.get_all_patients(db)
    entries = [
        PatientOut(
            patient_id=patient.id,
            full_name=patient.full_name,
            date_of_birth=patient.date_of_birth,
            contact_phone=patient.contact_phone,
            contact_email=patient.contact_email,
        )
        for patient in patients
    ]
    return PatientsOut(count=len(entries), entries=entries)


def get_my_profile(db: Session, user_id: uuid.UUID) -> PatientProfileOut:
    patient = repository.get_patient_by_user_id(db, user_id)
    if patient is None:
        raise ProfileNotFoundError(f"No profile linked to user {user_id}.")
    return PatientProfileOut(
        patient_id=patient.id,
        full_name=patient.full_name,
        date_of_birth=patient.date_of_birth,
        contact_phone=patient.contact_phone,
        contact_email=patient.contact_email,
    )


def book_self(db: Session, user_id: uuid.UUID, reason_for_visit: str) -> BookingOut:
    patient = repository.get_patient_by_user_id(db, user_id)
    if patient is None:
        raise ProfileNotFoundError(f"No profile linked to user {user_id}.")
    booking = repository.create_booking(db, patient_id=patient.id, reason_for_visit=reason_for_visit)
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
