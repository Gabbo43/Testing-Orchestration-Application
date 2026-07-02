from tests.conftest import login_as_admin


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

    client.post("/api/queue/call-next")

    consultations = client.get("/api/consultations").json()
    assert consultations["count"] == 1
    assert consultations["entries"][0]["full_name"] == "Alice"
    assert consultations["entries"][0]["status"] == "in_consultation"


def test_call_next_with_empty_queue_returns_404(client):
    # POST /api/queue/call-next isn't role-gated (KAN-18's territory); no
    # booking is created here, so no login is needed either.
    response = client.post("/api/queue/call-next")
    assert response.status_code == 404


def test_sequential_calls_process_fifo_order(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Alice")
    book(client, "Bob")
    book(client, "Carol")

    first = client.post("/api/queue/call-next").json()
    second = client.post("/api/queue/call-next").json()

    assert first["full_name"] == "Alice"
    assert second["full_name"] == "Bob"

    queue = client.get("/api/queue").json()
    assert [entry["full_name"] for entry in queue["entries"]] == ["Carol"]

    consultations = client.get("/api/consultations").json()
    names = [entry["full_name"] for entry in consultations["entries"]]
    assert names == ["Alice", "Bob"]
