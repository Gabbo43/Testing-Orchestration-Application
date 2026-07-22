import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login, login_as_admin, login_as_doctor, login_as_patient


def book(client, db_session, name: str, email: str, scheduled_at: datetime, reason: str = "checkup"):
    doctor = create_doctor(db_session, email=f"doc-{uuid.uuid4().hex[:8]}@example.com")
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_email": email,
            "doctor_id": str(doctor.id),
            "scheduled_at": scheduled_at.isoformat(),
            "reason_for_visit": reason,
        },
    )


def test_my_bookings_requires_patient_role(client, db_session):
    unauth = client.get("/api/patients/me/bookings")
    assert unauth.status_code == 401

    login_as_admin(client, db_session)
    as_admin = client.get("/api/patients/me/bookings")
    assert as_admin.status_code == 403
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    as_doctor = client.get("/api/patients/me/bookings")
    assert as_doctor.status_code == 403


def test_my_bookings_returns_only_own_bookings_ordered_by_recency(client, db_session):
    login_as_admin(client, db_session)
    book(client, db_session, "Jane Doe", "jane@example.com", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc), "First visit")
    book(client, db_session, "Jane Doe", "jane@example.com", datetime(2026, 8, 3, 9, 30, tzinfo=timezone.utc), "Second visit")
    book(client, db_session, "Other Person", "other@example.com", datetime(2026, 8, 3, 10, 0, tzinfo=timezone.utc), "Unrelated visit")
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/bookings")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    reasons = [entry["reason_for_visit"] for entry in body["entries"]]
    assert reasons == ["Second visit", "First visit"]


def test_my_bookings_excludes_other_patient_even_with_shared_status(client, db_session):
    login_as_admin(client, db_session)
    book(client, db_session, "Jane Doe", "jane@example.com", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc))
    book(client, db_session, "Other Person", "other@example.com", datetime(2026, 8, 3, 9, 30, tzinfo=timezone.utc))
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="other@example.com")
    response = client.get("/api/patients/me/bookings")
    body = response.json()
    assert body["count"] == 1
    assert body["entries"][0]["reason_for_visit"] == "checkup"


def test_my_bookings_email_match_is_case_insensitive(client, db_session):
    login_as_admin(client, db_session)
    book(client, db_session, "Jane Doe", "Jane@Example.com", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc))
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/bookings")
    assert response.json()["count"] == 1


def test_my_bookings_reflects_status_transition_after_consultation_starts(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    booking_resp = client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-01-01",
            "contact_email": "jane@example.com",
            "doctor_id": str(doctor.id),
            "scheduled_at": datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc).isoformat(),
            "reason_for_visit": "Waiting visit",
        },
    )
    booking_id = booking_resp.json()["booking_id"]
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    before = client.get("/api/patients/me/bookings").json()
    entry_before = next(e for e in before["entries"] if e["booking_id"] == booking_id)
    assert entry_before["status"] == "scheduled"
    assert entry_before["doctor_full_name"] == doctor.full_name
    client.post("/api/auth/logout")

    login(client, doctor.email)
    client.post(f"/api/appointments/{booking_id}/start")
    client.post("/api/auth/logout")

    # Jane's account already exists from the earlier login_as_patient call;
    # log back in directly rather than re-registering (which would 409/conflict
    # on the unique email constraint).
    login(client, "jane@example.com")
    after = client.get("/api/patients/me/bookings").json()
    entry_after = next(e for e in after["entries"] if e["booking_id"] == booking_id)
    assert entry_after["status"] == "in_consultation"
