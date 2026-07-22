import io
import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_doctor

FAKE_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
    "suggestions": [],
}


def book(client, db_session, name: str = "Jane Doe", reason: str = "checkup"):
    doctor = create_doctor(db_session, email=f"doc-{uuid.uuid4().hex[:8]}@example.com")
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "doctor_id": str(doctor.id),
            "scheduled_at": datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc).isoformat(),
            "reason_for_visit": reason,
        },
    )


def create_booking_with_note(client, db_session, monkeypatch, name: str = "Jane Doe") -> str:
    from opdvertex.modules.transcripts.client import TranscriptionClient
    from opdvertex.modules.notes.client import SummarizationClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)

    login_as_admin(client, db_session)
    booking_id = book(client, db_session, name).json()["booking_id"]
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    client.post(f"/api/consultations/{booking_id}/note")
    return booking_id


def test_empty_prescriptions(client, db_session):
    login_as_doctor(client, db_session)
    response = client.get("/api/consultations/prescriptions")
    assert response.status_code == 200
    assert response.json() == {"count": 0, "entries": []}


def test_bookings_without_a_generated_note_are_excluded(client, db_session):
    login_as_admin(client, db_session)
    book(client, db_session, "No Note Yet")

    login_as_doctor(client, db_session)
    response = client.get("/api/consultations/prescriptions")
    assert response.json() == {"count": 0, "entries": []}


def test_prescriptions_lists_generated_notes(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch, name="Jane Doe")

    response = client.get("/api/consultations/prescriptions")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    entry = body["entries"][0]
    assert entry["booking_id"] == booking_id
    assert entry["full_name"] == "Jane Doe"
    assert entry["prescription_status"] == "draft"
    assert entry["medications"] == FAKE_NOTE["medications"]
    assert entry["sent_at"] is None


def test_prescriptions_reflects_approval_status(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)
    client.post(f"/api/consultations/{booking_id}/note/approve")

    response = client.get("/api/consultations/prescriptions")
    entry = response.json()["entries"][0]
    assert entry["prescription_status"] == "approved"


def test_prescriptions_without_session_returns_401(client):
    response = client.get("/api/consultations/prescriptions")
    assert response.status_code == 401


def test_prescriptions_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/consultations/prescriptions")
    assert response.status_code == 403
