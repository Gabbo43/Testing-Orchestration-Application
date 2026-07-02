import io


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_transcribe_returns_text_from_model(client):
    fake_audio = io.BytesIO(b"not-real-audio-bytes")
    response = client.post(
        "/transcribe",
        files={"file": ("recording.webm", fake_audio, "audio/webm")},
    )
    assert response.status_code == 200
    assert response.json() == {"text": "This is a fake transcript."}


def test_transcribe_requires_a_file(client):
    response = client.post("/transcribe")
    assert response.status_code == 422
