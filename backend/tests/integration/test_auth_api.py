from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from opdvertex.modules.auth import repository, security
from opdvertex.modules.auth.models import UserSession


def make_user(db_session, email="admin@example.com", password="password123", role="admin"):
    user = repository.create_user(
        db_session, email=email, password_hash=security.hash_password(password), role=role
    )
    db_session.commit()
    return user


def test_valid_login_sets_cookie_and_returns_role(client, db_session):
    make_user(db_session, email="admin@example.com", password="secret123", role="admin")

    response = client.post(
        "/api/auth/login", json={"email": "admin@example.com", "password": "secret123"}
    )
    assert response.status_code == 200
    assert response.json() == {"email": "admin@example.com", "role": "admin"}
    assert response.cookies.get("session_id") is not None


def test_wrong_password_and_unknown_email_get_identical_error(client, db_session):
    make_user(db_session, email="admin@example.com", password="secret123", role="admin")

    wrong_password = client.post(
        "/api/auth/login", json={"email": "admin@example.com", "password": "nope"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "whatever"}
    )
    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == unknown_email.json()["detail"]


def test_me_requires_valid_session(client, db_session):
    assert client.get("/api/auth/me").status_code == 401

    make_user(db_session, email="doc@example.com", password="secret123", role="doctor")
    client.post("/api/auth/login", json={"email": "doc@example.com", "password": "secret123"})

    authed = client.get("/api/auth/me")
    assert authed.status_code == 200
    assert authed.json() == {"email": "doc@example.com", "role": "doctor"}


def test_logout_invalidates_session(client, db_session):
    make_user(db_session, email="doc@example.com", password="secret123", role="doctor")
    client.post("/api/auth/login", json={"email": "doc@example.com", "password": "secret123"})
    assert client.get("/api/auth/me").status_code == 200

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    remaining = db_session.execute(select(UserSession)).scalars().all()
    assert remaining == []


def test_expired_session_is_rejected(client, db_session):
    user = make_user(db_session, email="doc@example.com", password="secret123", role="doctor")
    expired_token = "expired-token-value"
    db_session.add(
        UserSession(
            token_hash=security.hash_token(expired_token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
    )
    db_session.commit()

    client.cookies.set("session_id", expired_token)
    assert client.get("/api/auth/me").status_code == 401


def test_create_user_requires_admin_role(client, db_session):
    unauth = client.post(
        "/api/auth/users",
        json={"email": "new@example.com", "password": "password123", "role": "doctor"},
    )
    assert unauth.status_code == 401

    make_user(db_session, email="doc@example.com", password="secret123", role="doctor")
    client.post("/api/auth/login", json={"email": "doc@example.com", "password": "secret123"})
    as_doctor = client.post(
        "/api/auth/users",
        json={"email": "new@example.com", "password": "password123", "role": "doctor"},
    )
    assert as_doctor.status_code == 403
    client.post("/api/auth/logout")

    make_user(db_session, email="admin@example.com", password="secret123", role="admin")
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "secret123"})
    as_admin = client.post(
        "/api/auth/users",
        json={"email": "new@example.com", "password": "password123", "role": "doctor"},
    )
    assert as_admin.status_code == 201
    body = as_admin.json()
    assert body["email"] == "new@example.com"
    assert body["role"] == "doctor"
    assert "password" not in body
    assert "password_hash" not in body

    client.post("/api/auth/logout")
    login_as_new_user = client.post(
        "/api/auth/login", json={"email": "new@example.com", "password": "password123"}
    )
    assert login_as_new_user.status_code == 200


def test_created_user_password_is_hashed_and_verifiable(client, db_session):
    make_user(db_session, email="admin2@example.com", password="secret123", role="admin")
    client.post("/api/auth/login", json={"email": "admin2@example.com", "password": "secret123"})
    client.post(
        "/api/auth/users",
        json={"email": "hashed@example.com", "password": "plaintext-pw", "role": "doctor"},
    )

    stored = repository.get_user_by_email(db_session, "hashed@example.com")
    assert stored.password_hash != "plaintext-pw"
    assert security.verify_password("plaintext-pw", stored.password_hash) is True


def test_duplicate_email_returns_409(client, db_session):
    make_user(db_session, email="admin3@example.com", password="secret123", role="admin")
    client.post("/api/auth/login", json={"email": "admin3@example.com", "password": "secret123"})
    client.post(
        "/api/auth/users",
        json={"email": "dupe@example.com", "password": "password123", "role": "doctor"},
    )
    dupe = client.post(
        "/api/auth/users",
        json={"email": "dupe@example.com", "password": "password123", "role": "doctor"},
    )
    assert dupe.status_code == 409
