from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
from models.domain import SessionStatus


class SessionStartRequest(BaseModel):
    student_id: str = Field(..., json_schema_extra={"example": "STUDENT-001"})
    exam_id: str = Field(..., json_schema_extra={"example": "EXAM-101"})
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, json_schema_extra={"example": {"course": "CS101"}})


class SessionEndRequest(BaseModel):
    session_id: str = Field(..., json_schema_extra={"example": "SES-8a9b0c1d2e3f"})
    reason: Optional[str] = Field(None, json_schema_extra={"example": "Student submitted exam"})



class SessionResponse(BaseModel):
    session_id: str
    student_id: str
    exam_id: str
    status: SessionStatus
    start_time: str
    end_time: Optional[str] = None
    event_count: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)
