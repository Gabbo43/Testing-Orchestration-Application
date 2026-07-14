import uuid

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database
from sqlalchemy.orm import Session

from opdvertex.core.database import get_db
from opdvertex.core.mongo import get_mongo_db
from opdvertex.modules.auth.dependencies import require_role
from opdvertex.modules.auth.models import DOCTOR, User
from opdvertex.modules.notes import service
from opdvertex.modules.notes.client import SummarizationClient, SummarizationServiceError
from opdvertex.modules.notes.mailer import EmailDeliveryError, EmailSender
from opdvertex.modules.notes.schemas import (
    NoteOut,
    PrescriptionsOut,
    ResolveSuggestionRequest,
    UpdateMedicationsRequest,
)
from opdvertex.modules.transcripts.service import TranscriptNotFoundError

router = APIRouter(prefix="/api/consultations", tags=["notes"])


def get_summarization_client() -> SummarizationClient:
    return SummarizationClient()


def get_email_sender() -> EmailSender:
    return EmailSender()


@router.post("/{booking_id}/note", response_model=NoteOut)
def generate_note(
    booking_id: uuid.UUID,
    mongo_db: Database = Depends(get_mongo_db),
    client: SummarizationClient = Depends(get_summarization_client),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.create_note(mongo_db, client, booking_id)
    except TranscriptNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SummarizationServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{booking_id}/note", response_model=NoteOut)
def read_note(
    booking_id: uuid.UUID,
    mongo_db: Database = Depends(get_mongo_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.get_note(mongo_db, booking_id)
    except service.NoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{booking_id}/note/suggestions/{suggestion_id}", response_model=NoteOut)
def resolve_suggestion(
    booking_id: uuid.UUID,
    suggestion_id: str,
    payload: ResolveSuggestionRequest,
    mongo_db: Database = Depends(get_mongo_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.resolve_suggestion(mongo_db, booking_id, suggestion_id, payload.accept)
    except service.SuggestionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{booking_id}/note/medications", response_model=NoteOut)
def update_medications(
    booking_id: uuid.UUID,
    payload: UpdateMedicationsRequest,
    mongo_db: Database = Depends(get_mongo_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.update_medications(mongo_db, booking_id, payload.medications)
    except service.NoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except service.PrescriptionLockedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{booking_id}/note/approve", response_model=NoteOut)
def approve_prescription(
    booking_id: uuid.UUID,
    mongo_db: Database = Depends(get_mongo_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.approve_prescription(mongo_db, booking_id)
    except service.NoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{booking_id}/note/send-prescription", response_model=NoteOut)
def send_prescription(
    booking_id: uuid.UUID,
    mongo_db: Database = Depends(get_mongo_db),
    db_session: Session = Depends(get_db),
    mailer: EmailSender = Depends(get_email_sender),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> NoteOut:
    try:
        return service.send_prescription(mongo_db, db_session, mailer, booking_id)
    except service.NoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except service.PrescriptionNotApprovedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except service.NoContactEmailError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/prescriptions", response_model=PrescriptionsOut)
def read_prescriptions(
    mongo_db: Database = Depends(get_mongo_db),
    db_session: Session = Depends(get_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> PrescriptionsOut:
    return service.list_prescriptions(mongo_db, db_session)
