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
    created_at: datetime
    updated_at: datetime


class ResolveSuggestionRequest(BaseModel):
    accept: bool
