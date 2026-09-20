import os
import sys
import tempfile
import pytest
from fastapi.testclient import TestClient

app_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))
if app_dir in sys.path:
    sys.path.remove(app_dir)
sys.path.insert(0, app_dir)

# Clear any cached 'models' package from other test suites (e.g. monitoring-agent)
for mod_name in list(sys.modules.keys()):
    if mod_name == "models" or mod_name.startswith("models."):
        del sys.modules[mod_name]

from main import app


from services.session_service import SessionService
from services.storage_service import LocalFileStorageService
from routers import sessions, events


@pytest.fixture
def temp_data_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


from db.session import init_db, SessionLocal
from models.db_models import StaffUser


@pytest.fixture
def test_client(temp_data_dir):
    # Ensure DB tables are initialized
    init_db()

    # Seed default faculty user if missing
    db = SessionLocal()
    try:
        staff = db.query(StaffUser).filter(StaffUser.staff_id == "FACULTY-001").first()
        if not staff:
            db.add(StaffUser(
                staff_id="FACULTY-001",
                name="Default Faculty",
                email="faculty@university.edu",
                hashed_password="dummy_hash"
            ))
            db.commit()
    finally:
        db.close()


    # Override storage service to use isolated temporary directory
    temp_storage = LocalFileStorageService(data_dir=temp_data_dir)
    temp_service = SessionService(storage_service=temp_storage)

    # Dependency override helper function
    app.dependency_overrides = {}
    
    # We patch default_session_service reference in session_service for handlers
    from services import session_service
    original_service = session_service.default_session_service
    session_service.default_session_service = temp_service

    client = TestClient(app)
    yield client


    session_service.default_session_service = original_service
    app.dependency_overrides.clear()
