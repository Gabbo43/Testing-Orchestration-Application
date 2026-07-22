import uuid

from pymongo.database import Database

from opdvertex.modules.transcripts import repository
from opdvertex.modules.transcripts.client import TranscriptionClient
from opdvertex.modules.transcripts.schemas import TranscriptOut


class TranscriptNotFoundError(Exception):
    pass


def _to_out(booking_id: uuid.UUID, doc: dict) -> TranscriptOut:
    return TranscriptOut(
        booking_id=booking_id,
        text=doc["text"],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def create_transcript(
    mongo_db: Database,
    client: TranscriptionClient,
    booking_id: uuid.UUID,
    audio_bytes: bytes,
    filename: str,
    *,
    append: bool = False,
) -> TranscriptOut:
    text = client.transcribe(audio_bytes, filename)
    doc = repository.upsert_transcript(mongo_db, booking_id, text, append=append)
    return _to_out(booking_id, doc)


def get_transcript(mongo_db: Database, booking_id: uuid.UUID) -> TranscriptOut:
    doc = repository.get_transcript(mongo_db, booking_id)
    if doc is None:
        raise TranscriptNotFoundError(f"No transcript for booking {booking_id}.")
    return _to_out(booking_id, doc)
