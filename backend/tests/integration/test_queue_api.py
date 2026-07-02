import uuid

from opdvertex.modules.patients import repository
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


def test_empty_queue(client, db_session):
    login_as_doctor(client, db_session)
    response = client.get("/api/queue")
    assert response.status_code == 200
    assert response.json() == {"count": 0, "entries": []}


def test_queue_returns_entries_in_fifo_order(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")
    book(client, "Bob")
    book(client, "Carol")

    login_as_doctor(client, db_session)
    response = client.get("/api/queue")
    body = response.json()
    assert body["count"] == 3
    names_in_order = [entry["full_name"] for entry in body["entries"]]
    assert names_in_order == ["Alice", "Bob", "Carol"]
    positions = [entry["queue_position"] for entry in body["entries"]]
    assert positions == [1, 2, 3]


def test_completed_booking_excluded_from_queue(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")
    bob_response = book(client, "Bob")
    bob_booking_id = bob_response.json()["booking_id"]

    bob_booking = db_session.get(repository.Booking, uuid.UUID(bob_booking_id))
    bob_booking.status = "completed"
    db_session.commit()

    login_as_doctor(client, db_session)
    response = client.get("/api/queue")
    body = response.json()
    names = [entry["full_name"] for entry in body["entries"]]
    assert names == ["Alice"]
    assert body["count"] == 1


def test_queue_without_session_returns_401(client):
    response = client.get("/api/queue")
    assert response.status_code == 401


def test_queue_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/queue")
    assert response.status_code == 403
