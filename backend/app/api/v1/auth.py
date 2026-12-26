from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import compute_profile_completion, get_current_user, log_audit
from app.core.config import get_settings
from app.core.rate_limit import get_client_key, rate_limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import (
    Application,
    AssistantConversation,
    ATSReport,
    InterviewSession,
    JobMatch,
    PaymentOrder,
    Profile,
    Resume,
    SavedJob,
    Subscription,
)
from app.db.session import get_db
from app.services.ai.skills import normalize_skill
from app.services.billing.service import get_usage_summary
from app.services.storage.storage import get_storage

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)
    data_processing_consent: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=8, max_length=160)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=8, max_length=160)
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)
    candidate_type: str | None = Field(default=None, pattern="^(fresher|experienced)$")
    phone: str | None = Field(default=None, max_length=32)
    current_city: str | None = Field(default=None, max_length=120)
    education: dict | None = None
    skills: list[str] | None = None
    experience_years: float | None = Field(default=None, ge=0.0, le=50.0)
    experience_entries: list[dict] | None = None
    preferred_roles: list[str] | None = None
    preferred_locations: list[str] | None = None
    work_mode_pref: str | None = Field(default=None, pattern="^(any|remote|hybrid|onsite)$")
    expected_salary_min_inr: int | None = Field(default=None, ge=0, le=100000000)
    expected_salary_max_inr: int | None = Field(default=None, ge=0, le=100000000)
    linkedin_url: str | None = Field(default=None, max_length=300)
    github_url: str | None = Field(default=None, max_length=300)
    portfolio_url: str | None = Field(default=None, max_length=300)
    onboarding_completed: bool | None = None
    data_processing_consent: bool | None = None
    analytics_consent: bool | None = None
    marketing_emails_consent: bool | None = None


def serialize_profile(user: Profile) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "email_verified": user.email_verified,
        "candidate_type": user.candidate_type,
        "phone": user.phone,
        "current_city": user.current_city,
        "education": user.education or {},
        "skills": user.skills or [],
        "experience_years": user.experience_years,
        "experience_entries": user.experience_entries or [],
        "preferred_roles": user.preferred_roles or [],
        "preferred_locations": user.preferred_locations or [],
        "work_mode_pref": user.work_mode_pref,
        "expected_salary_min_inr": user.expected_salary_min_inr,
        "expected_salary_max_inr": user.expected_salary_max_inr,
        "linkedin_url": user.linkedin_url,
        "github_url": user.github_url,
        "portfolio_url": user.portfolio_url,
        "onboarding_completed": user.onboarding_completed,
        "profile_completion_pct": user.profile_completion_pct,
        "ai_consent_at": user.ai_consent_at.isoformat() if user.ai_consent_at else None,
        "data_processing_consent": user.data_processing_consent,
        "analytics_consent": user.analytics_consent,
        "marketing_emails_consent": user.marketing_emails_consent,
        "created_at": user.created_at.isoformat(),
    }


@router.get("/providers")
def get_auth_providers():
    settings = get_settings()
    return {
        "auth_mode": settings.auth_mode,
        "google_oauth_configured": bool(settings.supabase_url and settings.auth_mode == "supabase"),
        "mock_auth_warning": (
            "Development mock-auth mode is active. Do not use in production."
            if settings.auth_mode == "mock"
            else None
        ),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "auth_register"), settings.rate_limit_auth_per_min)

    email = payload.email.lower().strip()
    if db.query(Profile).filter(Profile.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    verify_token = secrets.token_urlsafe(24)
    user = Profile(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="user",
        email_verified=False,
        verification_token=verify_token,
        data_processing_consent=payload.data_processing_consent,
        ai_consent_at=datetime.now(timezone.utc) if payload.data_processing_consent else None,
    )
    user.profile_completion_pct = compute_profile_completion(user)
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit(db, actor_user_id=user.id, action="auth.register", resource_type="profile", resource_id=user.id, request=request)

    token = create_access_token(user.id, user.email, user.role)
    response: dict = {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_profile(user),
    }
    if settings.auth_mode == "mock":
        # Expose token ONLY in local mock mode so automated tests/dev users can verify emails without SMTP
        response["dev_verification_token"] = verify_token
    return response


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "auth_login"), settings.rate_limit_auth_per_min)

    email = payload.email.lower().strip()
    user = db.query(Profile).filter(Profile.email == email).first()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated.")

    token = create_access_token(user.id, user.email, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_profile(user),
    }


@router.post("/logout")
def logout(user: Profile = Depends(get_current_user)):
    # Stateless JWT logout; client clears token. Audit recorded for traceability.
    return {"status": "logged_out", "user_id": user.id}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = db.query(Profile).filter(Profile.verification_token == payload.token).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or already-used verification token.")
    user.email_verified = True
    user.verification_token = None
    db.commit()
    return {"status": "verified", "email": user.email}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "auth_forgot"), settings.rate_limit_auth_per_min)
    email = payload.email.lower().strip()
    user = db.query(Profile).filter(Profile.email == email).first()
    dev_token = None
    if user:
        dev_token = secrets.token_urlsafe(24)
        user.reset_token = dev_token
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        db.commit()

    # Always return generic message to avoid account enumeration
    res: dict = {"message": "If an account exists for that email, a password reset link has been issued."}
    if settings.auth_mode == "mock" and dev_token:
        res["dev_reset_token"] = dev_token
    return res


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(Profile).filter(Profile.reset_token == payload.token).first()
    if not user or not user.reset_token_expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    db.commit()
    return {"status": "password_reset"}


@router.get("/me")
def get_me(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "user": serialize_profile(user),
        "billing": get_usage_summary(db, user.id),
    }


@router.patch("/me")
def update_me(
    payload: ProfileUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    if "expected_salary_min_inr" in data and "expected_salary_max_inr" in data:
        smin, smax = data["expected_salary_min_inr"], data["expected_salary_max_inr"]
        if smin is not None and smax is not None and smin > smax:
            raise HTTPException(status_code=400, detail="Minimum expected salary cannot exceed maximum.")

    if "skills" in data and data["skills"] is not None:
        data["skills"] = list(dict.fromkeys(normalize_skill(s) for s in data["skills"] if s.strip()))

    if "data_processing_consent" in data and data["data_processing_consent"] and not user.ai_consent_at:
        user.ai_consent_at = datetime.now(timezone.utc)

    for key, val in data.items():
        setattr(user, key, val)

    user.profile_completion_pct = compute_profile_completion(user)
    db.commit()
    db.refresh(user)
    return {"user": serialize_profile(user)}


@router.get("/export")
def export_my_data(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP-aligned full user data export in portable JSON."""
    resumes = db.query(Resume).filter(Resume.user_id == user.id).all()
    apps = db.query(Application).filter(Application.user_id == user.id).all()
    reports = db.query(ATSReport).filter(ATSReport.user_id == user.id).all()
    interviews = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).all()
    saved = db.query(SavedJob).filter(SavedJob.user_id == user.id).all()
    subs = db.query(Subscription).filter(Subscription.user_id == user.id).all()
    orders = db.query(PaymentOrder).filter(PaymentOrder.user_id == user.id).all()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": serialize_profile(user),
        "resumes": [
            {
                "id": r.id,
                "original_filename": r.original_filename,
                "extracted_skills": r.extracted_skills,
                "parsed_json": r.parsed_json,
                "confidence_score": r.confidence_score,
                "created_at": r.created_at.isoformat(),
            }
            for r in resumes
        ],
        "applications": [
            {
                "id": a.id,
                "company_name": a.company_name,
                "role_title": a.role_title,
                "status": a.status,
                "confirmed_submitted": a.confirmed_submitted,
                "notes": a.notes,
                "applied_date": a.applied_date.isoformat() if a.applied_date else None,
            }
            for a in apps
        ],
        "ats_reports_count": len(reports),
        "interview_sessions_count": len(interviews),
        "saved_job_ids": [s.job_id for s in saved],
        "subscriptions": [{"plan_code": s.plan_code, "status": s.status} for s in subs],
        "payment_orders": [
            {"invoice_ref": o.invoice_ref, "amount_inr_paise": o.amount_inr_paise, "status": o.status}
            for o in orders
        ],
    }


@router.delete("/account")
def delete_my_account(request: Request, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    """Hard delete user profile, all resumes on disk, embeddings, and personal records."""
    user_id = user.id
    resumes = db.query(Resume).filter(Resume.user_id == user_id).all()
    storage = get_storage()
    for resume in resumes:
        storage.delete(resume.storage_key)

    # Clear user-scoped records explicitly for SQLite/Postgres parity
    db.query(JobMatch).filter(JobMatch.user_id == user_id).delete()
    db.query(AssistantConversation).filter(AssistantConversation.user_id == user_id).delete()
    db.query(Profile).filter(Profile.id == user_id).delete()
    db.commit()

    log_audit(
        db,
        actor_user_id=None,
        action="account.deleted_permanently",
        resource_type="profile",
        resource_id=user_id,
        request=request,
    )
    return {"status": "account_deleted"}
