import json
import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session as SASession

from app.config import settings
from app.models import Submission
from app.queue import get_sqs_client
from worker.db import Session

def judge(submission: Submission) -> tuple[str, int]:
    """Decide a verdict for the submission.

    STUB for Step B: returns a fake verdict so we can prove the full
    async pipeline end to end. Real judging (compile, run against test
    cases, measure time/memory) arrives in Step C.
    """
    return "AC", 42

def process_message(session: SASession, body: dict) -> None:
    """Handle one queue message: load, claim, judge, record."""
    submission_id = body["submission_id"]

    submission = session.get(Submission, submission_id)
    if submission is None:
        print(f"[warn] submission {submission_id} not found, skipping")
        return

    # Idempotency guard: only judge if still 'queued'. 
    if submission.status != "queued" and submission.status != "judging":
        print(f"[skip] submission {submission_id} already {submission.status}")
        return

    submission.status = "judging"
    session.commit()

    print(f"[judging] {submission_id} ({submission.language})")
    verdict, runtime_ms = judge(submission)

    submission.status = "done"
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
