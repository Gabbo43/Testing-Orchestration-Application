import io
import uuid

from tests.conftest import login_as_admin, login_as_doctor

FAKE_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
}


def book(client, name: str = "Jane Doe", reason: str = "checkup"):
    return client.post(
        "/api/bookings",
        json={
            "full_name": name,
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "reason_for_visit": reason,
        },
    )


def create_booking_id(client, db_session) -> str:
    login_as_admin(client, db_session)
    booking_id = book(client).json()["booking_id"]
    client.post("/api/auth/logout")
    return booking_id


def create_booking_with_transcript(client, db_session, monkeypatch) -> str:
    from opdvertex.modules.transcripts.client import TranscriptionClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )

    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    return booking_id


def test_generate_note_without_session_returns_401(client):
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note")
    assert response.status_code == 401


def test_generate_note_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note")
    assert response.status_code == 403


def test_generate_note_persists_and_returns_note(client, db_session, monkeypatch):
    from opdvertex.modules.notes.client import SummarizationClient

    booking_id = create_booking_with_transcript(client, db_session, monkeypatch)
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)

    response = client.post(f"/api/consultations/{booking_id}/note")
    assert response.status_code == 200
    body = response.json()
    assert body["booking_id"] == booking_id
    assert body["history"] == FAKE_NOTE["history"]
    assert body["medications"] == FAKE_NOTE["medications"]

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.status_code == 200
    assert fetched.json()["diagnosis"] == FAKE_NOTE["diagnosis"]


def test_generate_note_overwrites_previous_note(client, db_session, monkeypatch):
    from opdvertex.modules.notes.client import SummarizationClient

    booking_id = create_booking_with_transcript(client, db_session, monkeypatch)

    notes = iter([FAKE_NOTE, {**FAKE_NOTE, "diagnosis": "Updated diagnosis."}])
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: next(notes))

    client.post(f"/api/consultations/{booking_id}/note")
    second = client.post(f"/api/consultations/{booking_id}/note")
    assert second.json()["diagnosis"] == "Updated diagnosis."

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.json()["diagnosis"] == "Updated diagnosis."


def test_generate_note_returns_404_when_no_transcript_exists(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.post(f"/api/consultations/{booking_id}/note")
    assert response.status_code == 404


def test_get_note_returns_404_when_none_exists(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.get(f"/api/consultations/{booking_id}/note")
    assert response.status_code == 404


def test_get_note_requires_doctor_role(client, db_session):
    booking_id = create_booking_id(client, db_session)

    unauth = client.get(f"/api/consultations/{booking_id}/note")
    assert unauth.status_code == 401

    login_as_admin(client, db_session, email="admin2@example.com")
    as_admin = client.get(f"/api/consultations/{booking_id}/note")
    assert as_admin.status_code == 403


def test_summarization_service_error_returns_502(client, db_session, monkeypatch):
    from opdvertex.modules.notes.client import SummarizationClient, SummarizationServiceError

    booking_id = create_booking_with_transcript(client, db_session, monkeypatch)

    def raise_error(self, transcript_text):
        raise SummarizationServiceError("connection refused")

    monkeypatch.setattr(SummarizationClient, "summarize", raise_error)

    response = client.post(f"/api/consultations/{booking_id}/note")
    assert response.status_code == 502
