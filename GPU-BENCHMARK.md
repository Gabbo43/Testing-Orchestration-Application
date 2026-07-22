# KAN-22: GPU vs CPU note-generation latency benchmark

NFR AC (Epic KAN-20): using the existing KAN-14 latency instrumentation,
run a note-generation request on GPU-accelerated hardware, measure and log
it, and compare against the documented ~11-second CPU baseline to confirm a
statistically significant decrease.

This dev machine has a working NVIDIA GPU (RTX 4050 Laptop, driver 555.97,
CUDA 12.5) with Docker's `nvidia` runtime available, so - unlike KAN-21,
where GPU verification had to be deferred to hardware that wasn't
available - this benchmark could be run for real, on both CPU and GPU, on
the same machine.

## Method

Both sides use the exact same benchmark: KAN-14's existing
`backend/tests/integration/test_latency.py`, which runs the real,
unmocked pipeline (backend -> summarization -> the actual local Ollama
`llama3.2:3b` model) and reports `generation_ms` from the response.

```bash
# CPU: base compose file only
docker compose up -d --build

# GPU: base file + the KAN-21 opt-in overlay
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

For each side: one run was discarded as a warm-up (pays the one-time cost
of loading the model into memory/VRAM), then 3 steady-state runs were
taken:

```bash
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py
```

GPU usage was independently confirmed, not just assumed from the compose
config - `docker compose logs ollama` showed:
```
msg="inference compute" id=GPU-... library=CUDA compute=8.9 name=CUDA0 description="NVIDIA GeForce RTX 4050 Laptop GPU" driver=12.5 type=discrete total="6.0 GiB"
```

**Sample size note:** 3 runs per side, on one machine, one time. This is
enough to show the two ranges don't overlap, but it is not a rigorous
statistical study - treat the comparison below as directionally solid, not
as a precise percentage.

## Results

| | Cold (model load) | Steady-state runs | Mean |
|---|---|---|---|
| CPU | 17,202ms | 7143 / 7220 / 7331 ms | ~7,231ms |
| GPU | 18,172ms | 7853 / 7719 / 8059 ms | ~7,877ms |

Cold-start cost is effectively identical either way (~17-18s) - loading the
model into memory dominates the first request regardless of device.
Steady-state, the two ranges (CPU 7143-7331ms, GPU 7719-8059ms) don't
overlap - but in the opposite direction from what was expected.

## Finding: GPU did not outperform CPU on this hardware/model - AC2 not met as measured

The acceptance criteria assumed GPU inference would be significantly
faster than the documented ~11.3s CPU baseline from `LATENCY.md`. The
measured reality is the opposite: **GPU was consistently ~9% slower than a
fresh CPU baseline collected on the same machine**, not faster. (The CPU
mean here, ~7.2s, is also notably better than the ~11.3s figure in
`LATENCY.md` - that number came from a different measurement session,
consistent with `LATENCY.md`'s own note that this step "ranged from ~9s to
over a minute depending on system load.")

This is a real result, not a defect in this repository's code or in the
KAN-21 GPU passthrough setup (which was independently confirmed working -
Ollama genuinely runs inference on the GPU under the overlay). Likely
cause: `llama3.2:3b` is a small model that a modern laptop CPU's
multi-threaded inference can keep pace with, while the RTX 4050 here is a
power-capped mobile GPU (observed capped around 35W in `nvidia-smi`) with
only 6GB VRAM, and Docker Desktop's GPU passthrough adds a WSL2 layer on
top - likely erasing whatever raw compute edge the GPU has for a model
this size. GPU acceleration would plausibly show its expected advantage
with a larger model or concurrent/batched requests, neither of which is
in scope here.

**AC1 is met** - GPU-side generation was measured and logged via the
existing instrumentation (`NoteOut.generation_ms`, the INFO log line from
`backend/opdvertex/modules/notes/service.py`), same as CPU.
**AC2 is not met as measured** - flagging this back to the KAN-20 epic
owner rather than treating it as a silent pass: whether to invest further
here (larger model? higher-power/desktop GPU? batching?) is a product
decision, not something to resolve unilaterally in this ticket.

## Reproducing the verification

```bash
# CPU baseline
docker compose up -d --build
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py  # discard (warm-up)
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py

# GPU (requires a host with a compatible NVIDIA GPU + CUDA drivers + the
# NVIDIA Container Toolkit - see GPU-VERIFICATION.md from KAN-21)
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
docker compose logs ollama | grep -i cuda   # confirm CUDA is actually in use
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py  # discard (warm-up)
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py
docker compose run --rm backend uv run pytest -m slow -v -s tests/integration/test_latency.py

# Return to normal CPU-only dev state
docker compose up -d --build
```

See `LATENCY.md` (KAN-14) for the original CPU-only measurement and
instrumentation this benchmark reuses, and `GPU-VERIFICATION.md` (KAN-21)
for how `docker-compose.gpu.yml` enables GPU mode.

## Re-verification (KAN-33)

KAN-33 is an NFR task requesting the same two things this document
already covers (CUDA passthrough works; GPU shows a measurable latency
improvement over CPU) - effectively a duplicate of KAN-21/KAN-22. Per
explicit direction, this was treated as a re-verification pass: the
exact procedure above was re-run for a fresh data point (hardware
thermal state and background load can vary run to run), rather than
re-implementing anything.

| | Cold (model load) | Steady-state runs | Mean |
|---|---|---|---|
| CPU | 19,223ms | 5934 / 7508 / 6436 ms | ~6,626ms |
| GPU | 15,724ms | 8547 / 6920 / 6703 ms | ~7,390ms |

**Same direction as the original finding**: GPU steady-state
(~7,390ms) was still slower than CPU steady-state (~6,626ms) on this
machine - about 11.5% slower this run, versus ~9% slower originally.
Both sides ran noticeably faster in absolute terms than the original
KAN-22 measurement (likely less background system load this session),
but which device is faster did not change. One CPU run needed a retry
(a transient failure, not a slow/hung result - the retry passed cleanly
at 7508ms and is the value used above), consistent with this being a
real, unmocked pipeline rather than a deterministic benchmark harness.

**AC1 remains met** (CUDA passthrough independently reconfirmed active
via `docker compose logs ollama`). **AC2 remains not met as measured** -
two independent runs, on two different days, both show GPU slower than
CPU on this hardware/model combination. This strengthens rather than
weakens the original KAN-22 conclusion.
