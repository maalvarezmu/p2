from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Load environment variables and validate them by type."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    redis_url: str = ""

    # Queue (SQS in production, ElasticMQ locally via AWS_ENDPOINT_URL).
    queue_url: str = ""
    dlq_url: str = ""
    aws_endpoint_url: str | None = None
    aws_region: str = "us-east-1"


settings = Settings()
