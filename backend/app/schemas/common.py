from typing import Any, Dict, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str


class ErrorDetailResponse(BaseModel):
    error: str
    detail: str
    status_code: int
    extra: Optional[Dict[str, Any]] = None
