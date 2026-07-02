import uuid
from datetime import datetime

from pydantic import BaseModel


class NoteOut(BaseModel):
    booking_id: uuid.UUID
    history: str
    examination: str
    diagnosis: str
    medications: list[str]
    created_at: datetime
    updated_at: datetime
