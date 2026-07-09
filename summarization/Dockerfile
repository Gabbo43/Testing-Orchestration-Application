FROM python:3.12-slim

RUN pip install --no-cache-dir uv

WORKDIR /srv

COPY pyproject.toml ./
RUN uv sync --no-install-project

COPY . .
RUN uv sync

EXPOSE 8000

# --no-sync: see transcription/Dockerfile's comment (KAN-12) - avoids `uv
# run` needing network access on every container start to re-verify the
# already-synced environment.
CMD ["uv", "run", "--no-sync", "uvicorn", "summarization.main:app", "--host", "0.0.0.0", "--port", "8000"]
