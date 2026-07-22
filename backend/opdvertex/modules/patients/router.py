import uuid
from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database
from sqlalchemy.orm import Session

from opdvertex.core.database import get_db
from opdvertex.core.mongo import get_mongo_db
from opdvertex.modules.auth.dependencies import require_role
from opdvertex.modules.auth.models import ADMIN, DOCTOR, PATIENT, User
from opdvertex.modules.notes import service as notes_service
from opdvertex.modules.notes.schemas import MyPrescriptionsOut
from opdvertex.modules.patients import service
from opdvertex.modules.patients.schemas import (
    AppointmentsOut,
    BookingCreate,
    BookingDetailOut,
    BookingOut,
    ConsultationOut,
    ConsultationsOut,
    MyBookingsOut,
    PatientProfileOut,
    PatientsOut,
    SelfBookingCreate,
)
from opdvertex.modules.scheduling.service import DoctorNotFoundError, SlotUnavailableError

router = APIRouter(prefix="/api", tags=["patients"])


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(ADMIN)),
) -> BookingOut:
    try:
        return service.book_patient(db, payload)
    except DoctorNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SlotUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/appointments", response_model=AppointmentsOut)
def read_appointments(
    date: date_type = Query(...),
    db: Session = Depends(get_db),
    doctor: User = Depends(require_role(DOCTOR)),
) -> AppointmentsOut:
    return service.get_appointments_for_day(db, doctor.id, date)


@router.post("/appointments/{booking_id}/start", response_model=ConsultationOut)
def start_appointment(
    booking_id: uuid.UUID,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_role(DOCTOR)),
) -> ConsultationOut:
    try:
        return service.start_consultation(db, doctor.id, booking_id)
    except service.BookingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except service.AppointmentOwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except service.AppointmentNotScheduledError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/consultations", response_model=ConsultationsOut)
def read_consultations(
    db: Session = Depends(get_db),
    doctor: User = Depends(require_role(DOCTOR)),
) -> ConsultationsOut:
    return service.get_consultations(db, doctor.id)


@router.get("/patients/me/bookings", response_model=MyBookingsOut)
def read_my_bookings(
    db: Session = Depends(get_db),
    patient: User = Depends(require_role(PATIENT)),
) -> MyBookingsOut:
    return service.get_my_bookings(db, patient.email)


@router.post("/patients/me/bookings", response_model=BookingOut, status_code=201)
def create_my_booking(
    payload: SelfBookingCreate,
    db: Session = Depends(get_db),
    patient: User = Depends(require_role(PATIENT)),
) -> BookingOut:
    try:
        return service.book_self(
            db, patient.id, payload.doctor_id, payload.scheduled_at, payload.reason_for_visit
        )
    except service.ProfileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DoctorNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SlotUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/patients/me/prescriptions", response_model=MyPrescriptionsOut)
def read_my_prescriptions(
    db: Session = Depends(get_db),
    mongo_db: Database = Depends(get_mongo_db),
    patient: User = Depends(require_role(PATIENT)),
) -> MyPrescriptionsOut:
    return notes_service.get_my_prescriptions(mongo_db, db, patient.email)


@router.get("/patients/me", response_model=PatientProfileOut)
def read_my_profile(
    db: Session = Depends(get_db),
    patient: User = Depends(require_role(PATIENT)),
) -> PatientProfileOut:
    try:
        return service.get_my_profile(db, patient.id)
    except service.ProfileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/bookings/{booking_id}", response_model=BookingDetailOut)
def read_booking(
    booking_id: uuid.UUID,
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> BookingDetailOut:
    try:
        return service.get_booking(db, booking_id)
    except service.BookingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/bookings", response_model=AppointmentsOut)
def read_all_bookings(
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> AppointmentsOut:
    return service.get_all_bookings(db)


@router.get("/patients", response_model=PatientsOut)
def read_all_patients(
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> PatientsOut:
    return service.get_all_patients(db)
