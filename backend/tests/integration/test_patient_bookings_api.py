from tests.conftest import login_as_admin, login_as_doctor, login_as_patient


def book(client, name: str, email: str, reason: str = "checkup"):
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_email": email,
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
    book(client, "Jane Doe", "jane@example.com", "First visit")
    book(client, "Jane Doe", "jane@example.com", "Second visit")
    book(client, "Other Person", "other@example.com", "Unrelated visit")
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
    book(client, "Jane Doe", "jane@example.com")
    book(client, "Other Person", "other@example.com")
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="other@example.com")
    response = client.get("/api/patients/me/bookings")
    body = response.json()
    assert body["count"] == 1
    assert body["entries"][0]["reason_for_visit"] == "checkup"


def test_my_bookings_email_match_is_case_insensitive(client, db_session):
    login_as_admin(client, db_session)
    book(client, "Jane Doe", "Jane@Example.com")
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/bookings")
    assert response.json()["count"] == 1


def test_my_bookings_computes_queue_position_for_waiting_and_nulls_for_others(client, db_session):
    login_as_admin(client, db_session)
    booking_resp = book(client, "Jane Doe", "jane@example.com", "Waiting visit")
    booking_id = booking_resp.json()["booking_id"]
    book(client, "Other Person", "other@example.com", "Filler")
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    before = client.get("/api/patients/me/bookings").json()
    entry_before = next(e for e in before["entries"] if e["booking_id"] == booking_id)
    assert entry_before["status"] == "waiting"
    assert entry_before["queue_position"] == 1
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    client.post("/api/queue/call-next")  # Jane is front of queue, gets called in
    client.post("/api/auth/logout")

    # Jane's account already exists from the earlier login_as_patient call;
    # log back in directly rather than re-registering (which would 409/conflict
    # on the unique email constraint).
    client.post("/api/auth/login", json={"email": "jane@example.com", "password": "secret123"})
    after = client.get("/api/patients/me/bookings").json()
    entry_after = next(e for e in after["entries"] if e["booking_id"] == booking_id)
    assert entry_after["status"] == "in_consultation"
    assert entry_after["queue_position"] is None
