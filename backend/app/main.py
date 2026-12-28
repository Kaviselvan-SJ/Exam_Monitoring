import logging
import os
import sys
from contextlib import asynccontextmanager
from uuid import uuid4

from alembic.migration import MigrationContext
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

# Ensure app package is in sys.path when running via main.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from db.session import SessionLocal, engine
from models.db_models import Institution, LEGACY_INSTITUTION, StaffUser, Student
from routers import health, sessions, events, auth, reports, exam_sessions, websocket, admin, labs
from utils.security import hash_password

from utils.exceptions import BaseAPIException, custom_api_exception_handler

# Configure structured logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

def _bootstrap_default_admin() -> None:
    """Create the initial ADMIN account from env vars if configured and missing."""
    email = settings.DEFAULT_ADMIN_EMAIL.strip().lower()
    password = settings.DEFAULT_ADMIN_PASSWORD
    if not email or not password:
        return
    existing_account = select(StaffUser.staff_id).filter_by(email=email)

    with SessionLocal() as db:
        if db.scalar(existing_account) is not None:
            return
        if not db.get(Institution, LEGACY_INSTITUTION):
            db.add(Institution(institution_id=LEGACY_INSTITUTION, name="Existing institution"))
        db.add(
            StaffUser(
                staff_id=uuid4().hex,
                email=email,
                name=settings.DEFAULT_ADMIN_NAME.strip() or "Administrator",
                role="ADMIN",
                institution_id=LEGACY_INSTITUTION,
                hashed_password=hash_password(password),
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.scalar(existing_account) is None:
                raise
            return
        logger.info("Bootstrapped default ADMIN account: %s", email)


# Demo accounts only. Remove this bootstrap before running real exams.
DEMO_STUDENTS = {
    "DEMO001": ("Jan", "pbkdf2:sha256:100000$b4573f81d56d5a5c17ed495a5d976b78$4554114414ffb43df62aff8bddef6f72d292f80c13f077281c6a8092b6af8295"),
    "DEMO002": ("Kavi", "pbkdf2:sha256:100000$a5be9c49d6112aab03d7a9641670e7a9$bf06f5108c2ce4bdd8d77e4711487a46810d9a0528ae13ef46f6935fd60c6ec2"),
    "DEMO003": ("Kani", "pbkdf2:sha256:100000$b897a546a5b0cf79cb3e3dc5fb0a6473$7c51efba4c05c9f5ebdeddcec8da98355a16d8c766b642d5e01ba761c4e27a05"),
    "DEMO004": ("Kabil", "pbkdf2:sha256:100000$e4ebabdacfeb51c2fd96b7a391ae6ae5$4433dea1493b64df05e3061458957056463705f371a08d959150784c0e0bba44"),
    "DEMO005": ("Arun", "pbkdf2:sha256:100000$81ec2597744ced1e9a699f257e833a5f$72b5984bdf3675fd04fd52551da7db1853eba289dcbb97f9cb65292784cc396b"),
}


def _bootstrap_demo_students() -> None:
    """Create missing demo accounts without resetting existing credentials."""
    institution = LEGACY_INSTITUTION
    with SessionLocal() as db:
        if not db.get(Institution, institution):
            logger.warning("Skipping demo students because the institution does not exist")
            return
        for roll, (name, password_hash) in DEMO_STUDENTS.items():
            query = select(Student.student_id).filter_by(institution_id=institution, roll_number=roll)
            if db.scalar(query) is not None:
                logger.info("Skipping existing student %s", roll)
                continue
            try:
                with db.begin_nested():
                    db.add(Student(student_id=uuid4().hex, institution_id=institution,
                                   roll_number=roll, name=name, hashed_password=password_hash))
            except IntegrityError:
                # Another worker may have inserted this roll during startup.
                if db.scalar(query) is None:
                    raise
        db.commit()
        logger.info("Demo student provisioning completed for %s", institution)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if len(settings.SECRET_KEY) < 32:
        raise RuntimeError("Configure a SECRET_KEY of at least 32 characters")
    with engine.connect() as connection:
        if MigrationContext.configure(connection).get_current_heads() != ("006_clipboard_evidence",):
            raise RuntimeError("Database revision mismatch. Run the online schema migrations.")
        if "student_exam_sessions" not in inspect(connection).get_table_names():
            raise RuntimeError("Online exam schema is missing")
    _bootstrap_default_admin()
    _bootstrap_demo_students()
    logger.info("FastAPI Backend started successfully [Data Dir: %s]", settings.DATA_DIR)
    yield
    logger.info("FastAPI Backend shutting down cleanly.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Consent-based Academic Integrity Behavioral Activity Monitoring API",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS Configuration

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Custom Exception Handler
app.add_exception_handler(BaseAPIException, custom_api_exception_handler)

# Include API Routers under /api/v1
app.include_router(health.router, prefix=settings.API_V1_PREFIX)
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(exam_sessions.router, prefix=settings.API_V1_PREFIX)
app.include_router(sessions.router, prefix=settings.API_V1_PREFIX)
app.include_router(events.router, prefix=settings.API_V1_PREFIX)
app.include_router(reports.router, prefix=settings.API_V1_PREFIX)
app.include_router(websocket.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)
app.include_router(labs.router, prefix=settings.API_V1_PREFIX)





if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
