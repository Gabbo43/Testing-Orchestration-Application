import json

from summarization.client import LLMClient

VALID_NOTE = {
    "history": "Patient reports a 3-day cough.",
    "examination": "Chest clear on auscultation.",
    "diagnosis": "Likely viral upper respiratory infection.",
    "medications": ["Paracetamol 500mg PRN"],
    "suggestions": ["Consider ordering a Chest X-Ray given the chronic cough discussed."],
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


def test_summarize_returns_502_when_suggestions_key_missing(client, monkeypatch):
    incomplete = {k: v for k, v in VALID_NOTE.items() if k != "suggestions"}
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: json.dumps(incomplete))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 502


def test_summarize_returns_502_when_suggestions_not_a_list(client, monkeypatch):
    malformed = {**VALID_NOTE, "suggestions": "Consider a Chest X-Ray"}
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: json.dumps(malformed))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 502


def test_summarize_retries_once_when_a_text_field_is_nested_then_succeeds(client, monkeypatch):
    """Small models occasionally nest a text field as an object instead of a
    plain string (e.g. {"chief complaint": "...", "duration": "..."}) - this
    must be caught by _validate and retried, not slip through to an
    uncaught response-model validation error."""
    nested_history = {**VALID_NOTE, "history": {"chief complaint": "cough", "duration": "2 months"}}
    replies = iter([json.dumps(nested_history), json.dumps(VALID_NOTE)])
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: next(replies))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 200
    assert response.json() == VALID_NOTE


def test_summarize_returns_502_when_a_text_field_is_still_nested_after_retry(client, monkeypatch):
    nested_history = {**VALID_NOTE, "history": {"chief complaint": "cough"}}
    monkeypatch.setattr(LLMClient, "_complete", lambda self, messages: json.dumps(nested_history))

    response = client.post("/summarize", json={"transcript": "doctor patient dialogue"})

    assert response.status_code == 502
