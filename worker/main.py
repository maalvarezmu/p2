import json
import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session as SASession

from app.config import settings
from app.models import Submission
from app.enums import StatusEnum
from app.queue import get_sqs_client
from worker.db import Session

from sqlalchemy import update

def _mark_error_if_judging(session: SASession, submission_id: str) -> bool:
    """Mark a submission as 'error', but ONLY if it's still 'judging'."""
    result = session.execute(
        update(Submission)
        .where(Submission.id == submission_id, Submission.status == StatusEnum.JUDGING)
        .values(status=StatusEnum.ERROR)
    )
    session.commit()
    return result.rowcount > 0

def drain_dlq(client, session_factory) -> None:
    """Best-effort: pull failed submissions off the DLQ and mark them 'error'."""
    response = client.receive_message(
        QueueUrl=settings.dlq_url,
        MaxNumberOfMessages=10,   
        WaitTimeSeconds=0,        
    )
    messages = response.get("Messages", [])
    if not messages:
        return

    for message in messages:
        try:
            body = json.loads(message["Body"])
            submission_id = body["submission_id"]
            with session_factory() as session:
                changed = _mark_error_if_judging(session, submission_id)
            if changed:
                print(f"[dlq] marked {submission_id} as error")
            else:
                print(f"[dlq] {submission_id} already resolved, skipping")
        except Exception as exc:
            print(f"[dlq][error] could not process DLQ message: {exc}")
            continue

        client.delete_message(
            QueueUrl=settings.dlq_url,
            ReceiptHandle=message["ReceiptHandle"],
        )

def process_message(session: SASession, body: dict) -> None:
    """Handle one queue message: load, claim, judge, record."""
    from app.models import Problem
    from worker.judge import judge_submission

    submission_id = body["submission_id"]

    submission = session.get(Submission, submission_id)
    if submission is None:
        print(f"[warn] submission {submission_id} not found, skipping")
        return

    if submission.status != StatusEnum.QUEUED and submission.status != StatusEnum.JUDGING:
        print(f"[skip] submission {submission_id} already {submission.status}")
        return

    submission.status = StatusEnum.JUDGING
    session.commit()

    print(f"[judging] {submission_id} ({submission.language})")

    problem = session.get(Problem, submission.problem_id)

    if problem is None:
        print(f"[error] problem {submission.problem_id} not found, skipping")
        submission.status = StatusEnum.ERROR
        return
    
    verdict, runtime_ms = judge_submission(
        language=submission.language,
        source_code=submission.source_code,
        problem_id=submission.problem_id,
        time_limit_ms=problem.time_limit_ms,
    )

    submission.status = StatusEnum.DONE
    submission.verdict = verdict
    submission.runtime_ms = runtime_ms
    submission.judged_at = datetime.now(timezone.utc)
    session.commit()

    print(f"[done] {submission_id} -> {verdict} ({runtime_ms}ms)")

def main() -> None:
    """Poll the queue forever; process and delete messages one by one."""
    client = get_sqs_client()
    print("Worker started. Polling for submissions...")

    while True:
        response = client.receive_message(
            QueueUrl=settings.queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,  # long polling
        )

        messages = response.get("Messages", [])
        if not messages:
            drain_dlq(client, Session)   
            continue

        for message in messages:
            try:
                body = json.loads(message["Body"])
                with Session() as session:
                    process_message(session, body)
            except Exception as exc:
                print(f"[error] processing failed: {exc}")
                continue

            client.delete_message(
                QueueUrl=settings.queue_url,
                ReceiptHandle=message["ReceiptHandle"],
            )

if __name__ == "__main__":
    main()
