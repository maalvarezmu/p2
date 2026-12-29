import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Problem, Submission
from app.enums import StatusEnum
from app.queue import enqueue_submission
from app.schemas import SubmissionCreate, SubmissionCreated, SubmissionStatus

router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])

@router.post("", response_model=SubmissionCreated, status_code=status.HTTP_201_CREATED)
async def create_submission(
    payload: SubmissionCreate,
    session: AsyncSession = Depends(get_session),
) -> Submission:
    """Accept a submission, persist it as 'queued', and return its id."""
    # The referenced problem must exist before we accept the submission.
    problem = await session.get(Problem, payload.problem_id)
    if problem is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{payload.problem_id}' not found",
        )

    submission = Submission(
        id=str(uuid.uuid4()),
        problem_id=payload.problem_id,
        language=payload.language,
        source_code=payload.source_code,
        status=StatusEnum.QUEUED,
    )
    session.add(submission)
    await session.commit()

    # Double-write: we commit to Postgres first, then enqueue. KNOWN LIMITATION
    enqueue_submission(submission.id)

    return submission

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
