from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opdvertex.core.database import get_db
from opdvertex.modules.patients import service
from opdvertex.modules.patients.schemas import BookingCreate, BookingOut, QueueOut

router = APIRouter(prefix="/api", tags=["patients"])


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)) -> BookingOut:
    return service.book_patient(db, payload)


@router.get("/queue", response_model=QueueOut)
def read_queue(db: Session = Depends(get_db)) -> QueueOut:
    return service.get_queue(db)
