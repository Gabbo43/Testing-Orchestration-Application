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

CMD ["uv", "run", "uvicorn", "transcription.main:app", "--host", "0.0.0.0", "--port", "8000"]
