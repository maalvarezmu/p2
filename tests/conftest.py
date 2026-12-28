from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_session
from app.main import app

# A dedicated test database: never touch the real 'judge' database.
ASYNC_TEST_DATABASE_URL = "postgresql+asyncpg://judge:judge@localhost:5432/judge_test"

@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    """Fresh engine, fresh schema per test, then tear it all down.

    The engine is created inside the fixture so it lives on the same event
    loop as the test. A module-level engine would bind its connection pool to
    whichever loop imported it, and pytest-asyncio uses a new loop per test,
    which triggers 'attached to a different loop' errors.
    """
    engine = create_async_engine(ASYNC_TEST_DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as s:
        yield s

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()

@pytest_asyncio.fixture
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """An HTTP client wired to the app, using the test database session."""

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield session

    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as SASession
from sqlalchemy.orm import sessionmaker

# Synchronous test DB access for the worker.
SYNC_TEST_DATABASE_URL = "postgresql+psycopg://judge:judge@localhost:5432/judge_test"

@pytest.fixture
def sync_session():
    """Fresh schema per test on a synchronous session, then tear it down."""
    engine = create_engine(SYNC_TEST_DATABASE_URL)
    session_factory = sessionmaker(engine)

    Base.metadata.create_all(engine)

    with session_factory() as s:
        yield s

    Base.metadata.drop_all(engine)
    engine.dispose()
