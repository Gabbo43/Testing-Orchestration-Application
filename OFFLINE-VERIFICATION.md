# KAN-12: Zero External Data Leakage — audit + verification

NFR: all processing (transcription, LLM summarization, database storage,
email dispatch) must run fully offline or strictly within the clinic's LAN.
No network packets to external services (OpenAI, Google, Anthropic,
external analytics, etc.) during the consultation workflow.

## Audit findings

- No SDK for any external service (OpenAI/Google/Anthropic/analytics/
  Sentry) exists in any `app/*/pyproject.toml` (`backend`, `transcription`,
  `summarization`).
- Every hardcoded URL in `app/**/*.py` and `app/frontend/src/**` points at
  a docker-compose service name (`ollama`, `transcription`, `summarization`,
  `mailpit`, `mongo`) or `localhost` — nothing external.
- The one genuine internet-reaching mechanism is `app/ollama/entrypoint.sh`'s
  `ollama pull`, which only runs if the model isn't already cached in the
  `ollamadata` volume — a one-time **setup** cost, not a runtime one.

## Finding fixed by this ticket: `uv run` needed network on every restart

The `transcription`, `summarization`, and `backend` Dockerfiles' runtime
`CMD` used plain `uv run ...`. By default `uv run` re-verifies the project
is in sync before executing, and — because the local project package is
itself built with the `hatchling` backend — a container **restart** (not
just the first `docker compose up`) could trigger a fresh `pip`-style fetch
of `hatchling` from PyPI if anything looked stale. Under the isolated
network this failed outright:
```
Failed to fetch: `https://pypi.org/simple/hatchling/`
dns error: failed to lookup address information
```
This is a real violation risk in the NFR's own terms — a clinic server
reboot or container restart is squarely part of normal operation, not
"setup." **Fixed** by adding `--no-sync` to every runtime `uv run`
invocation in all three Dockerfiles: the image is already correctly synced
at build time, so runtime should never re-touch the network. Confirmed
fixed by rebuilding and re-running the full verification below.

## Correction to the original plan: `internal: true` also blocks published ports

The plan assumed `internal: true` only removed a network's outbound route
to the internet, leaving host-published `ports:` (and therefore
Playwright/curl from the host) unaffected. **This was wrong** — Docker
routes host port publishing through the same gateway/NAT machinery that
`internal: true` disables entirely, so a container on an internal-only
network is unreachable from the host too (`docker port` shows no mapping,
`curl localhost:8000` fails to connect at all). Verification therefore runs
**from inside** the isolated network (`docker compose exec`/`run`) rather
than by driving the flow through a browser from the host.

## Reproducing the verification

Run these from `app/`, after the stack has already been brought up
normally at least once (so the Ollama model is cached):

```bash
# 1. Bring the stack up with no route to the outside internet.
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --build

# 2. Negative control: confirm a known external host is actually unreachable
#    from inside the isolated network (proves the isolation is real, not
#    just "happens to not be called").
docker compose exec backend python -c "import urllib.request; urllib.request.urlopen('https://api.openai.com', timeout=3)"
# Expected: socket.gaierror / "Temporary failure in name resolution".

# 3. Positive checks: run each service's own test suite from inside the
#    isolated network - this exercises real inter-service calls (backend
#    <-> Postgres/Mongo/Mailpit, summarization <-> the real local Ollama)
#    without needing any host-reachable port.
docker compose -f docker-compose.yml -f docker-compose.offline.yml run --rm backend uv run pytest
docker compose -f docker-compose.yml -f docker-compose.offline.yml run --rm summarization uv run pytest -m slow
docker compose -f docker-compose.yml -f docker-compose.offline.yml run --rm transcription uv run pytest

# 4. Return to the normal (internet-capable) network for further dev work.
docker compose down
docker compose up -d --build
```

All of the above passed (92 backend tests including a real Mailpit send,
2 summarization tests against the real local Ollama model) with zero
internet route available.

**One caveat, not a product issue:** `transcription`'s own `slow`-marked
test (`test_real_transcription.py`) loads a `tiny` Whisper model fresh via
`huggingface_hub`, which needs network since only the `base` model (the one
the real `/transcribe` endpoint actually uses) is baked into the image at
build time. This is a test-only convenience from KAN-5 (a smaller model for
a faster opt-in test), not a runtime dependency of the product — the actual
service starts up healthy, and its default (non-slow) test suite passes,
under the isolated network with no network access at all.
