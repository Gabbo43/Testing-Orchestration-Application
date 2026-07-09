# KAN-13: Modular Component Swappability (LLM engine)

NFR AC: changing the local LLM engine (e.g., Ollama → vLLM API) must only
require config/env-var updates, no backend code modification.

## This is already true today

`app/summarization/summarization/client.py`'s `LLMClient._complete` talks
to the LLM purely over the **OpenAI-compatible chat completions surface**:

```python
httpx.post(
    f"{settings.llm_base_url}/chat/completions",
    json={"model": settings.llm_model, "messages": messages, ...},
)
```

`llm_base_url` and `llm_model` are read fresh from `settings` on every
call — nothing about the request is Ollama-specific. Both Ollama and vLLM
expose this exact `/chat/completions` contract, so pointing at a different
engine is **only** these two environment variables
(`app/summarization/summarization/config.py`):

```python
llm_base_url: str = "http://ollama:11434/v1"
llm_model: str = "llama3.2:3b"
```

To swap to a real vLLM instance, for example: set `LLM_BASE_URL` to its
`/v1` OpenAI-compatible endpoint and `LLM_MODEL` to whatever model name
it's serving. No file in `app/summarization/` or `app/backend/` needs to
change.

## Living proof

`app/summarization/tests/integration/test_llm_swap.py` spins up a second,
genuinely different HTTP server (not Ollama, not a mock of `LLMClient`
itself — a real server implementing just the `/chat/completions` contract),
points `settings.llm_base_url` at it, and confirms the unmodified
`LLMClient` code works against it end-to-end. This runs in the default
(fast) test suite, alongside `test_real_summarization.py`'s `slow`-marked
test which proves the *actually configured* engine (Ollama) works with
real inference — together they cover both "the configured engine works"
and "a different engine also works via config alone."

## Scope note

Transcription (`faster-whisper`) and PDF generation (`reportlab`) are
mentioned in this NFR's summary but have no AC coverage, and this codebase
has no second implementation of either to actually swap to — building a
pluggable abstraction with only one implementation, never exercised by a
real swap, would be speculative. Out of scope for this ticket.
