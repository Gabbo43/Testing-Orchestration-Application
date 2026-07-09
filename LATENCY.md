# KAN-14: Local Processing Latency

NFR AC: the end-to-end time from finishing transcription to presenting the
LLM-generated note draft and suggestion alerts must be under 5.0 seconds
**on a standard offline GPU workstation**.

## Measured reality on this dev machine (CPU-only)

```
Note generation for booking bdf62a5c-85ac-43a1-b104-d95e367816d9 took 11258ms
(KAN-14 target: <5000ms on GPU hardware)
```
Measured via `app/backend/tests/integration/test_latency.py`, running the
real, configured pipeline (backend → summarization → the actual local
Ollama `llama3.2:3b` model) — not mocked. **~11.3 seconds, more than
double the 5s target**, on this machine. Across e2e runs earlier in this
project's history the same generation step has ranged from ~9s to over a
minute depending on system load.

This is expected, not a defect: the AC itself scopes the 5s target to a
**GPU workstation**. LLM inference is fundamentally CPU-vs-GPU throughput
bound for a given model size — no code-level change in this repository
closes that gap. No optimization is attempted here for that reason; the
bottleneck isn't an algorithmic or architectural inefficiency this
codebase controls.

## Durable instrumentation (what this ticket actually adds)

Rather than a one-off measurement that goes stale the moment nobody's
looking, note generation now measures and **persists** its own latency:

- `NoteOut.generation_ms` — the summarization call's wall-clock duration in
  milliseconds, set on every (re)generation
  (`app/backend/opdvertex/modules/notes/service.py`'s `create_note`).
- An `INFO`-level log line on every generation, visible via
  `docker compose logs backend`, stating the measured time against the
  5000ms/GPU target for context.

A real clinic deployment on actual GPU hardware can watch `generation_ms`
in the API responses (or grep the logs) to confirm they're actually
meeting the target in production — not just trust a single test run from
a different machine.

## Verification

```bash
docker compose run --rm backend uv run pytest -m slow -v -s
```
Runs `test_latency.py` against the real summarization/Ollama pipeline and
prints the measured `generation_ms`. Assertions are intentionally soft
(`generation_ms > 0` and `< 120_000`, i.e. "produced a real measurement and
didn't hang") rather than a hard `< 5000` assertion, since that target is
known unmeetable on this CPU-only hardware and asserting it here would
just be a permanently-red test, not a useful signal.

## Related fix found while measuring

Getting a genuine end-to-end measurement surfaced an unrelated but real
bug: the summarization service's response validation (`_validate` in
`app/summarization/summarization/client.py`) checked that `medications`
and `suggestions` were lists, but never checked that `history`,
`examination`, and `diagnosis` were actually strings. When the small model
occasionally nested one of those fields as an object instead of plain
text, it passed `_validate` silently and then crashed at FastAPI's
response-model serialization layer as an uncaught 500 - bypassing the
existing retry-once mechanism entirely, which exists precisely to handle
this class of drift. Fixed by validating those three fields are strings
too, so a nested/malformed response now correctly triggers the existing
retry-then-502 path instead of an uncaught crash.
