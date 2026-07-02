from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from opdvertex.core.config import settings
from opdvertex.core.database import get_db
from opdvertex.modules.auth import service
from opdvertex.modules.auth.dependencies import SESSION_COOKIE_NAME, get_current_user, require_role
from opdvertex.modules.auth.models import ADMIN, User
from opdvertex.modules.auth.schemas import (
    LoginOut,
    LoginRequest,
    MeOut,
    PatientRegisterRequest,
    UserCreate,
    UserOut,
)
from opdvertex.modules.auth.service import SESSION_TTL

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.post("/login", response_model=LoginOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> LoginOut:
    try:
        result, token = service.login(db, payload)
    except service.InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    _set_session_cookie(response, token)
    return result


@router.post("/register", response_model=LoginOut, status_code=201)
def register(
    payload: PatientRegisterRequest, response: Response, db: Session = Depends(get_db)
) -> LoginOut:
    try:
        result, token = service.register_patient(db, payload)
    except service.EmailAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    _set_session_cookie(response, token)
    return result


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    service.logout(db, token)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user)) -> MeOut:
    return MeOut(email=user.email, role=user.role)


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(ADMIN)),
) -> UserOut:
    try:
        return service.create_user(db, payload)
    except service.EmailAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
