import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from opdvertex.modules.auth.models import User, UserSession


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()


def create_user(
    db: Session, *, email: str, password_hash: str, role: str, full_name: str | None = None
) -> User:
    user = User(email=email, password_hash=password_hash, role=role, full_name=full_name)
    db.add(user)
    db.flush()
    return user


def create_session(
    db: Session, *, user_id: uuid.UUID, token_hash: str, expires_at: datetime
) -> UserSession:
    session = UserSession(token_hash=token_hash, user_id=user_id, expires_at=expires_at)
    db.add(session)
    db.flush()
    return session


def get_user_for_active_session(db: Session, token_hash: str) -> User | None:
    stmt = (
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(UserSession.token_hash == token_hash, UserSession.expires_at > func.now())
    )
    return db.execute(stmt).scalar_one_or_none()


def delete_session(db: Session, token_hash: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == token_hash))
    db.flush()
