import io
import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login, login_as_admin, login_as_patient

FAKE_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
    "suggestions": [],
}


def book_with_email(client, db_session, email, name="Jane Doe", reason="checkup"):
    doctor = create_doctor(db_session, email=f"doc-{uuid.uuid4().hex[:8]}@example.com")
    response = client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_email": email,
            "doctor_id": str(doctor.id),
            "scheduled_at": datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc).isoformat(),
            "reason_for_visit": reason,
        },
    )
    return response, doctor


def create_approved_prescription(client, db_session, monkeypatch, patient_email, name="Jane Doe"):
    from opdvertex.modules.transcripts.client import TranscriptionClient
    from opdvertex.modules.notes.client import SummarizationClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)

    login_as_admin(client, db_session)
    response, doctor = book_with_email(client, db_session, patient_email, name)
    booking_id = response.json()["booking_id"]
    client.post("/api/auth/logout")

    login(client, doctor.email)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    client.post(f"/api/consultations/{booking_id}/note")
    client.post(f"/api/consultations/{booking_id}/note/approve")
    client.post("/api/auth/logout")
    return booking_id, doctor


def test_my_prescriptions_without_session_returns_401(client):
    response = client.get("/api/patients/me/prescriptions")
    assert response.status_code == 401


def test_my_prescriptions_requires_patient_role(client, db_session):
    login_as_admin(client, db_session)
    response = client.get("/api/patients/me/prescriptions")
    assert response.status_code == 403


def test_my_prescriptions_empty_when_none_approved(client, db_session):
    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/prescriptions")
    assert response.status_code == 200
    assert response.json() == {"count": 0, "entries": []}


def test_my_prescriptions_excludes_draft_prescriptions(client, db_session, monkeypatch):
    from opdvertex.modules.transcripts.client import TranscriptionClient
    from opdvertex.modules.notes.client import SummarizationClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)

    login_as_admin(client, db_session)
    response, doctor = book_with_email(client, db_session, "jane@example.com")
    booking_id = response.json()["booking_id"]
    client.post("/api/auth/logout")

    login(client, doctor.email)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    client.post(f"/api/consultations/{booking_id}/note")
    # Deliberately not approved.
    client.post("/api/auth/logout")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/prescriptions")
    assert response.json() == {"count": 0, "entries": []}


def test_my_prescriptions_shows_approved_prescription(client, db_session, monkeypatch):
    booking_id, doctor = create_approved_prescription(client, db_session, monkeypatch, "jane@example.com")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/prescriptions")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    entry = body["entries"][0]
    assert entry["booking_id"] == booking_id
    assert entry["doctor_full_name"] == doctor.full_name
    assert entry["medications"] == FAKE_NOTE["medications"]
    assert entry["diagnosis"] == FAKE_NOTE["diagnosis"]
    assert entry["approved_at"] is not None
    assert entry["sent_at"] is None


def test_my_prescriptions_excludes_other_patients_prescriptions(client, db_session, monkeypatch):
    create_approved_prescription(client, db_session, monkeypatch, "other@example.com")

    login_as_patient(client, db_session, email="jane@example.com")
    response = client.get("/api/patients/me/prescriptions")
    assert response.json() == {"count": 0, "entries": []}
