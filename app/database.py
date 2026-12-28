from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# ENGINE: manages the connection pool to Postgres. One per application.
engine = create_async_engine(settings.database_url, echo=True)

# SESSION FACTORY: produces a fresh AsyncSession each time we ask for one.
async_session = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    """Base class that all models (tables) inherit from."""
    pass

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: hand out one session per request and close it."""
    async with async_session() as session:
        yield session
