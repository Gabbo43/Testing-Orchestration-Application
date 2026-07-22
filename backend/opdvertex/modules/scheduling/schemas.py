import uuid
from datetime import datetime

from pydantic import BaseModel


class DoctorOut(BaseModel):
    doctor_id: uuid.UUID
    full_name: str


class DoctorsOut(BaseModel):
    count: int
    entries: list[DoctorOut]


class AvailableSlotsOut(BaseModel):
    slots: list[datetime]
