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
