from typing import Literal, Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CreateExamSessionRequest(BaseModel):
    lab_id: Optional[str] = Field(None, max_length=64)
    session_name: str = Field(..., json_schema_extra={"example": "Python_lab_sec2_batch1"})
    session_code: str = Field(..., json_schema_extra={"example": "Python_lab_sec2_batch1"})
    exam_type: str = Field("Programming Lab", json_schema_extra={"example": "Programming Lab"})
    description: Optional[str] = Field(None, json_schema_extra={"example": "End semester programming lab examination"})
    exam_question: Optional[str] = Field(None, max_length=10000, json_schema_extra={"example": "Implement a Python program to read a list of integers, sort the values using an appropriate algorithm, and display the sorted result."})
    start_date: str = Field(..., json_schema_extra={"example": "2026-08-23"})
    start_time: str = Field(..., json_schema_extra={"example": "10:00 AM"})
    end_date: str = Field(..., json_schema_extra={"example": "2026-08-23"})
    end_time: str = Field(..., json_schema_extra={"example": "12:00 PM"})
    timezone: str = Field("Asia/Kolkata", json_schema_extra={"example": "Asia/Kolkata"})
    blocked_applications: Optional[List[str]] = Field(default_factory=list)
    blocked_websites: Optional[List[str]] = Field(default_factory=list)
    enforcement_mode: str = Field("ALERT_AND_BLOCK")
    notify_on_blocked_app: bool = Field(True)
    notify_on_blocked_website: bool = Field(True)
    notify_on_exam_ended: bool = Field(True)
    capture_clipboard_text: bool = False


class ExamSessionResponse(BaseModel):
    institution_id: str
    lab_id: Optional[str] = None
    lab_name: Optional[str] = None
    session_id: str
    session_code: str
    session_name: str
    exam_type: str
    description: Optional[str] = None
    exam_question: Optional[str] = None
    start_time_iso: str
    end_time_iso: str
    start_time_ist: str
    end_time_ist: str
    start_date: str
    start_time: str
    end_date: str
    end_time: str
    timezone: str
    status: str
    created_by_faculty_id: str
    total_students: int = 0
    active_students: int = 0
    requires_review: int = 0
    high_risk_signals: int = 0
    actual_end_time: Optional[str] = None
    ended_by: Optional[str] = None
    end_reason: Optional[str] = None
    blocked_applications: List[str] = Field(default_factory=list)
    blocked_websites: List[str] = Field(default_factory=list)
    enforcement_mode: str = "ALERT_AND_BLOCK"
    notify_on_blocked_app: bool = True
    notify_on_blocked_website: bool = True
    notify_on_exam_ended: bool = True
    capture_clipboard_text: bool = False



class StudentJoinRequest(BaseModel):
    session_id: str = Field(..., json_schema_extra={"example": "Python_lab_sec2_batch1"})
    roll_number: str = Field(..., json_schema_extra={"example": "23CSE101"})
    name: str = Field(..., json_schema_extra={"example": "John Doe"})
    password: Optional[str] = Field(None, json_schema_extra={"example": "StudentPass123!"})


class ForceEndSessionRequest(BaseModel):
    reason: Optional[str] = Field("FACULTY_TERMINATED", json_schema_extra={"example": "FACULTY_TERMINATED"})


class UpdateStudentReviewRequest(BaseModel):
    assessment_id: Optional[str] = Field(None, max_length=64)
    review_status: Literal["UNREVIEWED", "UNDER_REVIEW", "REVIEWED", "CLEARED", "FLAGGED_FOR_FURTHER_REVIEW"] = Field(..., json_schema_extra={"example": "REVIEWED"})
    notes: Optional[str] = Field(None, max_length=10000, json_schema_extra={"example": "Verified code timeline; copy latency was due to specs documentation lookup."})


class RequestStudentLLMReviewRequest(BaseModel):
    reference_code: Optional[str] = Field(None, min_length=1, max_length=2000)
    exam_question: Optional[str] = Field(None, max_length=10000, json_schema_extra={"example": "Implement a Python function to sort a list using quicksort."})



class ExamRosterRequest(BaseModel):
    roll_number: str = Field(min_length=1, max_length=64)
