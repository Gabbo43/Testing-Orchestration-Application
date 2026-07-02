import pytest
from fastapi.testclient import TestClient

from transcription.main import app
from transcription.model import get_model


class _FakeSegment:
    def __init__(self, text: str):
        self.text = text


class _FakeModel:
    def __init__(self, text: str = "This is a fake transcript."):
        self._text = text

    def transcribe(self, audio):
        return [_FakeSegment(self._text)], object()


@pytest.fixture
def client():
    """Deliberately NOT used as a context manager: FastAPI/Starlette only
    runs lifespan startup (which loads the real Whisper model) when TestClient
    is entered via `with`. Skipping that keeps these tests fast and
    model-free; only the dependency-injected model matters here."""
    app.dependency_overrides[get_model] = lambda: _FakeModel()
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_model, None)
