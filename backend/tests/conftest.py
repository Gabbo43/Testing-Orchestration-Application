import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from opdvertex.core.database import get_db
from opdvertex.main import app

TEST_DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://opdvertex:opdvertex@localhost:5432/opdvertex"
)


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


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
