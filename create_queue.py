"""Create the submissions queue and its dead-letter queue, linked so that a
message failing too many times is moved aside instead of retried forever.

Idempotent: safe to run repeatedly (create_queue returns the existing queue).
Works against ElasticMQ locally and real SQS in AWS.
"""
import json

from app.queue import get_sqs_client

MAX_RECEIVE_COUNT = 3  # after 3 failed receives, move the message to the DLQ

def main() -> None:
    client = get_sqs_client()

    # 1. Create the dead-letter queue first (the main queue needs its ARN).
    dlq = client.create_queue(QueueName="submissions-dlq")
    dlq_url = dlq["QueueUrl"]

    dlq_attrs = client.get_queue_attributes(
        QueueUrl=dlq_url, AttributeNames=["QueueArn"]
    )
    dlq_arn = dlq_attrs["Attributes"]["QueueArn"]

    # 2. Create the main queue, pointing its redrive policy at the DLQ.
    redrive_policy = json.dumps(
        {"deadLetterTargetArn": dlq_arn, "maxReceiveCount": MAX_RECEIVE_COUNT}
    )
    main = client.create_queue(
        QueueName="submissions",
        Attributes={"RedrivePolicy": redrive_policy},
    )

    print("DLQ ready:       ", dlq_url)
    print("Main queue ready:", main["QueueUrl"])
    print(f"Redrive: after {MAX_RECEIVE_COUNT} failed receives -> DLQ")

if __name__ == "__main__":
    main()
