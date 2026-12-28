from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Load environment variables and validate them by type."""

    model_config = SettingsConfigDict(env_file=".env")
    
    database_url: str = ""
    redis_url: str = ""


settings = Settings()
