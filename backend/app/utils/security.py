import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Dict, Optional
from fastapi import HTTPException, Depends
from datetime import timezone
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, select
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from config import settings

bearer_scheme = HTTPBearer(auto_error=False)

from db.session import get_db
from models.db_models import ExamSessionDB, StaffUser, StudentExamSessionDB, Lab, LabAssignment, LEGACY_INSTITUTION
from repositories.exam_session_repository import ExamSessionRepository


def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256 with random 16-byte salt."""
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"pbkdf2:sha256:100000${salt.hex()}${key.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify raw password against PBKDF2-HMAC-SHA256 hash string."""
    try:
        parts = hashed.split('$')
        if len(parts) != 3 or not parts[0].startswith("pbkdf2:sha256"):
            return False
        salt = bytes.fromhex(parts[1])
        key = bytes.fromhex(parts[2])
        computed_key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return hmac.compare_digest(key, computed_key)
    except Exception:
        return False


def create_auth_token(
    payload: Optional[Dict[str, Any]] = None,
    data: Optional[Dict[str, Any]] = None,
    expires_in_seconds: int = 86400,
) -> str:
    """Create signed HMAC-SHA256 bearer token with payload/data and expiration."""
    if len(settings.SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY must contain at least 32 characters")
    target_data = payload or data or {}
    token_dict = target_data.copy()
    token_dict["exp"] = int(time.time()) + expires_in_seconds

    encoded_json = base64.urlsafe_b64encode(json.dumps(token_dict).encode('utf-8')).decode('utf-8').rstrip('=')
    signature = hmac.new(settings.SECRET_KEY.encode('utf-8'), encoded_json.encode('utf-8'), hashlib.sha256).hexdigest()
    return f"{encoded_json}.{signature}"


create_access_token = create_auth_token


def decode_auth_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify signed HMAC-SHA256 bearer token."""
    if len(settings.SECRET_KEY) < 32:
        return None
    try:
        parts = token.split('.')
        if len(parts) != 2:
            return None
        encoded_json, signature = parts
        
        expected_sig = hmac.new(settings.SECRET_KEY.encode('utf-8'), encoded_json.encode('utf-8'), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            return None
            
        padding = '=' * (4 - (len(encoded_json) % 4))
        decoded_bytes = base64.urlsafe_b64decode(encoded_json + padding)
        payload = json.loads(decoded_bytes.decode('utf-8'))
        
        if payload.get("exp", 0) < time.time():
            return None
            
        return payload
    except Exception:
        return None


def authentication_required():
    return HTTPException(status_code=401, detail="Valid credentials required",
                         headers={"WWW-Authenticate": "Bearer"})


def staff_session_marker(staff: StaffUser) -> str:
    value = staff.last_login
    if value is None:
        return ""
    return value.replace(tzinfo=timezone.utc).isoformat() if value.tzinfo is None else value.astimezone(timezone.utc).isoformat()


def authenticate_staff(token: str, db: Session) -> Dict[str, Any]:
    claims = decode_auth_token(token)
    if not claims or claims.get("kind") != "staff":
        raise authentication_required()
    staff = db.get(StaffUser, claims.get("user_id"))
    if not staff or not staff.is_active or not staff.is_online or staff.role not in {"STAFF", "ADMIN"}:
        raise authentication_required()
    if not staff.last_login or claims.get("login") != staff_session_marker(staff):
        raise authentication_required()
    return {**claims, "role": staff.role, "institution_id": staff.institution_id, "name": staff.name, "email": staff.email}


def get_current_user(auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
                     db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not auth:
        raise authentication_required()
    return authenticate_staff(auth.credentials, db)


def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if current_user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Administrative privileges required")
    return current_user


def require_legacy_admin(user: dict = Depends(require_admin)):
    if user["institution_id"] != LEGACY_INSTITUTION:
        raise HTTPException(status_code=404, detail="Legacy archive is unavailable")
    return user


def visible_labs(user: dict):
    scope = Lab.institution_id == user["institution_id"]
    if user["role"] == "ADMIN":
        return scope
    return and_(scope, Lab.lab_id.in_(select(LabAssignment.lab_id).where(
        LabAssignment.staff_id == user["user_id"],
    )))


def visible_exams(user: dict):
    scope = ExamSessionDB.institution_id == user["institution_id"]
    if user["role"] == "ADMIN":
        return scope
    return and_(scope, or_(
        ExamSessionDB.lab_id.in_(select(Lab.lab_id).where(visible_labs(user))),
        and_(ExamSessionDB.lab_id.is_(None), ExamSessionDB.created_by_faculty_id == user["user_id"]),
    ))


def can_access_exam(user: dict, exam: ExamSessionDB, db: Session) -> bool:
    return db.scalar(select(ExamSessionDB.session_id).where(
        ExamSessionDB.session_id == exam.session_id, visible_exams(user),
    )) is not None


def require_exam_access(session_id: str, db: Session = Depends(get_db),
                        user: dict = Depends(get_current_user)) -> ExamSessionDB:
    exam = ExamSessionRepository(db).get_by_code_or_id(session_id)
    if exam is None or not can_access_exam(user, exam, db):
        raise HTTPException(status_code=404, detail="Exam session not found")
    return exam


def require_participation(auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
                          db: Session = Depends(get_db)) -> StudentExamSessionDB:
    claims = decode_auth_token(auth.credentials) if auth else None
    if not claims or claims.get("kind") != "participation":
        raise authentication_required()
    participation = db.get(StudentExamSessionDB, claims.get("sub"))
    if participation is None or participation.exam_session.institution_id != participation.student.institution_id:
        raise authentication_required()
    return participation


def require_capture_upload(auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
                           db: Session = Depends(get_db)):
    claims = decode_auth_token(auth.credentials) if auth else None
    if not claims or claims.get("kind") != "capture_upload" or claims.get("source") not in {"desktop", "browser"}:
        raise authentication_required()
    part = db.get(StudentExamSessionDB, claims.get("sub"))
    if part is None or part.exam_session.institution_id != part.student.institution_id:
        raise authentication_required()
    return part, claims["source"]
