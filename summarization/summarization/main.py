from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from summarization.client import LLMClient, SummarizationError

app = FastAPI(title="OPD-Vertex Summarization Service")


def get_llm_client() -> LLMClient:
    return LLMClient()


class SummarizeRequest(BaseModel):
    transcript: str


class SummarizeResponse(BaseModel):
    history: str
    examination: str
    diagnosis: str
    medications: list[str]
    suggestions: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/summarize", response_model=SummarizeResponse)
def summarize(
    payload: SummarizeRequest,
    client: LLMClient = Depends(get_llm_client),
) -> dict:
    try:
        return client.generate_note(payload.transcript)
    except SummarizationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
