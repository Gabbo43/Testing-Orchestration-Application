import uuid
from datetime import date, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from opdvertex.modules.auth.models import User
from opdvertex.modules.patients import repository
from opdvertex.modules.patients.models import IN_CONSULTATION, SCHEDULED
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
)
from opdvertex.modules.scheduling import service as scheduling_service


class BookingNotFoundError(Exception):
    pass


class ProfileNotFoundError(Exception):
    pass


class AppointmentNotScheduledError(Exception):
    pass


class AppointmentOwnershipError(Exception):
    pass


def _doctor_full_name(db: Session, doctor_id: uuid.UUID | None) -> str:
    if doctor_id is None:
        return "Unknown"
    doctor = db.get(User, doctor_id)
    if doctor is None:
        return "Unknown"
    return doctor.full_name or doctor.email


def book_patient(db: Session, data: BookingCreate) -> BookingOut:
    doctor = scheduling_service.get_doctor(db, data.doctor_id)
    scheduling_service.ensure_slot_available(db, data.doctor_id, data.scheduled_at)

    patient = repository.create_patient(
        db,
        full_name=data.full_name,
        date_of_birth=data.date_of_birth,
        contact_phone=data.contact_phone,
        contact_email=data.contact_email,
    )
    # ensure_slot_available above is a pre-check, not the guarantee - two
    # concurrent requests can both pass it before either commits. The
    # database's partial unique index (migration 0007) is what actually
    # prevents the double-booking; a violation surfaces here as an
    # IntegrityError, which means someone else won the race for this slot.
    try:
        booking = repository.create_booking(
            db,
            patient_id=patient.id,
            doctor_id=data.doctor_id,
            scheduled_at=data.scheduled_at,
            reason_for_visit=data.reason_for_visit,
        )
    except IntegrityError as exc:
        db.rollback()
        raise scheduling_service.SlotUnavailableError(
            f"Doctor {data.doctor_id} already has an appointment at "
            f"{data.scheduled_at.isoformat()}."
        ) from exc
    db.commit()
    return BookingOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        doctor_id=doctor.id,
        doctor_full_name=doctor.full_name or doctor.email,
        scheduled_at=booking.scheduled_at,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        booked_at=booking.booked_at,
    )


def book_self(
    db: Session,
    user_id: uuid.UUID,
    doctor_id: uuid.UUID,
    scheduled_at: datetime,
    reason_for_visit: str,
) -> BookingOut:
    patient = repository.get_patient_by_user_id(db, user_id)
    if patient is None:
        raise ProfileNotFoundError(f"No profile linked to user {user_id}.")

    doctor = scheduling_service.get_doctor(db, doctor_id)
    scheduling_service.ensure_slot_available(db, doctor_id, scheduled_at)

    try:
        booking = repository.create_booking(
            db,
            patient_id=patient.id,
            doctor_id=doctor_id,
            scheduled_at=scheduled_at,
            reason_for_visit=reason_for_visit,
        )
    except IntegrityError as exc:
        db.rollback()
        raise scheduling_service.SlotUnavailableError(
            f"Doctor {doctor_id} already has an appointment at {scheduled_at.isoformat()}."
        ) from exc
    db.commit()
    return BookingOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        doctor_id=doctor.id,
        doctor_full_name=doctor.full_name or doctor.email,
        scheduled_at=booking.scheduled_at,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        booked_at=booking.booked_at,
    )


def get_appointments_for_day(db: Session, doctor_id: uuid.UUID, day: date) -> AppointmentsOut:
    """A doctor's full schedule for one day (any status) - powers the calendar."""
    rows = repository.get_scheduled_appointments(db, doctor_id, day)
    doctor_full_name = _doctor_full_name(db, doctor_id)
    entries = [
        BookingDetailOut(
            booking_id=booking.id,
            patient_id=patient.id,
            full_name=patient.full_name,
            doctor_id=doctor_id,
            doctor_full_name=doctor_full_name,
            scheduled_at=booking.scheduled_at,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            booked_at=booking.booked_at,
        )
        for booking, patient in rows
    ]
    return AppointmentsOut(count=len(entries), entries=entries)


def start_consultation(db: Session, doctor_id: uuid.UUID, booking_id: uuid.UUID) -> ConsultationOut:
    row = repository.get_booking_by_id(db, booking_id)
    if row is None:
        raise BookingNotFoundError(f"Booking {booking_id} not found.")
    booking, patient = row
    if booking.doctor_id != doctor_id:
        raise AppointmentOwnershipError(f"Booking {booking_id} does not belong to this doctor.")
    if booking.status != SCHEDULED:
        raise AppointmentNotScheduledError(
            f"Booking {booking_id} is '{booking.status}', not scheduled."
        )
    repository.start_consultation(db, booking)
    db.commit()
    db.refresh(booking)
    return ConsultationOut(
        booking_id=booking.id,
        patient_id=patient.id,
        full_name=patient.full_name,
        reason_for_visit=booking.reason_for_visit,
        status=booking.status,
        scheduled_at=booking.scheduled_at,
        called_at=booking.updated_at,
    )


def get_consultations(db: Session, doctor_id: uuid.UUID) -> ConsultationsOut:
    """Today's in-consultation appointments for this doctor."""
    rows = repository.get_scheduled_appointments(
        db, doctor_id, date.today(), statuses=(IN_CONSULTATION,)
    )
    entries = [
        ConsultationOut(
            booking_id=booking.id,
            patient_id=patient.id,
            full_name=patient.full_name,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            scheduled_at=booking.scheduled_at,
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
            doctor_full_name=_doctor_full_name(db, booking.doctor_id),
            scheduled_at=booking.scheduled_at,
            reason_for_visit=booking.reason_for_visit,
            status=booking.status,
            booked_at=booking.booked_at,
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
        doctor_id=booking.doctor_id,
        doctor_full_name=_doctor_full_name(db, booking.doctor_id),
        scheduled_at=booking.scheduled_at,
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
            doctor_id=booking.doctor_id,
            doctor_full_name=_doctor_full_name(db, booking.doctor_id),
            scheduled_at=booking.scheduled_at,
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
