import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_doctor, login_as_patient

SLOT_1 = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)


def register(client, email: str, password: str = "password123", **overrides):
    payload = {
        "email": email,
        "password": password,
        "full_name": "Jane Doe",
        "date_of_birth": "1990-04-12",
        **overrides,
    }
    return client.post("/api/auth/register", json=payload)


# --- GET /api/patients/me ---------------------------------------------------


def test_my_profile_requires_patient_role(client, db_session):
    unauth = client.get("/api/patients/me")
    assert unauth.status_code == 401

    login_as_admin(client, db_session)
    as_admin = client.get("/api/patients/me")
    assert as_admin.status_code == 403
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    as_doctor = client.get("/api/patients/me")
    assert as_doctor.status_code == 403


def test_my_profile_returns_404_when_unlinked(client, db_session):
    # login_as_patient creates a bare users row directly (test convenience),
    # bypassing /api/auth/register entirely - so it has no linked Patient,
    # same as an account seeded before KAN-31 or created any other way that
    # skips self-registration.
    login_as_patient(client, db_session)
    response = client.get("/api/patients/me")
    assert response.status_code == 404


def test_my_profile_returns_registered_data(client):
    register(
        client,
        "profile@example.com",
        full_name="Profile Person",
        date_of_birth="1985-06-15",
        contact_phone="+1-555-0199",
    )

    response = client.get("/api/patients/me")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Profile Person"
    assert body["date_of_birth"] == "1985-06-15"
    assert body["contact_phone"] == "+1-555-0199"
    assert body["contact_email"] == "profile@example.com"


# --- POST /api/patients/me/bookings -----------------------------------------


def test_self_booking_requires_patient_role(client, db_session):
    doctor = create_doctor(db_session)
    payload = {
        "doctor_id": str(doctor.id),
        "scheduled_at": SLOT_1.isoformat(),
        "reason_for_visit": "checkup",
    }
    unauth = client.post("/api/patients/me/bookings", json=payload)
    assert unauth.status_code == 401

    login_as_admin(client, db_session)
    as_admin = client.post("/api/patients/me/bookings", json=payload)
    assert as_admin.status_code == 403


def test_self_booking_returns_404_when_unlinked(client, db_session):
    doctor = create_doctor(db_session)
    login_as_patient(client, db_session)
    response = client.post(
        "/api/patients/me/bookings",
        json={"doctor_id": str(doctor.id), "scheduled_at": SLOT_1.isoformat(), "reason_for_visit": "checkup"},
    )
    assert response.status_code == 404


def test_self_booking_with_unknown_doctor_returns_404(client, db_session):
    register(client, "unknowndoc@example.com")
    response = client.post(
        "/api/patients/me/bookings",
        json={"doctor_id": str(uuid.uuid4()), "scheduled_at": SLOT_1.isoformat(), "reason_for_visit": "checkup"},
    )
    assert response.status_code == 404


def test_self_booking_creates_booking_and_appears_in_my_bookings(client, db_session):
    doctor = create_doctor(db_session)
    register(client, "selfbook@example.com")

    response = client.post(
        "/api/patients/me/bookings",
        json={
            "doctor_id": str(doctor.id),
            "scheduled_at": SLOT_1.isoformat(),
            "reason_for_visit": "Persistent cough",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["reason_for_visit"] == "Persistent cough"
    assert body["status"] == "scheduled"
    assert body["doctor_full_name"] == doctor.full_name
    assert body["full_name"] == "Jane Doe"

    mine = client.get("/api/patients/me/bookings").json()
    assert mine["count"] == 1
    assert mine["entries"][0]["reason_for_visit"] == "Persistent cough"


def test_self_booking_conflicting_slot_returns_409(client, db_session):
    doctor = create_doctor(db_session)
    register(client, "selfbook2@example.com")
    payload = {
        "doctor_id": str(doctor.id),
        "scheduled_at": SLOT_1.isoformat(),
        "reason_for_visit": "checkup",
    }
    first = client.post("/api/patients/me/bookings", json=payload)
    second = client.post("/api/patients/me/bookings", json=payload)
    assert first.status_code == 201
    assert second.status_code == 409


def test_self_booking_requires_non_empty_reason(client, db_session):
    doctor = create_doctor(db_session)
    register(client, "emptyreason@example.com")
    response = client.post(
        "/api/patients/me/bookings",
        json={"doctor_id": str(doctor.id), "scheduled_at": SLOT_1.isoformat(), "reason_for_visit": ""},
    )
    assert response.status_code == 422
