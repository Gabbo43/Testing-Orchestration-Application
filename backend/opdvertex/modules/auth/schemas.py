import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

Role = Literal["admin", "doctor", "patient"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class LoginOut(BaseModel):
    email: str
    role: str


class MeOut(BaseModel):
    email: str
    role: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: Role
    # Only meaningful for doctors - shown when picking a doctor for a
    # scheduled appointment. Falls back to email when unset.
    full_name: str | None = Field(default=None, max_length=200)


class PatientRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=200)
    date_of_birth: date
    contact_phone: str | None = Field(default=None, max_length=30)


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    full_name: str | None
