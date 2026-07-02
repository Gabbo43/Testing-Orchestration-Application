from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, UploadFile
from faster_whisper import WhisperModel

from transcription.model import get_model, load_model, transcribe_audio


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()  # blocks startup until ready - uvicorn won't accept connections until this returns
    yield


app = FastAPI(title="OPD-Vertex Transcription Service", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/transcribe")
def transcribe(
    file: UploadFile = File(...),
    model: WhisperModel = Depends(get_model),
) -> dict[str, str]:
    text = transcribe_audio(model, file.file)
    return {"text": text}
