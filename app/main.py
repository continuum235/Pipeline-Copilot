"""FastAPI application entry point for Pipeline Copilot."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.pipeline import router as pipeline_router

app = FastAPI(title="Pipeline Copilot API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(pipeline_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
