import httpx

from opdvertex.core.config import settings


class TranscriptionServiceError(Exception):
    pass


class TranscriptionClient:
    def transcribe(self, audio_bytes: bytes, filename: str) -> str:
        try:
            response = httpx.post(
                f"{settings.transcription_service_url}/transcribe",
                files={"file": (filename, audio_bytes)},
                timeout=120.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise TranscriptionServiceError(str(exc)) from exc
        return response.json()["text"]
