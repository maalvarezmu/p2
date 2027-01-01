from fastapi import FastAPI

from app.routers import submissions

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from pathlib import Path

from app.routers import submissions, views

app = FastAPI(title="Mini Online Judge")

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}

app.include_router(submissions.router)  
app.include_router(views.router)      
