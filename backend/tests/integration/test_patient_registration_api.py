def test_register_creates_patient_and_logs_in(client):
    response = client.post(
        "/api/auth/register", json={"email": "jane@example.com", "password": "password123"}
    )
    assert response.status_code == 201
    assert response.json() == {"email": "jane@example.com", "role": "patient"}
    assert response.cookies.get("session_id") is not None

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json() == {"email": "jane@example.com", "role": "patient"}


def test_register_duplicate_email_returns_409(client):
    client.post("/api/auth/register", json={"email": "dupe@example.com", "password": "password123"})
    dupe = client.post(
        "/api/auth/register", json={"email": "dupe@example.com", "password": "password123"}
    )
    assert dupe.status_code == 409
    assert "already exists" in dupe.json()["detail"]


def test_register_cannot_set_admin_role(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "sneaky@example.com", "password": "password123", "role": "admin"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "patient"

    me = client.get("/api/auth/me")
    assert me.json()["role"] == "patient"


def test_register_password_min_length_enforced(client):
    response = client.post(
        "/api/auth/register", json={"email": "short@example.com", "password": "short"}
    )
    assert response.status_code == 422
