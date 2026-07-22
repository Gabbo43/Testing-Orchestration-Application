from tests.conftest import login_as_admin, login_as_doctor, login_as_patient


def register(client, email: str, password: str = "password123", **overrides):
    payload = {
        "email": email,
        "password": password,
        "full_name": "Jane Doe",
        "date_of_birth": "1990-04-12",
        **overrides,
    }
    return client.post("/api/auth/register", json=payload)


# --- GET /api/patients/me ---------------------------------------------------


def test_my_profile_requires_patient_role(client, db_session):
    unauth = client.get("/api/patients/me")
    assert unauth.status_code == 401

    login_as_admin(client, db_session)
    as_admin = client.get("/api/patients/me")
    assert as_admin.status_code == 403
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    as_doctor = client.get("/api/patients/me")
    assert as_doctor.status_code == 403


def test_my_profile_returns_404_when_unlinked(client, db_session):
    # login_as_patient creates a bare users row directly (test convenience),
    # bypassing /api/auth/register entirely - so it has no linked Patient,
    # same as an account seeded before KAN-31 or created any other way that
    # skips self-registration.
    login_as_patient(client, db_session)
    response = client.get("/api/patients/me")
    assert response.status_code == 404


def test_my_profile_returns_registered_data(client):
    register(
        client,
        "profile@example.com",
        full_name="Profile Person",
        date_of_birth="1985-06-15",
        contact_phone="+1-555-0199",
    )

    response = client.get("/api/patients/me")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Profile Person"
    assert body["date_of_birth"] == "1985-06-15"
    assert body["contact_phone"] == "+1-555-0199"
    assert body["contact_email"] == "profile@example.com"


# --- POST /api/patients/me/bookings -----------------------------------------


def test_self_booking_requires_patient_role(client, db_session):
    unauth = client.post("/api/patients/me/bookings", json={"reason_for_visit": "checkup"})
    assert unauth.status_code == 401

    login_as_admin(client, db_session)
    as_admin = client.post("/api/patients/me/bookings", json={"reason_for_visit": "checkup"})
    assert as_admin.status_code == 403


def test_self_booking_returns_404_when_unlinked(client, db_session):
    login_as_patient(client, db_session)
    response = client.post("/api/patients/me/bookings", json={"reason_for_visit": "checkup"})
    assert response.status_code == 404


def test_self_booking_creates_booking_and_appears_in_my_bookings(client):
    register(client, "selfbook@example.com")

    response = client.post("/api/patients/me/bookings", json={"reason_for_visit": "Persistent cough"})
    assert response.status_code == 201
    body = response.json()
    assert body["reason_for_visit"] == "Persistent cough"
    assert body["status"] == "waiting"
    assert body["queue_position"] == 1
    assert body["full_name"] == "Jane Doe"

    mine = client.get("/api/patients/me/bookings").json()
    assert mine["count"] == 1
    assert mine["entries"][0]["reason_for_visit"] == "Persistent cough"


def test_self_booking_requires_non_empty_reason(client):
    register(client, "emptyreason@example.com")
    response = client.post("/api/patients/me/bookings", json={"reason_for_visit": ""})
    assert response.status_code == 422
