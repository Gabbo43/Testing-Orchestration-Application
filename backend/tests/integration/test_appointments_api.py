import uuid

from tests.conftest import login_as_admin, login_as_doctor


def book(client, name: str, reason: str = "checkup"):
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": reason,
        },
    )


def test_appointments_response_shape(client, db_session):
    login_as_doctor(client, db_session)
    response = client.get("/api/bookings")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["entries"])


def test_appointments_include_all_statuses_most_recent_first(client, db_session):
    # This endpoint is deliberately unfiltered (unlike /api/queue or
    # /api/consultations), so - since this repo's test DATABASE_URL points at
    # the same Postgres database as dev (see tests/conftest.py) rather than a
    # dedicated test DB - it can see rows left over from other sessions.
    # Assert our own entries are present and correctly ordered/statused
    # relative to each other, not that the whole list is exactly these two.
    suffix = uuid.uuid4().hex[:8]
    alice_name = f"Alice Appt {suffix}"
    bob_name = f"Bob Appt {suffix}"

    login_as_admin(client, db_session)
    book(client, alice_name)
    book(client, bob_name)

    login_as_doctor(client, db_session)
    client.post("/api/queue/call-next")  # moves Alice (front of queue) to in_consultation

    response = client.get("/api/bookings")
    body = response.json()
    entries_by_name = {entry["full_name"]: entry for entry in body["entries"]}
    assert entries_by_name[alice_name]["status"] == "in_consultation"
    assert entries_by_name[bob_name]["status"] == "waiting"

    names_in_order = [entry["full_name"] for entry in body["entries"]]
    assert names_in_order.index(bob_name) < names_in_order.index(alice_name)


def test_appointments_without_session_returns_401(client):
    response = client.get("/api/bookings")
    assert response.status_code == 401


def test_appointments_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/bookings")
    assert response.status_code == 403
