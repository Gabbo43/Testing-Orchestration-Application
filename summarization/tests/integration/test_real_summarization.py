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
    assert isinstance(result["suggestions"], list)


@pytest.mark.skipif(not _ollama_reachable(), reason="No local Ollama reachable at LLM_BASE_URL")
def test_real_llm_flags_a_clear_standard_of_care_omission():
    """Best-effort check that an obvious, undiscussed gap gets flagged at all -
    not a claim about exact wording, which a small local model can't guarantee."""
    client = LLMClient()
    transcript = (
        "Doctor: What brings you in today? "
        "Patient: I've had a chronic cough for the past two months, it just won't go away. "
        "Doctor: Any fever or weight loss? "
        "Patient: No, none of that."
    )

    result = client.generate_note(transcript)

    assert len(result["suggestions"]) > 0
