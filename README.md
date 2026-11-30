# OPD-Vertex

A privacy-first assistant for outpatient clinics. Patients book appointments,
doctors run consultations that are **transcribed and summarised by AI**, and
prescriptions are reviewed by the doctor and sent to the patient. All AI runs
**locally**: no patient data is ever sent to an external service.

> **Built with AI orchestration.** Every feature in this repo started as a
> Jira ticket drafted by Gemini from a requirements document, and was then
> planned, implemented and tested by Claude Code, with a human approving each
> plan and pull request. The pipeline lives in
> [Testing-Orchestration](https://github.com/Gabbo43/Testing-Orchestration),
> and the rules Claude Code follows here are in [`CLAUDE.md`](CLAUDE.md).

---

## What it does

| Role        | What they can do |
|-------------|------------------|
| **Patient** | Register, book an appointment with an available doctor, see upcoming bookings and received prescriptions |
| **Doctor**  | See today's appointments and patients, start a consultation, get a live transcript and an AI-drafted note with suggested medications, review and approve it, and send the prescription to the patient by email |
| **Admin**   | Create doctor and admin accounts, book appointments on a patient's behalf |

## How it is built

```
 Browser ──▶ frontend (React)  ──▶  backend (FastAPI) ──▶ PostgreSQL  (users, bookings)
                                         │             └─▶ MongoDB     (transcripts, notes)
                                         ├──▶ transcription (Whisper, speech to text)
                                         ├──▶ summarization ──▶ Ollama (local LLM, llama3.2:3b)
                                         └──▶ Mailpit (catches outgoing emails)
```

| Folder           | What it is |
|------------------|------------|
| `frontend/`      | React + TypeScript + Vite web app |
| `backend/`       | Python FastAPI API: auth, scheduling, patients, transcripts, notes |
| `transcription/` | Speech-to-text service (Whisper, runs on CPU by default) |
| `summarization/` | Turns a transcript into a clinical note, using the local LLM |
| `ollama/`        | Runs the local LLM and downloads the model on first start |

Every service runs in Docker, started together with Docker Compose.

---

## Run it

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or
  Docker Engine with the Compose plugin)
- Several GB of free disk space and RAM for the images and the local AI
  models (a machine with 16 GB of RAM is comfortable)

### Start
```bash
git clone https://github.com/Gabbo43/Testing-Orchestration-Application.git opd-vertex
cd opd-vertex
docker compose up -d --build
```
The **first start takes a while** (often 10+ minutes), because Docker builds
the images and downloads the speech and language models. Later starts take
seconds.

On macOS, Linux or Git Bash you can use `./start.sh` instead. It detects an
NVIDIA GPU and uses it for the LLM if one is available, otherwise it starts
in CPU mode.

### Open
| What | Address |
|------|---------|
| The app | http://localhost:5173 |
| API documentation | http://localhost:8000/docs |
| Mailpit (emails the app sends) | http://localhost:8025 |

### Demo accounts
The app creates these accounts on first start. They are **for local testing
only**; change them in `docker-compose.yml` before running it anywhere real.

| Role    | Email                   | Password               |
|---------|-------------------------|------------------------|
| Admin   | `admin@opdvertex.com`   | `dev-admin-password`   |
| Doctor  | `doctor@opdvertex.com`  | `dev-doctor-password`  |
| Patient | `patient@opdvertex.com` | `dev-patient-password` |

You can also register a new patient from the login page.

### Stop
```bash
docker compose down        # stop, keep the data
docker compose down -v     # stop and delete all data (databases, models)
```

---

## Run the tests

Start the app first (`docker compose up -d`), because some tests use its
database.

```bash
# Backend (needs Python 3.12+ and uv: https://docs.astral.sh/uv/)
cd backend && uv run pytest

# Transcription and summarization services
cd transcription && uv run pytest
cd summarization && uv run pytest

# Frontend unit tests
cd frontend && npm install && npm test

# Frontend end-to-end tests (Playwright, uses the running app)
cd frontend && npx playwright install && npm run test:e2e
```

---

## Optional modes

- **GPU:** if you have an NVIDIA GPU with the NVIDIA Container Toolkit,
  `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`
  runs the LLM on the GPU. See [GPU-VERIFICATION.md](GPU-VERIFICATION.md)
  and [GPU-BENCHMARK.md](GPU-BENCHMARK.md).
- **Offline proof:** `docker-compose.offline.yml` cuts every service off from
  the internet to prove nothing leaves the machine. See
  [OFFLINE-VERIFICATION.md](OFFLINE-VERIFICATION.md).
- **Different LLM:** the summarizer talks to any server with an
  OpenAI-compatible `/chat/completions` endpoint (Ollama, vLLM and others).
  Change `LLM_BASE_URL` and `LLM_MODEL` in `docker-compose.yml`, with no code
  changes. See [SWAPPABILITY.md](SWAPPABILITY.md).

More verification notes: [LATENCY.md](LATENCY.md),
[RESPONSIVE-VERIFICATION.md](RESPONSIVE-VERIFICATION.md).

---

## Develop it with the orchestration

To add features the same way this app was built:

1. Set up the pipeline from
   [Testing-Orchestration](https://github.com/Gabbo43/Testing-Orchestration)
   and point it at your own Jira project.
2. Open Claude Code in this folder and connect it to Jira:
   ```bash
   claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp/authv2
   ```
   then run `/mcp` inside the session and log in.
3. Ask Claude Code to implement a ticket, e.g. "Implement PROJ-12". It
   follows [`CLAUDE.md`](CLAUDE.md): brainstorm and questions, a plan you
   approve (saved in `outputs/`), then code, tests and a pull request.

The frontend runs with hot reload, so code changes show up in the browser
straight away. If they don't (this can happen with Docker on Windows), run
`docker compose restart frontend`.

## License

[MIT](LICENSE)
