import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database


def upsert_note(mongo_db: Database, booking_id: uuid.UUID, note: dict) -> dict[str, Any]:
    """One document per booking; regenerating replaces the prior note."""
    now = datetime.now(timezone.utc)
    existing = mongo_db.notes.find_one({"_id": str(booking_id)})
    doc = {
        "_id": str(booking_id),
        "history": note["history"],
        "examination": note["examination"],
        "diagnosis": note["diagnosis"],
        "medications": note["medications"],
        "suggestions": note["suggestions"],
        "created_at": existing["created_at"] if existing else now,
        "updated_at": now,
    }
    mongo_db.notes.replace_one({"_id": str(booking_id)}, doc, upsert=True)
    return doc


def get_note(mongo_db: Database, booking_id: uuid.UUID) -> dict[str, Any] | None:
    return mongo_db.notes.find_one({"_id": str(booking_id)})


def resolve_suggestion(
    mongo_db: Database, booking_id: uuid.UUID, suggestion_id: str, accept: bool
) -> dict[str, Any] | None:
    """Returns the updated note doc, or None if the note or suggestion id doesn't exist.

    Full-document read-mutate-replace rather than a Mongo array-filter $set:
    this app has a single-doctor-at-a-time flow with no concurrent-write
    handling anywhere else (booking/transcript/note all use plain
    replace_one), so there's no realistic race to protect against here.
    """
    doc = mongo_db.notes.find_one({"_id": str(booking_id)})
    if doc is None:
        return None
    match = next((s for s in doc["suggestions"] if s["id"] == suggestion_id), None)
    if match is None:
        return None
    match["status"] = "accepted" if accept else "rejected"
    if accept:
        doc["diagnosis"] = f"{doc['diagnosis']}\n{match['text']}".strip()
    doc["updated_at"] = datetime.now(timezone.utc)
    mongo_db.notes.replace_one({"_id": str(booking_id)}, doc)
    return doc
