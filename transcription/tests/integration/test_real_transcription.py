import io
import wave

import pytest
from faster_whisper import WhisperModel

from transcription.model import transcribe_audio


def make_silent_wav(duration_seconds: float = 1.0, sample_rate: int = 16000) -> io.BytesIO:
    """A short silent clip - enough to prove the real model loads and runs
    end-to-end without erroring. Not a claim about transcription accuracy,
    which needs real speech and is out of scope for an automated test."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * int(sample_rate * duration_seconds))
    buffer.seek(0)
    return buffer


@pytest.mark.slow
def test_real_tiny_model_transcribes_without_error():
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    audio = make_silent_wav()

    text = transcribe_audio(model, audio)

    assert isinstance(text, str)
