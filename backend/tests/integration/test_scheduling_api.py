import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_patient


def test_list_doctors_without_session_returns_401(client):
    response = client.get("/api/doctors")
    assert response.status_code == 401


def test_list_doctors_includes_full_name(client, db_session):
    suffix = uuid.uuid4().hex[:8]
    doctor = create_doctor(db_session, email=f"doc-{suffix}@example.com", full_name=f"Dr. {suffix}")
    login_as_patient(client, db_session)

    response = client.get("/api/doctors")
    assert response.status_code == 200
    body = response.json()
    entries_by_id = {entry["doctor_id"]: entry for entry in body["entries"]}
    assert entries_by_id[str(doctor.id)]["full_name"] == f"Dr. {suffix}"


def test_availability_without_session_returns_401(client):
    response = client.get(
        f"/api/doctors/{uuid.uuid4()}/availability", params={"date": "2026-08-03"}
    )
    assert response.status_code == 401


def test_availability_for_unknown_doctor_returns_404(client, db_session):
    login_as_patient(client, db_session)
    response = client.get(
        f"/api/doctors/{uuid.uuid4()}/availability", params={"date": "2026-08-03"}
    )
    assert response.status_code == 404


def test_availability_lists_slots_within_clinic_hours(client, db_session):
    doctor = create_doctor(db_session)
    login_as_patient(client, db_session)

    response = client.get(
        f"/api/doctors/{doctor.id}/availability", params={"date": "2026-08-03"}
    )
    assert response.status_code == 200
    slots = response.json()["slots"]
    assert "2026-08-03T09:00:00Z" in slots or "2026-08-03T09:00:00+00:00" in slots
    assert len(slots) == 16  # 09:00-17:00 in 30-minute increments


def test_availability_excludes_booked_slot(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    scheduled_at = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)
    client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "doctor_id": str(doctor.id),
            "scheduled_at": scheduled_at.isoformat(),
            "reason_for_visit": "checkup",
        },
    )
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="other-patient@example.com")
    response = client.get(
        f"/api/doctors/{doctor.id}/availability", params={"date": "2026-08-03"}
    )
    slots = response.json()["slots"]
    assert len(slots) == 15
