from app.queue import get_sqs_client

client = get_sqs_client()
response = client.create_queue(QueueName="submissions")
print("Queue ready:", response["QueueUrl"])
