from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class StudentLoginRequest(BaseModel):
    roll_number: str = Field(..., description="Student Roll Number / Registration Identifier")
    name: str = Field(..., description="Full Name of the student candidate")
    password: str = Field(..., description="Authentication password")


class StudentAuthResponse(BaseModel):
    status: str = "success"
    student_id: str
    roll_number: str
    name: str
    token: str
    message: str = "Student authenticated successfully."


class StaffLoginRequest(BaseModel):
    email: Optional[str] = Field(None, description="Faculty email or username")
    username_or_email: Optional[str] = Field(None, description="Faculty username or email")
    password: str = Field(..., description="Faculty account password")
    portal: Optional[Literal["ADMIN", "STAFF"]] = None


class StaffAuthResponse(BaseModel):
    status: str = "success"
    staff_id: str
    username: Optional[str] = None
    name: str
    email: str
    role: str
    token: str
    message: str = "Staff authenticated successfully."


class CreateStaffRequest(BaseModel):
    name: str = Field(..., description="Full name of staff member")
    username: str = Field(..., description="Unique alphanumeric username")
    email: str = Field(..., description="Institutional email address")
    password: str = Field(..., description="Initial secure password")
    role: str = Field("STAFF", description="Role: STAFF or ADMIN")
    department: Optional[str] = Field(None, max_length=128)


class UpdateStaffRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class StaffPresenceHeartbeatRequest(BaseModel):
    current_session: Optional[str] = None


class StaffUserResponse(BaseModel):
    staff_id: str
    username: Optional[str] = None
    name: str
    email: str
    role: str
    department: Optional[str] = None
    is_active: bool
    is_online: bool
    last_login: Optional[str] = None
    last_seen: Optional[str] = None
    last_seen_relative: Optional[str] = None
    current_session_name: Optional[str] = None
    created_at: Optional[str] = None


class AdminDashboardResponse(BaseModel):
    total_staff: int
    active_staff: int
    inactive_staff: int
    online_staff_count: int
    currently_logged_in_staff: Optional[int] = None
    currently_online_staff: List[StaffUserResponse]
    all_staff: List[StaffUserResponse]
    staff_members: Optional[List[StaffUserResponse]] = None
    active_exam_sessions_count: int
    active_exam_sessions: Optional[int] = None
    total_students: int
    recent_staff_activity: List[Dict[str, Any]]
    recent_activity: Optional[List[Dict[str, Any]]] = None


# Aliases for backward compatibility
AuthTokenResponse = StaffAuthResponse
StudentAuthRequest = StudentLoginRequest
