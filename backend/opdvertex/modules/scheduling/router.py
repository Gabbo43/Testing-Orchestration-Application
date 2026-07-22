import uuid
from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from opdvertex.core.database import get_db
from opdvertex.modules.auth.dependencies import get_current_user
from opdvertex.modules.auth.models import User
from opdvertex.modules.scheduling import service
from opdvertex.modules.scheduling.schemas import AvailableSlotsOut, DoctorsOut

router = APIRouter(prefix="/api", tags=["scheduling"])


@router.get("/doctors", response_model=DoctorsOut)
def read_doctors(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> DoctorsOut:
    return service.list_doctors(db)


@router.get("/doctors/{doctor_id}/availability", response_model=AvailableSlotsOut)
def read_availability(
    doctor_id: uuid.UUID,
    date: date_type = Query(...),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> AvailableSlotsOut:
    try:
        service.get_doctor(db, doctor_id)
    except service.DoctorNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return service.list_open_slots(db, doctor_id, date)
