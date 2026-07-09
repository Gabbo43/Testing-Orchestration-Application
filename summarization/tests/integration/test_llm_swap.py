import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from summarization.client import LLMClient
from summarization.config import settings

FAKE_COMPLETION = {
    "history": "Patient reports symptoms via the alternate engine.",
    "examination": "Unremarkable.",
    "diagnosis": "Swapped-engine diagnosis.",
    "medications": ["Placeholder 10mg once daily"],
    "suggestions": [],
}


class _FakeOpenAICompatibleHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        body = json.loads(self.rfile.read(length))
        assert "messages" in body and "model" in body  # same contract LLMClient sends today

        payload = json.dumps(
            {"choices": [{"message": {"content": json.dumps(FAKE_COMPLETION)}}]}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass  # silence default per-request stderr logging


@pytest.fixture
def fake_llm_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAICompatibleHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()


def test_llm_client_works_against_a_different_server_via_config_only(fake_llm_server, monkeypatch):
    """Proves KAN-13's AC: swapping the LLM engine (e.g. Ollama -> vLLM, or
    here, a minimal stand-in OpenAI-compatible server) needs only a config
    change (LLM_BASE_URL) - zero LLMClient code touched."""
    monkeypatch.setattr(settings, "llm_base_url", fake_llm_server)

    result = LLMClient().generate_note("Doctor: What brings you in? Patient: A checkup.")

    assert result["diagnosis"] == FAKE_COMPLETION["diagnosis"]
    assert result["medications"] == FAKE_COMPLETION["medications"]
