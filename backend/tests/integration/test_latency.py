import io
from datetime import datetime, timezone

import pytest

from tests.conftest import create_doctor, login, login_as_admin

pytestmark = pytest.mark.slow


def _create_booking_with_transcript(client, db_session, monkeypatch) -> str:
    from opdvertex.modules.transcripts.client import TranscriptionClient

    monkeypatch.setattr(
        TranscriptionClient,
        "transcribe",
        lambda self, audio_bytes, filename: (
            "Doctor: What brings you in today? "
            "Patient: I've had a chronic cough for two months, no imaging done yet."
        ),
    )

    doctor = create_doctor(db_session)
    login_as_admin(client, db_session)
    booking_id = client.post(
        "/api/bookings",
        json={
            "full_name": "Latency Test",
            "date_of_birth": "1990-01-01",
            "contact_phone": "+1-555-0100",
            "doctor_id": str(doctor.id),
            "scheduled_at": datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc).isoformat(),
            "reason_for_visit": "Chronic cough",
        },
    ).json()["booking_id"]
    client.post("/api/auth/logout")

    login(client, doctor.email)
    client.post(
        f"/api/consultations/{booking_id}/transcript",
        files={"file": ("recording.webm", io.BytesIO(b"not-real-audio"), "audio/webm")},
    )
    return booking_id


def test_note_generation_reports_latency_against_the_real_pipeline(client, db_session, monkeypatch):
    """KAN-14: measures real end-to-end note-generation latency against the
    actual configured summarization/Ollama pipeline (not mocked). Reports
    the measurement rather than hard-asserting <5000ms - that target is
    explicitly scoped to a GPU workstation (per the AC), and this dev
    machine is CPU-only. See app/LATENCY.md for the measured reality.

    Only TranscriptionClient is monkeypatched above - the AC's window
    starts *after* transcription finishes, so the real transcription step
    isn't part of what this test needs to exercise. SummarizationClient is
    left untouched so the request genuinely reaches the configured
    summarization service and Ollama - the actual latency being measured.
    """
    booking_id = _create_booking_with_transcript(client, db_session, monkeypatch)

    response = client.post(f"/api/consultations/{booking_id}/note")

    assert response.status_code == 200
    body = response.json()
    print(f"\nKAN-14: measured note generation latency = {body['generation_ms']}ms")
    assert body["generation_ms"] > 0
    assert body["generation_ms"] < 120_000  # sane upper bound - didn't hang, not a 5s assertion

    fetched = client.get(f"/api/consultations/{booking_id}/note")
    assert fetched.json()["generation_ms"] == body["generation_ms"]
