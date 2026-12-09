import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from models.db_models import Base

logger = logging.getLogger(__name__)

db_url = settings.get_database_url()

# Engine construction does not connect or substitute another database.
engine = create_engine(db_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(db_engine=None) -> None:
    """Create an explicitly isolated test database."""
    target_engine = db_engine or engine
    if target_engine.dialect.name != "sqlite":
        raise RuntimeError("Use Alembic to initialize PostgreSQL")
    Base.metadata.create_all(bind=target_engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency yielding a SQLAlchemy session context with automatic cleanup."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
