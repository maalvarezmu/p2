import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Submission
from app.schemas import SubmissionCreate, SubmissionCreated, SubmissionStatus
from app.services import ProblemNotFound, create_submission as create_submission_service

router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])

@router.post("", response_model=SubmissionCreated, status_code=status.HTTP_201_CREATED)
async def create_submission(
    payload: SubmissionCreate,
    session: AsyncSession = Depends(get_session),
) -> Submission:
    """Accept a submission, persist it, and return its id."""
    try:
        return await create_submission_service(
            session, payload.problem_id, payload.language, payload.source_code
        )
    except ProblemNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{payload.problem_id}' not found",
        )

@router.get("/{submission_id}", response_model=SubmissionStatus)
async def get_submission(
    submission_id: str,
    session: AsyncSession = Depends(get_session),
) -> Submission:
    """Polling endpoint: return the current state (and verdict, once judged)."""
    submission = await session.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return submission
