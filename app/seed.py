import asyncio

from sqlalchemy import select

from app.database import async_session
from app.models import Problem

# A small, fixed catalogue of problems for local, CI, and demo environments.
PROBLEMS = [
    {
        "id": "sum-two",
        "title": "Sum of Two Numbers",
        "statement": "Read two integers a and b on one line; print a + b.",
        "time_limit_ms": 1000,
        "memory_limit_mb": 256,
    },
    {
        "id": "reverse-string",
        "title": "Reverse a String",
        "statement": "Read a single line; print it reversed.",
        "time_limit_ms": 1000,
        "memory_limit_mb": 256,
    },
]

async def seed() -> None:
    """Insert the fixed problems if they are not already present (idempotent)."""
    created, skipped = 0, 0
    async with async_session() as session:
        for data in PROBLEMS:
            existing = await session.get(Problem, data["id"])
            if existing is None:
                session.add(Problem(**data))
                created += 1
            else:
                skipped += 1
        await session.commit()
    print(f"Seed completed: {created} created, {skipped} skipped")

if __name__ == "__main__":
    asyncio.run(seed())
