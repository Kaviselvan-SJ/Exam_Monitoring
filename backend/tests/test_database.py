import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.db_models import Base, StaffUser, ExamSessionDB
from repositories.exam_session_repository import ExamSessionRepository


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    # Create dummy staff user
    staff = StaffUser(
        staff_id="FAC-001",
        name="Dr. Smith",
        email="smith@university.edu",
        hashed_password="hashed_pass"
    )
    db.add(staff)
    db.commit()

    try:
        yield db
    finally:
        db.close()


def test_create_and_get_exam_session(db_session):
    repo = ExamSessionRepository(db_session)
    now = datetime.now(timezone.utc)

    session = repo.create_exam_session(
        session_code="TEST_CODE_01",
        session_name="Database Systems Test",
        exam_type="Lab",
        description="SQL & Monitoring test",
        start_time=now,
        end_time=now,
        timezone_str="Asia/Kolkata",
        faculty_id="FAC-001",
        blocked_applications=["discord.exe", "telegram.exe"],
        blocked_websites=["youtube.com", "chat.openai.com"],
        enforcement_mode="ALERT_AND_BLOCK",
        notify_on_blocked_app=True,
        notify_on_blocked_website=True,
        notify_on_exam_ended=True,
    )


    assert session is not None
    assert session.session_code == "TEST_CODE_01"
    assert session.blocked_applications == ["discord.exe", "telegram.exe"]
    assert session.blocked_websites == ["youtube.com", "chat.openai.com"]
    assert session.enforcement_mode == "ALERT_AND_BLOCK"

    fetched = repo.get_by_code_or_id("TEST_CODE_01")

    assert fetched is not None
    assert fetched.session_name == "Database Systems Test"
