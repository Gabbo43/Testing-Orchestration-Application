import httpx
import pytest

from summarization.client import LLMClient
from summarization.config import settings

pytestmark = pytest.mark.slow


def _ollama_reachable() -> bool:
    try:
        httpx.get(f"{settings.llm_base_url}/models", timeout=5.0)
        return True
    except httpx.HTTPError:
        return False


@pytest.mark.skipif(not _ollama_reachable(), reason="No local Ollama reachable at LLM_BASE_URL")
def test_real_llm_produces_structured_note():
    """Proves the real model loads and returns the required shape end-to-end.
    Not a claim about clinical accuracy, which is out of scope for an
    automated test."""
    client = LLMClient()
    transcript = "Doctor: What brings you in today? Patient: I've had a cough for three days."

    result = client.generate_note(transcript)

    assert isinstance(result["history"], str)
    assert isinstance(result["examination"], str)
    assert isinstance(result["diagnosis"], str)
    assert isinstance(result["medications"], list)
