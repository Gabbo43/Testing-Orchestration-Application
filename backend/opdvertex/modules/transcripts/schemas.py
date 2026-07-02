import uuid
from datetime import datetime

from pydantic import BaseModel


class TranscriptOut(BaseModel):
    booking_id: uuid.UUID
    text: str
    created_at: datetime
    updated_at: datetime
