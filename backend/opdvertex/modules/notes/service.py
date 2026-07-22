import logging
import time
import uuid

from pymongo.database import Database
from sqlalchemy.orm import Session

from opdvertex.modules.auth.models import User
from opdvertex.modules.notes import repository
from opdvertex.modules.notes.client import SummarizationClient
from opdvertex.modules.notes.mailer import EmailSender
from opdvertex.modules.notes.pdf import generate_prescription_pdf
from opdvertex.modules.notes.schemas import (
    MyPrescriptionOut,
    MyPrescriptionsOut,
    NoteOut,
    PrescriptionSummaryOut,
    PrescriptionsOut,
)
from opdvertex.modules.patients import repository as patients_repository
from opdvertex.modules.transcripts import repository as transcripts_repository
from opdvertex.modules.transcripts.service import TranscriptNotFoundError


class NoteNotFoundError(Exception):
    pass


class SuggestionNotFoundError(Exception):
    pass


class PrescriptionLockedError(Exception):
    pass


class PrescriptionNotApprovedError(Exception):
    pass


class NoContactEmailError(Exception):
    pass


logger = logging.getLogger(__name__)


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
        sent_at=doc["sent_at"],
        sent_to=doc["sent_to"],
        generation_ms=doc["generation_ms"],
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

    # Measures exactly the AC's window (KAN-14): from a transcript already
    # in hand, through the LLM call - transcription itself is excluded by
    # the AC's own "from finishing transcription" wording.
    start = time.perf_counter()
    note = _attach_suggestion_ids(client.summarize(transcript["text"]))
    generation_ms = round((time.perf_counter() - start) * 1000)
    note["generation_ms"] = generation_ms
    logger.info(
        "Note generation for booking %s took %dms (KAN-14 target: <5000ms on GPU hardware)",
        booking_id,
        generation_ms,
    )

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


def send_prescription(
    mongo_db: Database, db_session: Session, mailer: EmailSender, booking_id: uuid.UUID
) -> NoteOut:
    doc = repository.get_note(mongo_db, booking_id)
    if doc is None:
        raise NoteNotFoundError(f"No note for booking {booking_id}.")
    if doc["prescription_status"] != "approved":
        raise PrescriptionNotApprovedError(
            f"Prescription for booking {booking_id} is not approved yet."
        )

    _booking, patient = patients_repository.get_booking_by_id(db_session, booking_id)
    if not patient.contact_email:
        raise NoContactEmailError(f"No email on file for booking {booking_id}.")

    pdf_bytes = generate_prescription_pdf(patient.full_name, doc["medications"], doc["approved_at"])
    mailer.send_prescription(patient.contact_email, patient.full_name, pdf_bytes)

    updated = repository.mark_sent(mongo_db, booking_id, patient.contact_email)
    return _to_out(booking_id, updated)


def get_my_prescriptions(mongo_db: Database, db_session: Session, email: str) -> MyPrescriptionsOut:
    """Only approved prescriptions - a draft is unreviewed AI output the
    doctor hasn't signed off on yet, not something a patient should see as
    their actual prescription."""
    rows = patients_repository.get_bookings_for_email(db_session, email)
    entries = []
    for booking, _patient in rows:
        doc = repository.get_note(mongo_db, booking.id)
        if doc is None or doc["prescription_status"] != "approved":
            continue
        doctor = db_session.get(User, booking.doctor_id) if booking.doctor_id else None
        doctor_full_name = (doctor.full_name or doctor.email) if doctor else "Unknown"
        entries.append(
            MyPrescriptionOut(
                booking_id=booking.id,
                doctor_full_name=doctor_full_name,
                scheduled_at=booking.scheduled_at,
                diagnosis=doc["diagnosis"],
                medications=doc["medications"],
                approved_at=doc["approved_at"],
                sent_at=doc["sent_at"],
            )
        )
    entries.sort(key=lambda entry: entry.scheduled_at, reverse=True)
    return MyPrescriptionsOut(count=len(entries), entries=entries)


def list_prescriptions(mongo_db: Database, db_session: Session) -> PrescriptionsOut:
    docs = repository.list_all_notes(mongo_db)
    entries = []
    for doc in docs:
        booking_id = uuid.UUID(doc["_id"])
        row = patients_repository.get_booking_by_id(db_session, booking_id)
        if row is None:
            continue
        _booking, patient = row
        entries.append(
            PrescriptionSummaryOut(
                booking_id=booking_id,
                full_name=patient.full_name,
                prescription_status=doc["prescription_status"],
                medications=doc["medications"],
                sent_at=doc["sent_at"],
            )
        )
    return PrescriptionsOut(count=len(entries), entries=entries)
