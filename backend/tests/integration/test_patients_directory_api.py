import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_doctor


def book(client, db_session, name: str, reason: str = "checkup"):
    doctor = create_doctor(db_session, email=f"doc-{uuid.uuid4().hex[:8]}@example.com")
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "doctor_id": str(doctor.id),
            "scheduled_at": datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc).isoformat(),
            "reason_for_visit": reason,
        },
    )


def test_patients_directory_response_shape(client, db_session):
    login_as_doctor(client, db_session)
    response = client.get("/api/patients")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["entries"])


def test_patients_directory_includes_new_patients_alphabetically(client, db_session):
    # Deliberately unfiltered (see test_appointments_api.py's comment on why
    # this repo's shared test/dev Postgres DB means "assert exact totals" is
    # the wrong test shape here) - assert our own entries are present and
    # correctly ordered relative to each other.
    suffix = uuid.uuid4().hex[:8]
    carol_name = f"Carol Dir {suffix}"
    alice_name = f"Alice Dir {suffix}"
    bob_name = f"Bob Dir {suffix}"

    login_as_admin(client, db_session)
    book(client, db_session, carol_name)
    book(client, db_session, alice_name)
    book(client, db_session, bob_name)

    login_as_doctor(client, db_session)
    response = client.get("/api/patients")
    body = response.json()
    entries_by_name = {entry["full_name"]: entry for entry in body["entries"]}
    assert {alice_name, bob_name, carol_name} <= entries_by_name.keys()
    assert entries_by_name[alice_name]["date_of_birth"] == "1990-01-01"
    assert entries_by_name[alice_name]["contact_phone"] == "+1-555-0100"

    names_in_order = [entry["full_name"] for entry in body["entries"]]
    assert names_in_order.index(alice_name) < names_in_order.index(bob_name) < names_in_order.index(
        carol_name
    )


def test_patients_directory_without_session_returns_401(client):
    response = client.get("/api/patients")
    assert response.status_code == 401


def test_patients_directory_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/patients")
    assert response.status_code == 403
