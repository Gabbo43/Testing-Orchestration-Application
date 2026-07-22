import uuid

import pytest
from pydantic import ValidationError

from opdvertex.modules.patients.schemas import BookingCreate

VALID_BASE = {
    "full_name": "Jane Doe",
    "date_of_birth": "1990-04-12",
    "doctor_id": str(uuid.uuid4()),
    "scheduled_at": "2026-08-03T09:00:00Z",
    "reason_for_visit": "Persistent cough",
}


def test_accepts_phone_only():
    booking = BookingCreate(**VALID_BASE, contact_phone="+1-555-0100")
    assert booking.contact_phone == "+1-555-0100"


def test_accepts_email_only():
    booking = BookingCreate(**VALID_BASE, contact_email="jane@example.com")
    assert booking.contact_email == "jane@example.com"


def test_rejects_no_contact_method():
    with pytest.raises(ValidationError, match="At least one of contact_phone or contact_email"):
        BookingCreate(**VALID_BASE)


def test_rejects_missing_reason_for_visit():
    payload = {**VALID_BASE, "contact_phone": "+1-555-0100"}
    payload.pop("reason_for_visit")
    with pytest.raises(ValidationError):
        BookingCreate(**payload)


def test_rejects_empty_full_name():
    payload = {**VALID_BASE, "contact_phone": "+1-555-0100", "full_name": ""}
    with pytest.raises(ValidationError):
        BookingCreate(**payload)
