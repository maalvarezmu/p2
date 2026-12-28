import json

import boto3
from dotenv import load_dotenv

from app.config import settings

load_dotenv()  # export .env vars into the process environment, so boto3 sees them

def get_sqs_client():
    """Build an SQS client. Uses ElasticMQ locally via AWS_ENDPOINT_URL."""
    return boto3.client(
        "sqs",
        endpoint_url=settings.aws_endpoint_url,  # None in AWS -> real SQS
        region_name=settings.aws_region,
    )

def enqueue_submission(submission_id: str) -> None:
    """Publish a thin message (only the id) so a worker picks it up."""
    client = get_sqs_client()
    client.send_message(
        QueueUrl=settings.queue_url,
        MessageBody=json.dumps({"submission_id": submission_id}),
    )
