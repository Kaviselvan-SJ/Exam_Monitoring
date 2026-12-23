from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import main
from models.db_models import Base, Institution, LEGACY_INSTITUTION, StaffUser
from utils.security import hash_password, verify_password


def test_workers_bootstrap_the_same_admin(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'bootstrap.sqlite'}")
    sessions = sessionmaker(bind=engine)
    Base.metadata.create_all(engine, tables=[Institution.__table__, StaffUser.__table__])
    with sessions.begin() as db:
        db.add(Institution(institution_id=LEGACY_INSTITUTION, name="Existing institution"))

    password = "Synthetic bootstrap password"
    ready_to_insert = Barrier(2, timeout=10)

    def hash_after_both_workers_check_email(value):
        ready_to_insert.wait()
        return hash_password(value)

    monkeypatch.setattr(main, "SessionLocal", sessions)
    monkeypatch.setattr(main, "hash_password", hash_after_both_workers_check_email)
    monkeypatch.setattr(main.settings, "DEFAULT_ADMIN_EMAIL", " ADMIN@EXAMPLE.INVALID ")
    monkeypatch.setattr(main.settings, "DEFAULT_ADMIN_PASSWORD", password)
    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            first = workers.submit(main._bootstrap_default_admin)
            second = workers.submit(main._bootstrap_default_admin)
            first.result(timeout=15)
            second.result(timeout=15)

        monkeypatch.setattr(main.settings, "DEFAULT_ADMIN_PASSWORD", "Different password")
        main._bootstrap_default_admin()
        with sessions() as db:
            admin = db.scalars(select(StaffUser)).one()
            assert admin.email == "admin@example.invalid"
            assert admin.role == "ADMIN"
            assert verify_password(password, admin.hashed_password)
    finally:
        engine.dispose()
