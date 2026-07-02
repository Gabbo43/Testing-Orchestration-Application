import uuid

from pymongo.database import Database

from opdvertex.modules.notes import repository
from opdvertex.modules.notes.client import SummarizationClient
from opdvertex.modules.notes.schemas import NoteOut
from opdvertex.modules.transcripts import repository as transcripts_repository
from opdvertex.modules.transcripts.service import TranscriptNotFoundError


class NoteNotFoundError(Exception):
    pass


def _to_out(booking_id: uuid.UUID, doc: dict) -> NoteOut:
    return NoteOut(
        booking_id=booking_id,
        history=doc["history"],
        examination=doc["examination"],
        diagnosis=doc["diagnosis"],
        medications=doc["medications"],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def create_note(mongo_db: Database, client: SummarizationClient, booking_id: uuid.UUID) -> NoteOut:
    transcript = transcripts_repository.get_transcript(mongo_db, booking_id)
    if transcript is None:
        raise TranscriptNotFoundError(f"No transcript for booking {booking_id}.")

    note = client.summarize(transcript["text"])
    doc = repository.upsert_note(mongo_db, booking_id, note)
    return _to_out(booking_id, doc)


def get_note(mongo_db: Database, booking_id: uuid.UUID) -> NoteOut:
    doc = repository.get_note(mongo_db, booking_id)
    if doc is None:
        raise NoteNotFoundError(f"No note for booking {booking_id}.")
    return _to_out(booking_id, doc)
