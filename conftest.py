"""Isolate integration tests from any configured application database."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

_test_directory = TemporaryDirectory(prefix="exam-monitoring-tests-")
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_test_directory.name) / "test.sqlite")
os.environ["SECRET_KEY"] = "integration-test-only-signing-secret-key"
os.environ["DEFAULT_ADMIN_EMAIL"] = ""
os.environ["DEFAULT_ADMIN_PASSWORD"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["DATA_DIR"] = str(Path(_test_directory.name) / "data")
_backend = Path(__file__).parent / "backend"
sys.path.insert(0, str(_backend / "app"))
sys.path.insert(0, str(_backend.parent / "tests"))

# Import the API before the Windows agent adds its own main.py to sys.path.
from main import app


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database():
    from alembic import command
    from alembic.config import Config

    configuration = Config(str(_backend / "alembic.ini"))
    configuration.set_main_option("script_location", str(_backend / "alembic"))
    command.upgrade(configuration, "head")
    yield
    from db.session import engine

    engine.dispose()
    _test_directory.cleanup()


@pytest.fixture
def online_client():
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        yield client
