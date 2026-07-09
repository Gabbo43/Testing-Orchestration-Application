FROM python:3.12-slim

# ffmpeg isn't load-bearing for the happy path (faster-whisper's PyAV
# dependency bundles its own codec libs and can decode browser MediaRecorder
# output directly), but it's cheap and useful for debugging with ffprobe.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

WORKDIR /srv

COPY pyproject.toml ./
RUN uv sync --no-install-project

COPY . .
RUN uv sync

# Bake the model weights into the image at build time - the running
# container needs no internet access, the most literal reading of
# "no cloud dependencies." Must match config.py's defaults.
RUN uv run python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"

EXPOSE 8000

# --no-sync: `uv run` re-verifies/rebuilds the local project package on every
# invocation by default, which needs network access to fetch build backends
# (hatchling) if anything looks stale - a real risk on a container restart
# with no internet (KAN-12). The image is already correctly synced at build
# time above; runtime should never need to touch the network again.
CMD ["uv", "run", "--no-sync", "uvicorn", "transcription.main:app", "--host", "0.0.0.0", "--port", "8000"]
