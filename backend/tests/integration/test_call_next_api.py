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


def test_call_next_transitions_front_of_queue_to_in_consultation(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")
    book(client, "Bob")

    login_as_doctor(client, db_session)
    response = client.post("/api/queue/call-next")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Alice"
    assert body["status"] == "in_consultation"

    queue = client.get("/api/queue").json()
    assert [entry["full_name"] for entry in queue["entries"]] == ["Bob"]
    assert queue["entries"][0]["queue_position"] == 1


def test_call_next_appears_in_consultations_list(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")

    login_as_doctor(client, db_session)
    client.post("/api/queue/call-next")

    consultations = client.get("/api/consultations").json()
    assert consultations["count"] == 1
    assert consultations["entries"][0]["full_name"] == "Alice"
    assert consultations["entries"][0]["status"] == "in_consultation"


def test_call_next_with_empty_queue_returns_404(client, db_session):
    login_as_doctor(client, db_session)
    response = client.post("/api/queue/call-next")
    assert response.status_code == 404


def test_call_next_without_session_returns_401(client):
    response = client.post("/api/queue/call-next")
    assert response.status_code == 401


def test_call_next_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.post("/api/queue/call-next")
    assert response.status_code == 403


def test_sequential_calls_process_fifo_order(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")
    book(client, "Bob")
    book(client, "Carol")

    login_as_doctor(client, db_session)
    first = client.post("/api/queue/call-next").json()
    second = client.post("/api/queue/call-next").json()

    assert first["full_name"] == "Alice"
    assert second["full_name"] == "Bob"

    queue = client.get("/api/queue").json()
    assert [entry["full_name"] for entry in queue["entries"]] == ["Carol"]

    consultations = client.get("/api/consultations").json()
    names = [entry["full_name"] for entry in consultations["entries"]]
    assert names == ["Alice", "Bob"]
