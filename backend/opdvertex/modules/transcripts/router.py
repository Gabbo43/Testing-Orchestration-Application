import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pymongo.database import Database

from opdvertex.core.mongo import get_mongo_db
from opdvertex.modules.auth.dependencies import require_role
from opdvertex.modules.auth.models import DOCTOR, User
from opdvertex.modules.transcripts import service
from opdvertex.modules.transcripts.client import TranscriptionClient, TranscriptionServiceError
from opdvertex.modules.transcripts.schemas import TranscriptOut

router = APIRouter(prefix="/api/consultations", tags=["transcripts"])


def get_transcription_client() -> TranscriptionClient:
    return TranscriptionClient()


@router.post("/{booking_id}/transcript", response_model=TranscriptOut)
def record_transcript(
    booking_id: uuid.UUID,
    file: UploadFile = File(...),
    append: bool = Query(False),
    mongo_db: Database = Depends(get_mongo_db),
    client: TranscriptionClient = Depends(get_transcription_client),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> TranscriptOut:
    audio_bytes = file.file.read()
    try:
        return service.create_transcript(
            mongo_db,
            client,
            booking_id,
            audio_bytes,
            file.filename or "recording",
            append=append,
        )
    except TranscriptionServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{booking_id}/transcript", response_model=TranscriptOut)
def read_transcript(
    booking_id: uuid.UUID,
    mongo_db: Database = Depends(get_mongo_db),
    _doctor: User = Depends(require_role(DOCTOR)),
) -> TranscriptOut:
    try:
        return service.get_transcript(mongo_db, booking_id)
    except service.TranscriptNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
