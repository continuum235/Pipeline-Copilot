"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routes import router as task_router

# Create tables for this small starter project. Later stages will add a
# production migration tool; keeping startup simple helps us learn the API.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Tracker API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(task_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
