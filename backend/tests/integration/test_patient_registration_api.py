def register(client, email: str, password: str = "password123", **overrides):
    payload = {
        "email": email,
        "password": password,
        "full_name": "Jane Doe",
        "date_of_birth": "1990-01-01",
        **overrides,
    }
    return client.post("/api/auth/register", json=payload)


def test_register_creates_patient_and_logs_in(client):
    response = register(client, "jane@example.com")
    assert response.status_code == 201
    assert response.json() == {"email": "jane@example.com", "role": "patient"}
    assert response.cookies.get("session_id") is not None

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json() == {"email": "jane@example.com", "role": "patient"}


def test_register_creates_a_fetchable_profile(client):
    register(client, "jane@example.com", full_name="Jane Doe", date_of_birth="1990-04-12")

    profile = client.get("/api/patients/me")
    assert profile.status_code == 200
    body = profile.json()
    assert body["full_name"] == "Jane Doe"
    assert body["date_of_birth"] == "1990-04-12"
    assert body["contact_email"] == "jane@example.com"
    assert body["contact_phone"] is None


def test_register_duplicate_email_returns_409(client):
    register(client, "dupe@example.com")
    dupe = register(client, "dupe@example.com")
    assert dupe.status_code == 409
    assert "already exists" in dupe.json()["detail"]


def test_register_cannot_set_admin_role(client):
    response = register(client, "sneaky@example.com", role="admin")
    assert response.status_code == 201
    assert response.json()["role"] == "patient"

    me = client.get("/api/auth/me")
    assert me.json()["role"] == "patient"


def test_register_password_min_length_enforced(client):
    response = register(client, "short@example.com", password="short")
    assert response.status_code == 422


def test_register_requires_full_name_and_date_of_birth(client):
    response = client.post(
        "/api/auth/register", json={"email": "incomplete@example.com", "password": "password123"}
    )
    assert response.status_code == 422
