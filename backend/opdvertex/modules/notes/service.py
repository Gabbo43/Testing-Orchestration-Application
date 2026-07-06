import uuid

from pymongo.database import Database

from opdvertex.modules.notes import repository
from opdvertex.modules.notes.client import SummarizationClient
from opdvertex.modules.notes.schemas import NoteOut
from opdvertex.modules.transcripts import repository as transcripts_repository
from opdvertex.modules.transcripts.service import TranscriptNotFoundError


class NoteNotFoundError(Exception):
    pass


class SuggestionNotFoundError(Exception):
    pass


class PrescriptionLockedError(Exception):
    pass


def _to_out(booking_id: uuid.UUID, doc: dict) -> NoteOut:
    return NoteOut(
        booking_id=booking_id,
        history=doc["history"],
        examination=doc["examination"],
        diagnosis=doc["diagnosis"],
        medications=doc["medications"],
        suggestions=doc["suggestions"],
        prescription_status=doc["prescription_status"],
        approved_at=doc["approved_at"],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def _attach_suggestion_ids(note: dict) -> dict:
    return {
        **note,
        "suggestions": [
            {"id": str(uuid.uuid4()), "text": text, "status": "pending"}
            for text in note.get("suggestions", [])
        ],
    }


def create_note(mongo_db: Database, client: SummarizationClient, booking_id: uuid.UUID) -> NoteOut:
    transcript = transcripts_repository.get_transcript(mongo_db, booking_id)
    if transcript is None:
        raise TranscriptNotFoundError(f"No transcript for booking {booking_id}.")

    note = _attach_suggestion_ids(client.summarize(transcript["text"]))
    doc = repository.upsert_note(mongo_db, booking_id, note)
    return _to_out(booking_id, doc)


def get_note(mongo_db: Database, booking_id: uuid.UUID) -> NoteOut:
    doc = repository.get_note(mongo_db, booking_id)
    if doc is None:
        raise NoteNotFoundError(f"No note for booking {booking_id}.")
    return _to_out(booking_id, doc)


def resolve_suggestion(
    mongo_db: Database, booking_id: uuid.UUID, suggestion_id: str, accept: bool
) -> NoteOut:
    doc = repository.resolve_suggestion(mongo_db, booking_id, suggestion_id, accept)
    if doc is None:
        raise SuggestionNotFoundError(f"No suggestion {suggestion_id} for booking {booking_id}.")
    return _to_out(booking_id, doc)


def update_medications(mongo_db: Database, booking_id: uuid.UUID, medications: list[str]) -> NoteOut:
    doc = repository.get_note(mongo_db, booking_id)
    if doc is None:
        raise NoteNotFoundError(f"No note for booking {booking_id}.")
    if doc["prescription_status"] == "approved":
        raise PrescriptionLockedError(
            f"Prescription for booking {booking_id} is approved and locked."
        )
    updated = repository.update_medications(mongo_db, booking_id, medications)
    return _to_out(booking_id, updated)


def approve_prescription(mongo_db: Database, booking_id: uuid.UUID) -> NoteOut:
    doc = repository.approve_prescription(mongo_db, booking_id)
    if doc is None:
        raise NoteNotFoundError(f"No note for booking {booking_id}.")
    return _to_out(booking_id, doc)
