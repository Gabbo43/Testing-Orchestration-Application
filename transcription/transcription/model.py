from typing import BinaryIO

from faster_whisper import WhisperModel

from transcription.config import settings

_model: WhisperModel | None = None


def load_model() -> None:
    """Loads the model once, at app startup (see main.py's lifespan) - never
    lazily per-request, since loading is the expensive part."""
    global _model
    if _model is None:
        _model = WhisperModel(
            settings.whisper_model_size,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )


def get_model() -> WhisperModel:
    if _model is None:
        raise RuntimeError("Model not loaded - load_model() must run at startup first.")
    return _model


def transcribe_audio(model: WhisperModel, audio: str | BinaryIO) -> str:
    segments, _info = model.transcribe(audio)
    return " ".join(segment.text.strip() for segment in segments).strip()
