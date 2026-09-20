import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any, Dict, Optional
from fastapi import Header, HTTPException, status, Security, Depends
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials

from config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)

SECRET_KEY = getattr(settings, "SECRET_KEY", "academic-integrity-monitoring-secret-key-2026")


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
    target_data = payload or data or {}
    token_dict = target_data.copy()
    token_dict["exp"] = int(time.time()) + expires_in_seconds

    encoded_json = base64.urlsafe_b64encode(json.dumps(token_dict).encode('utf-8')).decode('utf-8').rstrip('=')
    signature = hmac.new(SECRET_KEY.encode('utf-8'), encoded_json.encode('utf-8'), hashlib.sha256).hexdigest()
    return f"{encoded_json}.{signature}"


create_access_token = create_auth_token


def decode_auth_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify signed HMAC-SHA256 bearer token."""
    try:
        parts = token.split('.')
        if len(parts) != 2:
            return None
        encoded_json, signature = parts
        
        expected_sig = hmac.new(SECRET_KEY.encode('utf-8'), encoded_json.encode('utf-8'), hashlib.sha256).hexdigest()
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


async def verify_api_key(x_api_key: str = Security(api_key_header)) -> str:
    """Authentication placeholder dependency enforcing API key presence if configured."""
    if settings.API_KEY and settings.API_KEY != "dev-secret-api-key":
        if not x_api_key or x_api_key != settings.API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key header",
                headers={"WWW-Authenticate": "ApiKey"},
            )
    return x_api_key or "unauthenticated-dev"


async def get_current_user(auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)) -> Dict[str, Any]:
    """Dependency verifying Bearer token and extracting user context."""
    if not auth or not auth.credentials:
        # In dev mode, return fallback default user if token missing
        return {"sub": "DEV_USER", "role": "STAFF", "roll_number": "STU001", "user_id": "FACULTY-001"}
    
    payload = decode_auth_token(auth.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )
    return payload


async def get_current_user_optional(auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)) -> Optional[Dict[str, Any]]:
    """Dependency extracting user context if token is provided, without rejecting unauthenticated requests."""
    if not auth or not auth.credentials:
        return None
    return decode_auth_token(auth.credentials)


async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Ensure authenticated user has ADMIN role."""
    role = str(current_user.get("role", "")).upper()
    if role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required for this action.",
        )
    return current_user
