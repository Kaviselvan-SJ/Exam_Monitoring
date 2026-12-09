import logging
import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure app package is in sys.path when running via main.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from db.session import engine
from sqlalchemy import inspect
from alembic.migration import MigrationContext
from routers import health, sessions, events, auth, reports, exam_sessions, websocket, admin, labs

from utils.exceptions import BaseAPIException, custom_api_exception_handler

# Configure structured logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    if len(settings.SECRET_KEY) < 32:
        raise RuntimeError("Configure a SECRET_KEY of at least 32 characters")
    with engine.connect() as connection:
        if MigrationContext.configure(connection).get_current_heads() != ("006_clipboard_evidence",):
            raise RuntimeError("Database revision mismatch. Run the online schema migrations.")
        if "student_exam_sessions" not in inspect(connection).get_table_names():
            raise RuntimeError("Online exam schema is missing")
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
