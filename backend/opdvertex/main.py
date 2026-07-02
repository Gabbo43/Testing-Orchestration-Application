from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from opdvertex.core.config import settings
from opdvertex.modules.patients.router import router as patients_router

app = FastAPI(title="OPD-Vertex API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
