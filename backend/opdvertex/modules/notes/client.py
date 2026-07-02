import httpx

from opdvertex.core.config import settings


class SummarizationServiceError(Exception):
    pass


class SummarizationClient:
    def summarize(self, transcript_text: str) -> dict:
        try:
            response = httpx.post(
                f"{settings.summarization_service_url}/summarize",
                json={"transcript": transcript_text},
                timeout=120.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SummarizationServiceError(str(exc)) from exc
        return response.json()
