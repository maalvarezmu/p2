import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Problem
from app.enums import StatusEnum

async def _seed_problem(session: AsyncSession) -> None:
    """Insert one known problem so submissions have something to point at."""
    session.add(
        Problem(
            id="sum-two",
            title="Sum of Two Numbers",
            statement="Read a and b; print a + b.",
            time_limit_ms=1000,
            memory_limit_mb=256,
        )
    )
    await session.commit()

@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@pytest.mark.asyncio
async def test_create_submission_returns_201_and_id(
    client: AsyncClient, session: AsyncSession
) -> None:
    await _seed_problem(session)

    response = await client.post(
        "/api/v1/submissions",
        json={
            "problem_id": "sum-two",
            "language": "cpp",
            "source_code": "int main(){}",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert body["status"] == StatusEnum.QUEUED

@pytest.mark.asyncio
async def test_submission_to_unknown_problem_returns_404(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/submissions",
        json={
            "problem_id": "does-not-exist",
            "language": "cpp",
            "source_code": "int main(){}",
        },
    )
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_invalid_language_returns_422(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/submissions",
        json={
            "problem_id": "sum-two",
            "language": "rust",
            "source_code": "fn main(){}",
        },
    )
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_poll_returns_queued_state(
    client: AsyncClient, session: AsyncSession
) -> None:
    await _seed_problem(session)

    created = await client.post(
        "/api/v1/submissions",
        json={
            "problem_id": "sum-two",
            "language": "python",
            "source_code": "print(sum(map(int, input().split())))",
        },
    )
    submission_id = created.json()["id"]

    response = await client.get(f"/api/v1/submissions/{submission_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == submission_id
    assert body["status"] == StatusEnum.QUEUED
    assert body["verdict"] is None
