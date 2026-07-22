import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class SuggestionOut(BaseModel):
    id: str
    text: str
    status: Literal["pending", "accepted", "rejected"]


class NoteOut(BaseModel):
    booking_id: uuid.UUID
    history: str
    examination: str
    diagnosis: str
    medications: list[str]
    suggestions: list[SuggestionOut]
    prescription_status: Literal["draft", "approved"]
    approved_at: datetime | None
    sent_at: datetime | None
    sent_to: str | None
    generation_ms: int
    created_at: datetime
    updated_at: datetime


class ResolveSuggestionRequest(BaseModel):
    accept: bool


class UpdateMedicationsRequest(BaseModel):
    medications: list[str]


class PrescriptionSummaryOut(BaseModel):
    booking_id: uuid.UUID
    full_name: str
    prescription_status: Literal["draft", "approved"]
    medications: list[str]
    sent_at: datetime | None


class PrescriptionsOut(BaseModel):
    count: int
    entries: list[PrescriptionSummaryOut]


class MyPrescriptionOut(BaseModel):
    booking_id: uuid.UUID
    doctor_full_name: str
    scheduled_at: datetime
    diagnosis: str
    medications: list[str]
    approved_at: datetime | None
    sent_at: datetime | None


class MyPrescriptionsOut(BaseModel):
    count: int
    entries: list[MyPrescriptionOut]
