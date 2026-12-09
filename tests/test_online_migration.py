from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from config import settings


def test_online_upgrade_preserves_legacy_rows(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "legacy.sqlite")
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    backend = Path(__file__).resolve().parents[1] / "backend"
    configuration = Config(str(backend / "alembic.ini"))
    configuration.set_main_option("script_location", str(backend / "alembic"))
    command.upgrade(configuration, "001_initial_schema")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO students (student_id, name, created_at) "
                "VALUES ('legacy-id', 'Legacy candidate', CURRENT_TIMESTAMP)"
            ))
        command.upgrade(configuration, "head")
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT name FROM legacy_students")) == "Legacy candidate"
            assert connection.scalar(text("SELECT count(*) FROM students")) == 0
            constraints = inspect(connection).get_unique_constraints("student_exam_sessions")
            assert any(c["column_names"] == ["exam_session_id", "student_id"] for c in constraints)
    finally:
        engine.dispose()



def test_institution_migration_preserves_existing_exam_ownership(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "existing.sqlite")
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    backend = Path(__file__).resolve().parents[1] / "backend"
    configuration = Config(str(backend / "alembic.ini"))
    configuration.set_main_option("script_location", str(backend / "alembic"))
    command.upgrade(configuration, "004_review_provenance")
    engine = create_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text(
                "INSERT INTO staff_users (staff_id,name,email,hashed_password,role,is_active,is_online,created_at) "
                "VALUES ('teacher','Teacher','original@test.invalid','hash','STAFF',1,0,CURRENT_TIMESTAMP)"
            ))
            db.execute(text(
                "INSERT INTO students (student_id,roll_number,name,created_at) "
                "VALUES ('candidate','R01','Candidate',CURRENT_TIMESTAMP)"
            ))
            db.execute(text(
                "INSERT INTO exam_sessions (session_id,session_code,session_name,exam_type,start_time,end_time,"
                "timezone,status,created_by_faculty_id,created_at,enforcement_mode,notify_on_blocked_app,"
                "notify_on_blocked_website,notify_on_exam_ended) VALUES ('exam','code','Exam','Lab',"
                "CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,'Asia/Kolkata','ENDED','teacher',CURRENT_TIMESTAMP,"
                "'ALERT_ONLY',1,1,1)"
            ))
        command.upgrade(configuration, "head")
        with engine.connect() as db:
            row = db.execute(text(
                "SELECT institution_id,lab_id,created_by_faculty_id FROM exam_sessions WHERE session_id='exam'"
            )).one()
            assert tuple(row) == ("legacy", None, "teacher")
            assert db.scalar(text("SELECT institution_id FROM students WHERE student_id='candidate'")) == "legacy"
            assert db.scalar(text("SELECT institution_id FROM staff_users WHERE staff_id='teacher'")) == "legacy"
    finally:
        engine.dispose()



def test_database_url_preserves_special_password_characters():
    from config import Settings
    from sqlalchemy.engine import make_url

    password = "fake:@/qualification%password"
    settings = Settings(DATABASE_URL="", POSTGRES_PASSWORD=password, _env_file=None)
    assert make_url(settings.get_database_url()).password == password
