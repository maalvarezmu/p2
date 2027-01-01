"""Business operations shared by the API (JSON) and the views (HTML forms)."""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import StatusEnum
from app.models import Problem, Submission
from app.queue import enqueue_submission

class ProblemNotFound(Exception):
    """Raised when a submission references a problem that doesn't exist."""

async def create_submission(
    session: AsyncSession,
    problem_id: str,
    language: str,
    source_code: str,
) -> Submission:
    """Validate, persist a 'queued' submission, and enqueue it for judging.

    Shared by POST /api/v1/submissions and POST /submit.
    """
    problem = await session.get(Problem, problem_id)
    if problem is None:
        raise ProblemNotFound(problem_id)

    submission = Submission(
        id=str(uuid.uuid4()),
        problem_id=problem_id,
        language=language,
        source_code=source_code,
        status=StatusEnum.QUEUED,
    )
    session.add(submission)
    await session.commit()
    enqueue_submission(submission.id)
    return submission
