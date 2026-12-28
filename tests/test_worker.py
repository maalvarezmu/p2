from worker.main import process_message
from app.models import Problem, Submission

def _make_submission(session, status: str = "queued") -> str:
    """Insert a problem and one submission in the given status; return its id."""
    session.add(
        Problem(
            id="sum-two",
            title="Sum of Two Numbers",
            statement="Read a and b; print a + b.",
            time_limit_ms=1000,
            memory_limit_mb=256,
        )
    )
    submission = Submission(
        id="test-sub-1",
        problem_id="sum-two",
        language="python",
        source_code="print(1)",
        status=status,
    )
    session.add(submission)
    session.commit()
    return submission.id

def test_queued_submission_gets_judged(sync_session) -> None:
    """A 'queued' submission becomes 'done' with a verdict."""
    submission_id = _make_submission(sync_session, status="queued")

    process_message(sync_session, {"submission_id": submission_id})

    result = sync_session.get(Submission, submission_id)
    assert result.status == "done"
    assert result.verdict == "AC"
    assert result.runtime_ms == 42
    assert result.judged_at is not None

def test_already_done_submission_is_not_rejudged(sync_session) -> None:
    """Idempotency: a message for an already-'done' submission is skipped."""
    submission_id = _make_submission(sync_session, status="done")
    # Pretend it already has a verdict a previous run wrote.
    existing = sync_session.get(Submission, submission_id)
    existing.verdict = "WA"
    sync_session.commit()

    process_message(sync_session, {"submission_id": submission_id})

    result = sync_session.get(Submission, submission_id)
    # Still 'done' and the verdict was NOT overwritten by a re-judge.
    assert result.status == "done"
    assert result.verdict == "WA"

def test_unknown_submission_id_does_not_crash(sync_session) -> None:
    """A message pointing at a missing submission is skipped, not fatal."""
    # No submission inserted; the id points at nothing.
    process_message(sync_session, {"submission_id": "does-not-exist"})
    # Reaching here without raising is the assertion.