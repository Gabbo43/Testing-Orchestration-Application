import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database


def upsert_transcript(
    mongo_db: Database, booking_id: uuid.UUID, text: str, *, append: bool = False
) -> dict[str, Any]:
    """One document per booking. By default a new recording replaces the prior
    transcript. With append=True (rolling live-transcription segments), the
    new text is joined onto the existing transcript instead."""
    now = datetime.now(timezone.utc)
    existing = mongo_db.transcripts.find_one({"_id": str(booking_id)})
    if append and existing:
        text = f"{existing['text']} {text}".strip()
    doc = {
        "_id": str(booking_id),
        "text": text,
        "created_at": existing["created_at"] if existing else now,
        "updated_at": now,
    }
    mongo_db.transcripts.replace_one({"_id": str(booking_id)}, doc, upsert=True)
    return doc


def get_transcript(mongo_db: Database, booking_id: uuid.UUID) -> dict[str, Any] | None:
    return mongo_db.transcripts.find_one({"_id": str(booking_id)})
