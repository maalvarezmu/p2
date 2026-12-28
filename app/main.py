from fastapi import FastAPI

from app.routers import submissions

app = FastAPI(title="Mini Online Judge")

@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}

app.include_router(submissions.router)
