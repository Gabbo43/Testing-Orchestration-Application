from tests.conftest import login_as_admin, login_as_doctor


def test_create_booking_persists_and_returns_position_one(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-04-12",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": "Persistent cough",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "waiting"
    assert body["queue_position"] == 1
    assert body["full_name"] == "Jane Doe"


def test_second_booking_gets_position_two(client, db_session):
    login_as_admin(client, db_session)
    first = client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-04-12",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": "Persistent cough",
        },
    )
    second = client.post(
        "/api/bookings",
        json={
            "full_name": "John Smith",
            "date_of_birth": "1985-01-01",
            "contact_email": "john@example.com",
            "reason_for_visit": "Follow-up",
        },
    )
    assert first.json()["queue_position"] == 1
    assert second.json()["queue_position"] == 2


def test_missing_required_fields_returns_422(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(
        "/api/bookings",
        json={"full_name": "Jane Doe", "contact_phone": "+1-555-0100"},
    )
    assert response.status_code == 422


def test_no_contact_method_returns_422(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(
        "/api/bookings",
        json={
            "full_name": "No Contact",
            "date_of_birth": "2000-01-01",
            "reason_for_visit": "test",
        },
    )
    assert response.status_code == 422


def test_create_booking_without_session_returns_401(client):
    response = client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-04-12",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": "Persistent cough",
        },
    )
    assert response.status_code == 401


def test_create_booking_as_doctor_returns_403(client, db_session):
    login_as_doctor(client, db_session)
    response = client.post(
        "/api/bookings",
        json={
            "full_name": "Jane Doe",
            "date_of_birth": "1990-04-12",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": "Persistent cough",
        },
    )
    assert response.status_code == 403
