import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, model_validator


class BookingCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    date_of_birth: date
    contact_phone: str | None = Field(default=None, max_length=30)
    contact_email: EmailStr | None = None
    reason_for_visit: str = Field(min_length=1)

    @model_validator(mode="after")
    def require_contact_method(self) -> "BookingCreate":
        if not self.contact_phone and not self.contact_email:
            raise ValueError("At least one of contact_phone or contact_email is required")
        return self


class BookingOut(BaseModel):
    booking_id: uuid.UUID
    patient_id: uuid.UUID
    full_name: str
    reason_for_visit: str
    status: str
    booked_at: datetime
    queue_position: int


class QueueOut(BaseModel):
    count: int
    entries: list[BookingOut]


class ConsultationOut(BaseModel):
    booking_id: uuid.UUID
    patient_id: uuid.UUID
    full_name: str
    reason_for_visit: str
    status: str
    called_at: datetime


class ConsultationsOut(BaseModel):
    count: int
    entries: list[ConsultationOut]


class MyBookingOut(BaseModel):
    booking_id: uuid.UUID
    reason_for_visit: str
    status: str
    booked_at: datetime
    queue_position: int | None = None


class MyBookingsOut(BaseModel):
    count: int
    entries: list[MyBookingOut]


class BookingDetailOut(BaseModel):
    booking_id: uuid.UUID
    patient_id: uuid.UUID
    full_name: str
    reason_for_visit: str
    status: str
    booked_at: datetime


class AppointmentsOut(BaseModel):
    count: int
    entries: list[BookingDetailOut]


class PatientOut(BaseModel):
    patient_id: uuid.UUID
    full_name: str
    date_of_birth: date
    contact_phone: str | None
    contact_email: str | None


class PatientsOut(BaseModel):
    count: int
    entries: list[PatientOut]


class PatientProfileOut(BaseModel):
    patient_id: uuid.UUID
    full_name: str
    date_of_birth: date
    contact_phone: str | None
    contact_email: str | None


class SelfBookingCreate(BaseModel):
    reason_for_visit: str = Field(min_length=1)
