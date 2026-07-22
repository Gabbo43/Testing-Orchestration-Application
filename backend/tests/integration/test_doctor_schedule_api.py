import uuid
from datetime import date, datetime, time, timezone

from tests.conftest import create_doctor, login, login_as_admin, login_as_doctor


def book(client, doctor_id, name: str, scheduled_at: datetime, reason: str = "checkup"):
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


def test_appointments_for_day_without_session_returns_401(client):
    response = client.get("/api/appointments", params={"date": "2026-08-03"})
    assert response.status_code == 401


def test_appointments_for_day_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/appointments", params={"date": "2026-08-03"})
    assert response.status_code == 403


def test_appointments_for_day_only_includes_that_doctors_that_day(client, db_session):
    doctor = create_doctor(db_session, email="doc-a@example.com")
    other_doctor = create_doctor(db_session, email="doc-b@example.com")
    login_as_admin(client, db_session)
    book(client, doctor.id, "Jane Doe", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc))
    book(client, doctor.id, "Other Day", datetime(2026, 8, 4, 9, 0, tzinfo=timezone.utc))
    book(client, other_doctor.id, "Wrong Doctor", datetime(2026, 8, 3, 9, 30, tzinfo=timezone.utc))
    client.post("/api/auth/logout")

    login(client, doctor.email)
    response = client.get("/api/appointments", params={"date": "2026-08-03"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["entries"][0]["full_name"] == "Jane Doe"


def test_start_consultation_transitions_status(client, db_session):
    # get_consultations is scoped to "today" (per design - it powers the
    # doctor's current in-progress list, not a historical one), so this
    # booking must be scheduled for the real current day, unlike the other
    # tests in this file which use a fixed date for determinism.
    today_at_nine = datetime.combine(date.today(), time(9, 0), tzinfo=timezone.utc)

    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    created = book(client, doctor.id, "Jane Doe", today_at_nine).json()
    client.post("/api/auth/logout")

    login(client, doctor.email)
    response = client.post(f"/api/appointments/{created['booking_id']}/start")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Jane Doe"
    assert body["status"] == "in_consultation"

    consultations = client.get("/api/consultations").json()
    assert consultations["count"] == 1
    assert consultations["entries"][0]["full_name"] == "Jane Doe"


def test_start_consultation_for_unknown_booking_returns_404(client, db_session):
    login_as_doctor(client, db_session)
    response = client.post(f"/api/appointments/{uuid.uuid4()}/start")
    assert response.status_code == 404


def test_start_consultation_for_another_doctors_appointment_returns_403(client, db_session):
    doctor = create_doctor(db_session, email="doc-a@example.com")
    login_as_admin(client, db_session)
    created = book(client, doctor.id, "Jane Doe", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)).json()
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session, email="doc-b@example.com")
    response = client.post(f"/api/appointments/{created['booking_id']}/start")
    assert response.status_code == 403


def test_start_consultation_twice_returns_409(client, db_session):
    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    created = book(client, doctor.id, "Jane Doe", datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)).json()
    client.post("/api/auth/logout")

    login(client, doctor.email)
    client.post(f"/api/appointments/{created['booking_id']}/start")
    second = client.post(f"/api/appointments/{created['booking_id']}/start")
    assert second.status_code == 409


def test_start_consultation_without_session_returns_401(client):
    response = client.post(f"/api/appointments/{uuid.uuid4()}/start")
    assert response.status_code == 401
