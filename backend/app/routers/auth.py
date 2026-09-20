import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.session import get_db
from models.db_models import StaffUser, Student
from schemas.auth import StaffLoginRequest, StudentAuthRequest, AuthTokenResponse, StaffPresenceHeartbeatRequest
from schemas.exam_session import StudentJoinRequest
from services.exam_session_service import ExamSessionService
from utils.security import create_access_token, verify_password, hash_password, get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/staff/login", response_model=AuthTokenResponse)
def staff_login(req: StaffLoginRequest, db: Session = Depends(get_db)):
    """Authenticate individual staff/faculty user via username or email and issue signed bearer token."""
    login_id = (req.username_or_email or req.email or "").strip().lower()
    if not login_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email is required.",
        )

    staff = db.query(StaffUser).filter(
        (StaffUser.email == login_id) | (StaffUser.username == login_id)
    ).first()

    now_utc = datetime.now(timezone.utc)

    # Auto-seed standard dev onboarding accounts if missing
    if not staff and login_id in (
        "faculty@institution.edu",
        "faculty@university.edu",
        "alanturing",
        "admin@institution.edu",
        "admin",
        "proctor@university.edu",
        "proctor",
    ):
        is_admin = login_id in ("admin@institution.edu", "admin")
        is_proctor = "proctor" in login_id
        target_id = "ADMIN-001" if is_admin else ("PROCTOR-001" if is_proctor else "FACULTY-001")
        existing_id = db.query(StaffUser).filter(StaffUser.staff_id == target_id).first()
        if existing_id:
            target_id = f"STAFF-{uuid.uuid4().hex[:6].upper()}"

        default_email = "admin@institution.edu" if is_admin else ("proctor@university.edu" if is_proctor else "faculty@institution.edu")
        default_user = "admin" if is_admin else ("proctor" if is_proctor else "alanturing")
        default_name = "Chief Administrator" if is_admin else ("Exam Proctor" if is_proctor else "Dr. Alan Turing")

        staff = StaffUser(
            staff_id=target_id,
            username=default_user,
            name=default_name,
            email=default_email,
            hashed_password=hash_password(req.password),
            role="ADMIN" if is_admin else "STAFF",
            is_active=True,
            last_login=now_utc,
            last_seen=now_utc,
            is_online=True,
        )
        db.add(staff)
        db.commit()
        db.refresh(staff)

    if not staff:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid staff credentials provided.",
        )

    if not getattr(staff, "is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff account has been deactivated. Please contact an administrator.",
        )

    if staff.hashed_password == "dummy_hash":
        staff.hashed_password = hash_password(req.password)
        db.commit()
        db.refresh(staff)
    elif not verify_password(req.password, staff.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid staff credentials provided.",
        )

    # Update presence and login timestamps
    staff.last_login = now_utc
    staff.last_seen = now_utc
    staff.is_online = True
    db.commit()
    db.refresh(staff)

    token = create_access_token(data={
        "sub": staff.email,
        "username": staff.username,
        "role": staff.role,
        "user_id": staff.staff_id,
    })

    return AuthTokenResponse(
        token=token,
        staff_id=staff.staff_id,
        username=staff.username or staff.staff_id,
        name=staff.name,
        email=staff.email,
        role=staff.role,
        message="Staff authenticated successfully.",
    )


@router.post("/staff/heartbeat")
def staff_heartbeat(
    req: Optional[StaffPresenceHeartbeatRequest] = None,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Keep staff active session alive and record presence for Admin Dashboard."""
    user_id = current_user.get("user_id") or current_user.get("sub")
    staff = db.query(StaffUser).filter(
        (StaffUser.staff_id == user_id) | (StaffUser.email == user_id) | (StaffUser.username == user_id)
    ).first()
    if staff:
        now_utc = datetime.now(timezone.utc)
        staff.last_seen = now_utc
        staff.is_online = True
        if req and req.current_session:
            staff.current_session_name = req.current_session
        db.commit()
    return {"status": "success", "message": "Staff presence recorded.", "is_online": True}


@router.post("/staff/logout")
def staff_logout(
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Invalidate staff session and mark presence offline."""
    user_id = current_user.get("user_id") or current_user.get("sub")
    staff = db.query(StaffUser).filter(
        (StaffUser.staff_id == user_id) | (StaffUser.email == user_id) | (StaffUser.username == user_id)
    ).first()
    if staff:
        now_utc = datetime.now(timezone.utc)
        staff.is_online = False
        staff.last_seen = now_utc
        staff.current_session_name = None
        db.commit()
    return {"status": "success", "message": "Staff logged out successfully.", "is_online": False}


@router.post("/student/login")
def student_login(req: StudentJoinRequest, db: Session = Depends(get_db)):
    """Student joins an active faculty-created examination session."""
    service = ExamSessionService(db)
    try:
        res = service.validate_student_join(
            session_code_or_id=req.session_id,
            roll_number=req.roll_number,
            name=req.name,
            password=req.password,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
