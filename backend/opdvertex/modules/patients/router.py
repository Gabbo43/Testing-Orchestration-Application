import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from opdvertex.core.database import get_db
from opdvertex.modules.auth.dependencies import require_role
from opdvertex.modules.auth.models import ADMIN, DOCTOR, PATIENT, User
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
    QueueOut,
    SelfBookingCreate,
)

router = APIRouter(prefix="/api", tags=["patients"])


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(ADMIN)),
) -> BookingOut:
    return service.book_patient(db, payload)


@router.get("/queue", response_model=QueueOut)
def read_queue(
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> QueueOut:
    return service.get_queue(db)


@router.post("/queue/call-next", response_model=ConsultationOut)
def call_next(
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> ConsultationOut:
    try:
        return service.call_next_patient(db)
    except service.NoPatientWaitingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/consultations", response_model=ConsultationsOut)
def read_consultations(
    db: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> ConsultationsOut:
    return service.get_consultations(db)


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
        return service.book_self(db, patient.id, payload.reason_for_visit)
    except service.ProfileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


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
