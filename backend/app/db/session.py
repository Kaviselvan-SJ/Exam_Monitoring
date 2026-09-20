import os
import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import OperationalError

from config import settings
from models.db_models import Base

logger = logging.getLogger(__name__)

db_url = settings.get_database_url()

# Fallback to local SQLite if Postgres is configured but not reachable
try:
    if db_url.startswith("sqlite"):
        engine = create_engine(db_url, connect_args={"check_same_thread": False})
    else:
        engine = create_engine(db_url, pool_pre_ping=True)
        # Test connection
        with engine.connect() as conn:
            pass
except Exception as e:
    logger.warning("Primary database connection (%s) unavailable: %s. Falling back to local SQLite database.", db_url, e)
    sqlite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "exam_monitoring.db"))
    db_url = f"sqlite:///{sqlite_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(db_engine=None) -> None:
    """Initialize database tables and auto-migrate any missing columns."""
    target_engine = db_engine or engine
    Base.metadata.create_all(bind=target_engine)

    try:
        with target_engine.connect() as conn:
            # Check staff_users columns
            res_staff = conn.exec_driver_sql("PRAGMA table_info(staff_users)").fetchall()
            existing_staff = [r[1] for r in res_staff] if res_staff else []
            if existing_staff:
                if "username" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN username VARCHAR(64)")
                if "is_active" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN is_active BOOLEAN DEFAULT 1")
                if "last_login" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN last_login DATETIME")
                if "last_seen" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN last_seen DATETIME")
                if "current_session_name" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN current_session_name VARCHAR(255)")
                if "is_online" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN is_online BOOLEAN DEFAULT 0")
                if "department" not in existing_staff:
                    conn.exec_driver_sql("ALTER TABLE staff_users ADD COLUMN department VARCHAR(128)")

            # Check exam_sessions columns
            res_sess = conn.exec_driver_sql("PRAGMA table_info(exam_sessions)").fetchall()
            existing_sess = [r[1] for r in res_sess] if res_sess else []
            if existing_sess:
                if "exam_question" not in existing_sess:
                    conn.exec_driver_sql("ALTER TABLE exam_sessions ADD COLUMN exam_question TEXT")

            conn.commit()
    except Exception as e:
        logger.debug("Column migration check completed (%s)", e)

    logger.info("Database tables initialized successfully.")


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
