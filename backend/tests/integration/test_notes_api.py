import io
import uuid
from datetime import datetime, timezone

import httpx

from tests.conftest import create_doctor, login_as_admin, login_as_doctor

MAILPIT_API_URL = "http://mailpit:8025"

FAKE_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
    "suggestions": [],
}

FAKE_NOTE_WITH_SUGGESTION = {
    **FAKE_NOTE,
    "suggestions": ["Consider ordering a Chest X-Ray given the chronic cough discussed."],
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


def book_with_email(
    client, db_session, name: str = "Jane Doe", reason: str = "checkup", email: str = "jane@example.com"
):
    doctor = create_doctor(db_session, email=f"doc-{uuid.uuid4().hex[:8]}@example.com")
    return client.post(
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


def create_booking_id(client, db_session) -> str:
    login_as_admin(client, db_session)
    booking_id = book(client, db_session).json()["booking_id"]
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


def create_booking_with_suggestion(client, db_session, monkeypatch) -> tuple[str, str]:
    from opdvertex.modules.notes.client import SummarizationClient

    booking_id = create_booking_with_transcript(client, db_session, monkeypatch)
    monkeypatch.setattr(
        SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE_WITH_SUGGESTION
    )
    note = client.post(f"/api/consultations/{booking_id}/note").json()
    return booking_id, note["suggestions"][0]["id"]


def test_resolve_suggestion_without_session_returns_401(client):
    response = client.patch(
        f"/api/consultations/{uuid.uuid4()}/note/suggestions/{uuid.uuid4()}", json={"accept": True}
    )
    assert response.status_code == 401


def test_resolve_suggestion_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.patch(
        f"/api/consultations/{uuid.uuid4()}/note/suggestions/{uuid.uuid4()}", json={"accept": True}
    )
    assert response.status_code == 403


def test_accepting_a_suggestion_merges_it_into_diagnosis(client, db_session, monkeypatch):
    booking_id, suggestion_id = create_booking_with_suggestion(client, db_session, monkeypatch)

    response = client.patch(
        f"/api/consultations/{booking_id}/note/suggestions/{suggestion_id}", json={"accept": True}
    )
    assert response.status_code == 200
    body = response.json()
    assert FAKE_NOTE_WITH_SUGGESTION["suggestions"][0] in body["diagnosis"]
    resolved = next(s for s in body["suggestions"] if s["id"] == suggestion_id)
    assert resolved["status"] == "accepted"

    fetched = client.get(f"/api/consultations/{booking_id}/note").json()
    assert FAKE_NOTE_WITH_SUGGESTION["suggestions"][0] in fetched["diagnosis"]


def test_rejecting_a_suggestion_leaves_diagnosis_unchanged(client, db_session, monkeypatch):
    booking_id, suggestion_id = create_booking_with_suggestion(client, db_session, monkeypatch)

    response = client.patch(
        f"/api/consultations/{booking_id}/note/suggestions/{suggestion_id}", json={"accept": False}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["diagnosis"] == FAKE_NOTE_WITH_SUGGESTION["diagnosis"]
    resolved = next(s for s in body["suggestions"] if s["id"] == suggestion_id)
    assert resolved["status"] == "rejected"


def test_resolve_suggestion_returns_404_for_unknown_booking(client, db_session):
    login_as_doctor(client, db_session)
    response = client.patch(
        f"/api/consultations/{uuid.uuid4()}/note/suggestions/{uuid.uuid4()}", json={"accept": True}
    )
    assert response.status_code == 404


def test_resolve_suggestion_returns_404_for_unknown_suggestion_id(client, db_session, monkeypatch):
    booking_id, _ = create_booking_with_suggestion(client, db_session, monkeypatch)

    response = client.patch(
        f"/api/consultations/{booking_id}/note/suggestions/{uuid.uuid4()}", json={"accept": True}
    )
    assert response.status_code == 404


def create_booking_with_note(client, db_session, monkeypatch) -> str:
    from opdvertex.modules.notes.client import SummarizationClient

    booking_id = create_booking_with_transcript(client, db_session, monkeypatch)
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)
    client.post(f"/api/consultations/{booking_id}/note")
    return booking_id


def test_update_medications_persists_and_returns_updated_list(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)

    response = client.patch(
        f"/api/consultations/{booking_id}/note/medications",
        json={"medications": ["Ibuprofen 400mg TID"]},
    )
    assert response.status_code == 200
    assert response.json()["medications"] == ["Ibuprofen 400mg TID"]

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.json()["medications"] == ["Ibuprofen 400mg TID"]


def test_update_medications_without_session_returns_401(client):
    response = client.patch(
        f"/api/consultations/{uuid.uuid4()}/note/medications", json={"medications": []}
    )
    assert response.status_code == 401


def test_update_medications_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.patch(
        f"/api/consultations/{uuid.uuid4()}/note/medications", json={"medications": []}
    )
    assert response.status_code == 403


def test_update_medications_returns_404_when_no_note(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.patch(
        f"/api/consultations/{booking_id}/note/medications", json={"medications": []}
    )
    assert response.status_code == 404


def test_update_medications_returns_409_when_already_approved(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)
    client.post(f"/api/consultations/{booking_id}/note/approve")

    response = client.patch(
        f"/api/consultations/{booking_id}/note/medications",
        json={"medications": ["Ibuprofen 400mg TID"]},
    )
    assert response.status_code == 409

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.json()["medications"] == FAKE_NOTE["medications"]


def test_approve_prescription_locks_it(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)

    response = client.post(f"/api/consultations/{booking_id}/note/approve")
    assert response.status_code == 200
    body = response.json()
    assert body["prescription_status"] == "approved"
    assert body["approved_at"] is not None


def test_approve_prescription_is_idempotent(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)

    first = client.post(f"/api/consultations/{booking_id}/note/approve").json()
    second = client.post(f"/api/consultations/{booking_id}/note/approve").json()

    assert second["prescription_status"] == "approved"
    assert second["approved_at"] == first["approved_at"]


def test_approve_prescription_without_session_returns_401(client):
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note/approve")
    assert response.status_code == 401


def test_approve_prescription_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note/approve")
    assert response.status_code == 403


def test_approve_prescription_returns_404_when_no_note(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.post(f"/api/consultations/{booking_id}/note/approve")
    assert response.status_code == 404


def create_booking_with_approved_note_and_email(client, db_session, monkeypatch) -> str:
    from opdvertex.modules.notes.client import SummarizationClient
    from opdvertex.modules.transcripts.client import TranscriptionClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )

    login_as_admin(client, db_session)
    booking_id = book_with_email(client, db_session).json()["booking_id"]
    client.post("/api/auth/logout")

    login_as_doctor(client, db_session)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    monkeypatch.setattr(SummarizationClient, "summarize", lambda self, transcript_text: FAKE_NOTE)
    client.post(f"/api/consultations/{booking_id}/note")
    client.post(f"/api/consultations/{booking_id}/note/approve")
    return booking_id


def test_send_prescription_without_session_returns_401(client):
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note/send-prescription")
    assert response.status_code == 401


def test_send_prescription_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(f"/api/consultations/{uuid.uuid4()}/note/send-prescription")
    assert response.status_code == 403


def test_send_prescription_returns_404_when_no_note(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.post(f"/api/consultations/{booking_id}/note/send-prescription")
    assert response.status_code == 404


def test_send_prescription_returns_409_when_not_approved(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)

    response = client.post(f"/api/consultations/{booking_id}/note/send-prescription")
    assert response.status_code == 409


def test_send_prescription_returns_422_when_no_email_on_file(client, db_session, monkeypatch):
    booking_id = create_booking_with_note(client, db_session, monkeypatch)
    client.post(f"/api/consultations/{booking_id}/note/approve")

    response = client.post(f"/api/consultations/{booking_id}/note/send-prescription")
    assert response.status_code == 422


def test_send_prescription_delivers_email_and_marks_sent(client, db_session, monkeypatch):
    httpx.delete(f"{MAILPIT_API_URL}/api/v1/messages")

    booking_id = create_booking_with_approved_note_and_email(client, db_session, monkeypatch)

    response = client.post(f"/api/consultations/{booking_id}/note/send-prescription")
    assert response.status_code == 200
    body = response.json()
    assert body["sent_at"] is not None
    assert body["sent_to"] == "jane@example.com"

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.json()["sent_to"] == "jane@example.com"

    mailpit_response = httpx.get(f"{MAILPIT_API_URL}/api/v1/messages")
    messages = mailpit_response.json()["messages"]
    assert len(messages) == 1
    assert messages[0]["To"][0]["Address"] == "jane@example.com"
    assert messages[0]["Attachments"] == 1
