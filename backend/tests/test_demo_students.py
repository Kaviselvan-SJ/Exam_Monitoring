from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import main
from models.db_models import Base, Institution, Student
from utils.security import verify_password


def test_demo_students_preserve_existing_credentials(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    monkeypatch.setattr(main, "SessionLocal", sessions)
    with sessions.begin() as db:
        db.add(Institution(institution_id="legacy", name="Demo"))
    main._bootstrap_demo_students()
    with sessions.begin() as db:
        students = db.scalars(select(Student).order_by(Student.roll_number)).all()
        assert [s.roll_number for s in students] == [f"DEMO{i:03}" for i in range(1, 6)]
        assert [s.name for s in students] == ["Jan", "Kavi", "Kani", "Kabil", "Arun"]
        assert all(s.institution_id == "legacy" for s in students)
        assert all(verify_password("12345", s.hashed_password) for s in students)
        assert len({s.hashed_password for s in students}) == 5
        students[0].hashed_password = main.hash_password("changed")
    main._bootstrap_demo_students()
    with sessions() as db:
        students = db.scalars(select(Student).order_by(Student.roll_number)).all()
        assert len(students) == 5
        assert verify_password("changed", students[0].hashed_password)
