from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, hash_ip
from app.db.models import AuditLog, Profile
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def compute_profile_completion(profile: Profile) -> int:
    checks = [
        bool((profile.full_name or "").strip()),
        bool((profile.current_city or "").strip()),
        bool(profile.education and profile.education.get("degree")),
        bool(profile.skills and len(profile.skills) >= 2),
        bool(profile.preferred_roles and len(profile.preferred_roles) >= 1),
        bool(profile.preferred_locations and len(profile.preferred_locations) >= 1),
        bool(profile.expected_salary_min_inr is not None or profile.expected_salary_max_inr is not None),
        bool(profile.data_processing_consent),
    ]
    return int(round((sum(1 for c in checks if c) / len(checks)) * 100))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload.")

    user = db.query(Profile).filter(Profile.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account unavailable.")
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile | None:
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        if not user_id:
            return None
        user = db.query(Profile).filter(Profile.id == user_id, Profile.is_active.is_(True)).first()
        return user
    except Exception:
        return None


def require_admin(user: Profile = Depends(get_current_user)) -> Profile:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return user


def log_audit(
    db: Session,
    *,
    actor_user_id: str | None,
    action: str,
    resource_type: str = "",
    resource_id: str = "",
    request: Request | None = None,
    meta: dict | None = None,
) -> None:
    ip = request.client.host if (request and request.client) else None
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_hash=hash_ip(ip),
            meta_json=meta or {},
        )
    )
    db.commit()
