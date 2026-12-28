from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

# The worker talks to Postgres synchronously (it processes one job at a time).
sync_database_url = settings.database_url.replace(
    "postgresql+asyncpg://", "postgresql+psycopg://"
)

engine = create_engine(sync_database_url)
Session = sessionmaker(engine)
