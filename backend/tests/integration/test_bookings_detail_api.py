import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login, login_as_admin, login_as_doctor

SLOT_1 = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)


def book(client, doctor_id, name="Jane Doe", reason="Persistent cough", scheduled_at=SLOT_1):
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "doctor_id": str(doctor_id),
            "scheduled_at": scheduled_at.isoformat(),
            "reason_for_visit": reason,
        },
    )


def test_get_booking_without_session_returns_401(client):
    response = client.get(f"/api/bookings/{uuid.uuid4()}")
    assert response.status_code == 401


def test_get_booking_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get(f"/api/bookings/{uuid.uuid4()}")
    assert response.status_code == 403


def test_get_booking_as_doctor_returns_details(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    created = book(client, doctor.id).json()
    client.post("/api/auth/logout")

    login(client, doctor.email)
    response = client.get(f"/api/bookings/{created['booking_id']}")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Jane Doe"
    assert body["reason_for_visit"] == "Persistent cough"
    assert body["status"] == "scheduled"
    assert body["doctor_full_name"] == doctor.full_name


def test_get_nonexistent_booking_returns_404(client, db_session):
    login_as_doctor(client, db_session)
    response = client.get(f"/api/bookings/{uuid.uuid4()}")
    assert response.status_code == 404
