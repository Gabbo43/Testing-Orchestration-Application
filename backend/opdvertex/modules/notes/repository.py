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
        "created_at": existing["created_at"] if existing else now,
        "updated_at": now,
    }
    mongo_db.notes.replace_one({"_id": str(booking_id)}, doc, upsert=True)
    return doc


def get_note(mongo_db: Database, booking_id: uuid.UUID) -> dict[str, Any] | None:
    return mongo_db.notes.find_one({"_id": str(booking_id)})
