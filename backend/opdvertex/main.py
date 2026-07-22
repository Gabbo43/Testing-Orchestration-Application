import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from opdvertex.core.config import settings
from opdvertex.modules.auth.router import router as auth_router
from opdvertex.modules.notes.router import router as notes_router
from opdvertex.modules.patients.router import router as patients_router
from opdvertex.modules.scheduling.router import router as scheduling_router
from opdvertex.modules.transcripts.router import router as transcripts_router

# No prior logging setup existed in this codebase; INFO level so
# notes.service's latency log line (KAN-14) is actually visible via
# `docker compose logs backend` rather than dropped by the default
# WARNING-level root logger.
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="OPD-Vertex API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients_router)
app.include_router(auth_router)
app.include_router(transcripts_router)
app.include_router(notes_router)
app.include_router(scheduling_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
