import os

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from opdvertex.core.database import get_db
from opdvertex.core.mongo import get_mongo_db
from opdvertex.main import app
from opdvertex.modules.auth import repository as auth_repository
from opdvertex.modules.auth import security

TEST_DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://opdvertex:opdvertex@localhost:5432/opdvertex"
)
TEST_MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
TEST_MONGO_DB_NAME = "opdvertex_test"


@pytest.fixture(scope="session")
def engine():
    return create_engine(TEST_DATABASE_URL)


@pytest.fixture
def db_session(engine):
    """Each test runs inside an outer transaction that is rolled back afterward,
    even though the code under test calls session.commit(). This uses the
    SQLAlchemy "join a session into an external transaction" pattern: commits
    only close a nested SAVEPOINT, which we immediately restart, while the
    outer transaction is only ever rolled back."""
    connection = engine.connect()
    outer_transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, autoflush=False, autocommit=False)
    session = session_factory()

    session.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(sess, transaction):
        if transaction.nested and not transaction._parent.nested:
            sess.begin_nested()

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture(scope="session")
def mongo_client():
    client = MongoClient(TEST_MONGO_URL)
    yield client
    client.close()


@pytest.fixture
def mongo_db(mongo_client):
    """No SAVEPOINT-equivalent exists for Mongo transactions here, so tests
    get a dedicated test database name plus explicit cleanup after each test."""
    db = mongo_client[TEST_MONGO_DB_NAME]
    try:
        yield db
    finally:
        db.transcripts.delete_many({})
        db.notes.delete_many({})


@pytest.fixture
def client(db_session, mongo_db):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_mongo_db] = lambda: mongo_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_mongo_db, None)


def login_as_admin(client, db_session, email="admin@example.com", password="secret123"):
    """Creates an admin user and logs the given client into it, so subsequent
    requests carry an authenticated session cookie."""
    auth_repository.create_user(
        db_session, email=email, password_hash=security.hash_password(password), role="admin"
    )
    db_session.commit()
    client.post("/api/auth/login", json={"email": email, "password": password})


def login_as_doctor(client, db_session, email="doc@example.com", password="secret123"):
    auth_repository.create_user(
        db_session, email=email, password_hash=security.hash_password(password), role="doctor"
    )
    db_session.commit()
    client.post("/api/auth/login", json={"email": email, "password": password})


def login_as_patient(client, db_session, email="patient@example.com", password="secret123"):
    auth_repository.create_user(
        db_session, email=email, password_hash=security.hash_password(password), role="patient"
    )
    db_session.commit()
    client.post("/api/auth/login", json={"email": email, "password": password})
