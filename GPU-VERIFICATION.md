# KAN-21: GPU-Accelerated LLM Inference — verification

NFR (Epic KAN-20): the local Ollama LLM should use NVIDIA CUDA acceleration
for note generation on hosts with a compatible GPU, while remaining fully
functional on CPU-only hosts. This is what would let a real deployment hit
the KAN-14 note-generation latency target, which `LATENCY.md` already scopes
explicitly to "a standard offline GPU workstation" (measured ~11.3s on the
CPU-only dev machine that produced that doc, against a <5s target).

## Why this is a separate overlay, not a change to `docker-compose.yml`

Docker Compose has no conditional GPU support: a
`deploy.resources.reservations.devices` block with `driver: nvidia` makes
`docker compose up` hard-fail container creation on any host without the
NVIDIA Container Toolkit installed - it does not degrade gracefully to CPU
on its own. So the base `docker-compose.yml` stays untouched (CPU-only,
exactly as before this ticket), and `docker-compose.gpu.yml` adds the GPU
device reservation only when a host explicitly opts in - the same pattern
already used by `docker-compose.offline.yml` / `OFFLINE-VERIFICATION.md`.

**Recommended everyday entrypoint:** `./start.sh` (KAN-34) auto-detects a
usable NVIDIA GPU (both `nvidia-smi` and Docker's `nvidia` runtime must be
present) and picks the right `-f` flags automatically, falling back to
CPU-only if GPU-mode startup itself fails. The explicit `-f` commands below
remain useful for manual verification/debugging, but day-to-day you
shouldn't need to choose between them yourself.

## Reproducing the verification

**CPU fallback (AC2) - any machine:**

```bash
# Base file only, exactly as before this ticket.
docker compose up -d --build
docker compose logs ollama
```

Expected: the stack starts normally and `ollama` serves without ever
requesting a GPU device - there is no failure mode to induce here, because
nothing in the default compose file asks Docker for a GPU. Confirmed locally
(no GPU on this dev machine): the stack starts cleanly and note generation
continues to work via CPU, as it always has.

**GPU acceleration (AC1) - only on a host with a compatible NVIDIA GPU +
CUDA drivers + the NVIDIA Container Toolkit installed:**

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build

# Confirm the container can see the GPU:
docker compose exec ollama nvidia-smi

# Confirm Ollama itself is using it (look for a CUDA/GPU line rather than
# "no compatible GPUs were discovered"):
docker compose logs ollama | grep -i -E "cuda|gpu"

# Confirm a running model reports GPU processor usage, not 100% CPU:
docker compose exec ollama ollama ps
```

Expected: `nvidia-smi` lists the GPU inside the container, the Ollama server
log shows it initializing CUDA, and `ollama ps` reports the loaded model's
`PROCESSOR` as GPU (not `100% CPU`).

**Caveat: AC1 could not be verified in this environment.** This dev machine
has no NVIDIA GPU (the same constraint already documented in `LATENCY.md`),
so `docker-compose.gpu.yml` has only been confirmed to parse and merge
cleanly (`docker compose -f docker-compose.yml -f docker-compose.gpu.yml
config`) and to use the standard, Ollama-documented Compose GPU-reservation
syntax - the actual GPU-accelerated run needs to be confirmed on GPU
hardware using the steps above.
