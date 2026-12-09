import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, select

from db.session import get_db
from models.db_models import StaffUser, ExamSessionDB, Student, AuditLogDB
from schemas.auth import (
    CreateStaffRequest,
    UpdateStaffRequest,
    StaffUserResponse,
    AdminDashboardResponse,
)
from utils.security import require_admin, hash_password

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Administrator Management"])

ONLINE_TIMEOUT_SECONDS = 300  # 5 minutes threshold for presence


def _format_relative_time(dt: Optional[datetime]) -> str:
    """Format datetime into human-friendly relative time string."""
    if not dt:
        return "Never"
    now = datetime.now(timezone.utc)
    if not dt.tzinfo:
        dt = dt.replace(tzinfo=timezone.utc)
    diff = int((now - dt).total_seconds())
    if diff < 10:
        return "Just now"
    elif diff < 60:
        return f"{diff}s ago"
    elif diff < 3600:
        return f"{diff // 60}m ago"
    elif diff < 86400:
        return f"{diff // 3600}h ago"
    else:
        return dt.strftime("%d-%b %I:%M %p")


def _to_staff_response(staff: StaffUser) -> StaffUserResponse:
    now = datetime.now(timezone.utc)
    is_online = False
    last_seen_dt = staff.last_seen
    if last_seen_dt and staff.is_online:
        if not last_seen_dt.tzinfo:
            last_seen_dt = last_seen_dt.replace(tzinfo=timezone.utc)
        if (now - last_seen_dt).total_seconds() < ONLINE_TIMEOUT_SECONDS:
            is_online = True

    return StaffUserResponse(
        staff_id=staff.staff_id,
        username=staff.username or staff.staff_id,
        name=staff.name,
        email=staff.email,
        role=staff.role,
        department=staff.department,
        is_active=bool(getattr(staff, "is_active", True)),
        is_online=is_online,
        last_login=staff.last_login.isoformat() if staff.last_login else None,
        last_seen=staff.last_seen.isoformat() if staff.last_seen else None,
        last_seen_relative=_format_relative_time(staff.last_seen),
        current_session_name=staff.current_session_name,
        created_at=staff.created_at.isoformat() if staff.created_at else None,
    )


@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_admin_dashboard(
    db: Session = Depends(get_db),
    admin_user: Dict[str, Any] = Depends(require_admin),
):
    """Retrieve institution-scoped administrative statistics, real-time staff presence, and activity telemetry."""
    all_staff_records = db.query(StaffUser).filter(StaffUser.institution_id == admin_user["institution_id"]).order_by(StaffUser.created_at.desc()).all()
    all_staff_responses = [_to_staff_response(s) for s in all_staff_records]

    total_staff = len(all_staff_responses)
    active_staff = sum(1 for s in all_staff_responses if s.is_active)
    inactive_staff = total_staff - active_staff
    currently_online_staff = [s for s in all_staff_responses if s.is_online]
    online_count = len(currently_online_staff)

    # Active exam sessions count
    now = datetime.now(timezone.utc)
    active_sessions_count = db.query(ExamSessionDB).filter(
        ExamSessionDB.institution_id == admin_user["institution_id"],
        ExamSessionDB.status.notin_(("ENDED", "CANCELLED")),
        ExamSessionDB.start_time <= now,
        ExamSessionDB.end_time > now,
    ).count()

    # Total students
    total_students = db.query(Student).filter(Student.institution_id == admin_user["institution_id"]).count()

    # Recent staff activity logs
    recent_logs = db.query(AuditLogDB).join(StaffUser, StaffUser.staff_id == AuditLogDB.actor_id).filter(
        StaffUser.institution_id == admin_user["institution_id"],
        AuditLogDB.actor_role.in_(["STAFF", "FACULTY", "ADMIN"])
    ).order_by(AuditLogDB.timestamp.desc()).limit(20).all()

    staff_names = {staff.staff_id: staff.name for staff in all_staff_records}
    formatted_activity = []
    for log in recent_logs:
        actor_name = staff_names.get(log.actor_id, log.actor_id)
        formatted_activity.append({
            "log_id": log.log_id,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "relative_time": _format_relative_time(log.timestamp),
            "actor_id": log.actor_id,
            "actor_name": actor_name,
            "actor_role": log.actor_role,
            "action": log.action,
            "session_id": log.exam_session_id,
            "details": log.details or {},
        })

    return AdminDashboardResponse(
        total_staff=total_staff,
        active_staff=active_staff,
        inactive_staff=inactive_staff,
        online_staff_count=online_count,
        currently_logged_in_staff=online_count,
        currently_online_staff=currently_online_staff,
        all_staff=all_staff_responses,
        staff_members=all_staff_responses,
        active_exam_sessions_count=active_sessions_count,
        active_exam_sessions=active_sessions_count,
        total_students=total_students,
        recent_staff_activity=formatted_activity,
        recent_activity=formatted_activity,
    )


@router.post("/staff", response_model=StaffUserResponse, status_code=status.HTTP_201_CREATED)
def create_staff_user(
    req: CreateStaffRequest,
    db: Session = Depends(get_db),
    admin_user: Dict[str, Any] = Depends(require_admin),
):
    """Administrator endpoint to provision a new individual staff or admin account."""
    username = req.username.strip().lower()
    email = req.email.strip().lower()

    if db.query(StaffUser).filter(StaffUser.username == username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{username}' is already taken.",
        )

    if db.query(StaffUser).filter(StaffUser.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email address '{email}' is already registered.",
        )

    staff_id = f"STAFF-{uuid.uuid4().hex[:8].upper()}"
    new_staff = StaffUser(
        staff_id=staff_id,
        institution_id=admin_user["institution_id"],
        username=username,
        name=req.name.strip(),
        email=email,
        department=(req.department or "").strip() or None,
        hashed_password=hash_password(req.password),
        role=req.role.upper() if req.role.upper() in ("ADMIN", "STAFF") else "STAFF",
        is_active=True,
        is_online=False,
    )
    db.add(new_staff)
    db.commit()
    db.refresh(new_staff)

    # Log audit entry
    log_entry = AuditLogDB(
        log_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        actor_id=admin_user.get("user_id", "ADMIN"),
        actor_role="ADMIN",
        action="STAFF_ACCOUNT_CREATED",
        details={"created_staff_id": staff_id, "username": username, "role": new_staff.role},
    )
    db.add(log_entry)
    db.commit()

    return _to_staff_response(new_staff)


@router.get("/staff", response_model=List[StaffUserResponse])
def list_all_staff(
    db: Session = Depends(get_db),
    admin_user: Dict[str, Any] = Depends(require_admin),
):
    """List all staff accounts in the system with their status and presence."""
    staff_records = db.query(StaffUser).filter(StaffUser.institution_id == admin_user["institution_id"]).order_by(StaffUser.created_at.desc()).all()
    return [_to_staff_response(s) for s in staff_records]


@router.put("/staff/{staff_id}", response_model=StaffUserResponse)
def update_staff_account(
    staff_id: str,
    req: UpdateStaffRequest,
    db: Session = Depends(get_db),
    admin_user: Dict[str, Any] = Depends(require_admin),
):
    """Administrator updates staff profile, toggles active/inactive state, or changes roles."""
    staff = db.query(StaffUser).filter(StaffUser.staff_id == staff_id,
                                        StaffUser.institution_id == admin_user["institution_id"]).first()
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Staff user '{staff_id}' not found.")

    if req.name:
        staff.name = req.name.strip()
    if req.email:
        staff.email = req.email.strip().lower()
    if req.role and req.role.upper() in ("ADMIN", "STAFF"):
        staff.role = req.role.upper()
    if req.is_active is not None:
        staff.is_active = req.is_active
    if req.password or req.is_active is False or req.role:
        staff.is_online = False
        staff.last_login = None
    if req.password:
        staff.hashed_password = hash_password(req.password)

    db.commit()
    db.refresh(staff)

    # Log audit entry
    log_entry = AuditLogDB(
        log_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        actor_id=admin_user.get("user_id", "ADMIN"),
        actor_role="ADMIN",
        action="STAFF_ACCOUNT_UPDATED",
        details={"target_staff_id": staff_id, "is_active": staff.is_active, "role": staff.role},
    )
    db.add(log_entry)
    db.commit()

    return _to_staff_response(staff)
