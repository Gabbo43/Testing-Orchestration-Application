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
        "prescription_status": "draft",
        "approved_at": None,
        "sent_at": None,
        "sent_to": None,
        "generation_ms": note["generation_ms"],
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


def update_medications(
    mongo_db: Database, booking_id: uuid.UUID, medications: list[str]
) -> dict[str, Any] | None:
    doc = mongo_db.notes.find_one({"_id": str(booking_id)})
    if doc is None:
        return None
    doc["medications"] = medications
    doc["updated_at"] = datetime.now(timezone.utc)
    mongo_db.notes.replace_one({"_id": str(booking_id)}, doc)
    return mongo_db.notes.find_one({"_id": str(booking_id)})


def approve_prescription(mongo_db: Database, booking_id: uuid.UUID) -> dict[str, Any] | None:
    doc = mongo_db.notes.find_one({"_id": str(booking_id)})
    if doc is None:
        return None
    if doc["prescription_status"] != "approved":
        now = datetime.now(timezone.utc)
        doc["prescription_status"] = "approved"
        doc["approved_at"] = now
        doc["updated_at"] = now
        mongo_db.notes.replace_one({"_id": str(booking_id)}, doc)
        # Re-fetch rather than returning the in-memory `doc`: Mongo truncates
        # datetime precision and drops tzinfo on round-trip, so returning the
        # pre-write value here would make this response's approved_at subtly
        # differ from what a later GET returns for the exact same approval.
        doc = mongo_db.notes.find_one({"_id": str(booking_id)})
    return doc


def mark_sent(mongo_db: Database, booking_id: uuid.UUID, sent_to: str) -> dict[str, Any] | None:
    doc = mongo_db.notes.find_one({"_id": str(booking_id)})
    if doc is None:
        return None
    doc["sent_at"] = datetime.now(timezone.utc)
    doc["sent_to"] = sent_to
    doc["updated_at"] = datetime.now(timezone.utc)
    mongo_db.notes.replace_one({"_id": str(booking_id)}, doc)
    return mongo_db.notes.find_one({"_id": str(booking_id)})


def list_all_notes(mongo_db: Database) -> list[dict[str, Any]]:
    """Every note document - each one already represents a generated prescription,
    most recently updated first."""
    return list(mongo_db.notes.find({}).sort("updated_at", -1))
