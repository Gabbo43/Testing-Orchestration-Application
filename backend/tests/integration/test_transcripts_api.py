import io
import uuid
from datetime import datetime, timezone

from tests.conftest import create_doctor, login_as_admin, login_as_doctor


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


def create_booking_id(client, db_session) -> str:
    login_as_admin(client, db_session)
    booking_id = book(client, db_session).json()["booking_id"]
    client.post("/api/auth/logout")
    return booking_id


def fake_audio_upload():
    return {"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")}


def test_record_transcript_without_session_returns_401(client):
    response = client.post(
        f"/api/consultations/{uuid.uuid4()}/transcript", files=fake_audio_upload()
    )
    assert response.status_code == 401


def test_record_transcript_as_admin_returns_403(client, db_session):
    login_as_admin(client, db_session)
    response = client.post(
        f"/api/consultations/{uuid.uuid4()}/transcript", files=fake_audio_upload()
    )
    assert response.status_code == 403


def test_record_transcript_persists_and_returns_text(client, db_session, monkeypatch):
    from opdvertex.modules.transcripts.client import TranscriptionClient

    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: "Fake transcript text."
    )

    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.post(f"/api/consultations/{booking_id}/transcript", files=fake_audio_upload())
    assert response.status_code == 200
    body = response.json()
    assert body["booking_id"] == booking_id
    assert body["text"] == "Fake transcript text."

    fetched = client.get(f"/api/consultations/{booking_id}/transcript")
    assert fetched.status_code == 200
    assert fetched.json()["text"] == "Fake transcript text."


def test_record_transcript_overwrites_previous_recording(client, db_session, monkeypatch):
    from opdvertex.modules.transcripts.client import TranscriptionClient

    texts = iter(["First recording.", "Second recording."])
    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: next(texts)
    )

    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    client.post(f"/api/consultations/{booking_id}/transcript", files=fake_audio_upload())
    second = client.post(f"/api/consultations/{booking_id}/transcript", files=fake_audio_upload())
    assert second.json()["text"] == "Second recording."


def test_record_transcript_appends_when_requested(client, db_session, monkeypatch):
    from opdvertex.modules.transcripts.client import TranscriptionClient

    texts = iter(["First segment.", "Second segment."])
    monkeypatch.setattr(
        TranscriptionClient, "transcribe", lambda self, audio_bytes, filename: next(texts)
    )

    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    client.post(f"/api/consultations/{booking_id}/transcript", files=fake_audio_upload())
    second = client.post(
        f"/api/consultations/{booking_id}/transcript?append=true", files=fake_audio_upload()
    )
    assert second.json()["text"] == "First segment. Second segment."

    fetched = client.get(f"/api/consultations/{booking_id}/transcript")
    assert fetched.json()["text"] == "First segment. Second segment."


def test_get_transcript_returns_404_when_none_exists(client, db_session):
    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.get(f"/api/consultations/{booking_id}/transcript")
    assert response.status_code == 404


def test_get_transcript_requires_doctor_role(client, db_session):
    booking_id = create_booking_id(client, db_session)

    unauth = client.get(f"/api/consultations/{booking_id}/transcript")
    assert unauth.status_code == 401

    login_as_admin(client, db_session, email="admin2@example.com")
    as_admin = client.get(f"/api/consultations/{booking_id}/transcript")
    assert as_admin.status_code == 403


def test_transcription_service_error_returns_502(client, db_session, monkeypatch):
    from opdvertex.modules.transcripts.client import TranscriptionClient, TranscriptionServiceError

    def raise_error(self, audio_bytes, filename):
        raise TranscriptionServiceError("connection refused")

    monkeypatch.setattr(TranscriptionClient, "transcribe", raise_error)

    booking_id = create_booking_id(client, db_session)
    login_as_doctor(client, db_session)

    response = client.post(f"/api/consultations/{booking_id}/transcript", files=fake_audio_upload())
    assert response.status_code == 502
