import json

from summarization.client import LLMClient

VALID_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
}


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_summarize_returns_structured_note(client, monkeypatch):
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: json.dumps(VALID_NOTE))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 200
    assert response.json() == VALID_NOTE


def test_summarize_retries_once_on_malformed_json_then_succeeds(client, monkeypatch):
    replies = iter(["not json at all", json.dumps(VALID_NOTE)])
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: next(replies))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 200
    assert response.json() == VALID_NOTE


def test_summarize_returns_502_when_still_malformed_after_retry(client, monkeypatch):
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: "still not json")

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 502


def test_summarize_requires_transcript_field(client):
    response = client.post("/summarize", json={})
    assert response.status_code == 422
