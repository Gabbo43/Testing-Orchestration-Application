import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_doctor

SLOT_1 = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)
SLOT_2 = datetime(2026, 8, 3, 9, 30, tzinfo=timezone.utc)


def _payload(doctor_id, name, scheduled_at, **overrides):
    return {
        "full_name": name,
        "date_of_birth": "1990-04-12",
        "contact_phone": "+1-555-0100",
        "doctor_id": str(doctor_id),
        "scheduled_at": scheduled_at.isoformat(),
        "reason_for_visit": "Persistent cough",
        **overrides,
    }


def test_create_booking_persists_and_returns_scheduled_status(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    response = client.post("/api/bookings", json=_payload(doctor.id, "Jane Doe", SLOT_1))
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "scheduled"
    assert body["doctor_id"] == str(doctor.id)
    assert body["doctor_full_name"] == doctor.full_name
    assert body["full_name"] == "Jane Doe"


def test_second_booking_for_a_different_slot_also_succeeds(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    first = client.post("/api/bookings", json=_payload(doctor.id, "Jane Doe", SLOT_1))
    second = client.post(
        "/api/bookings",
        json=_payload(
            doctor.id,
            "John Smith",
            SLOT_2,
            contact_phone=None,
            contact_email="john@example.com",
        ),
    )
    assert first.status_code == 201
    assert second.status_code == 201


def test_double_booking_same_doctor_and_slot_returns_409(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    first = client.post("/api/bookings", json=_payload(doctor.id, "Jane Doe", SLOT_1))
    second = client.post(
        "/api/bookings",
        json=_payload(
            doctor.id,
            "John Smith",
            SLOT_1,
            contact_phone=None,
            contact_email="john@example.com",
        ),
    )
    assert first.status_code == 201
    assert second.status_code == 409


def test_booking_with_unknown_doctor_returns_404(client, db_session):
    login_as_admin(client, db_session)
    response = client.post("/api/bookings", json=_payload(uuid.uuid4(), "Jane Doe", SLOT_1))
    assert response.status_code == 404


def test_missing_required_fields_returns_422(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(
        "/api/bookings",
        json={"full_name": "Jane Doe", "contact_phone": "+1-555-0100"},
    )
    assert response.status_code == 422


def test_no_contact_method_returns_422(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    response = client.post(
        "/api/bookings",
        json=_payload(doctor.id, "No Contact", SLOT_1, contact_phone=None),
    )
    assert response.status_code == 422


def test_create_booking_without_session_returns_401(client):
    response = client.post("/api/bookings", json=_payload(uuid.uuid4(), "Jane Doe", SLOT_1))
    assert response.status_code == 401


def test_create_booking_as_doctor_returns_403(client, db_session):
    doctor = create_doctor(db_session, email="other-doc@example.com")
    login_as_doctor(client, db_session)
    response = client.post("/api/bookings", json=_payload(doctor.id, "Jane Doe", SLOT_1))
    assert response.status_code == 403
