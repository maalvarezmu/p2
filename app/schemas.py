from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class SubmissionCreate(BaseModel):
    """What the client sends to create a submission (request body)."""

    problem_id: str
    language: str = Field(pattern="^(cpp|python)$")
    source_code: str = Field(min_length=1, max_length=64_000)

class SubmissionCreated(BaseModel):
    """What we return right after accepting a submission."""

    id: str
    status: str

class SubmissionStatus(BaseModel):
    """What polling returns: current state and, once done, the verdict."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    problem_id: str
    language: str
    status: str
    verdict: str | None
    runtime_ms: int | None
    created_at: datetime
    judged_at: datetime | None
