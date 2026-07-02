from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from opdvertex.modules.auth import repository, security
from opdvertex.modules.auth.schemas import LoginOut, LoginRequest, UserCreate, UserOut

SESSION_TTL = timedelta(hours=12)


class InvalidCredentialsError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass


def login(db: Session, data: LoginRequest) -> tuple[LoginOut, str]:
    """Returns (LoginOut, raw session token). The raw token exists only here
    and in the caller's Set-Cookie response — never persisted or logged."""
    user = repository.get_user_by_email(db, data.email)
    if user is None or not security.verify_password(data.password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password.")

    token = security.generate_session_token()
    expires_at = datetime.now(timezone.utc) + SESSION_TTL
    repository.create_session(
        db, user_id=user.id, token_hash=security.hash_token(token), expires_at=expires_at
    )
    db.commit()
    return LoginOut(email=user.email, role=user.role), token


def logout(db: Session, token: str | None) -> None:
    if token:
        repository.delete_session(db, security.hash_token(token))
        db.commit()


def create_user(db: Session, data: UserCreate) -> UserOut:
    if repository.get_user_by_email(db, data.email) is not None:
        raise EmailAlreadyExistsError(f"An account with email {data.email} already exists.")
    user = repository.create_user(
        db,
        email=data.email,
        password_hash=security.hash_password(data.password),
        role=data.role,
    )
    db.commit()
    return UserOut(id=user.id, email=user.email, role=user.role)
