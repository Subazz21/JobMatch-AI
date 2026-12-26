from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import log_audit, require_admin
from app.db.models import (
    Application,
    AuditLog,
    ErrorLog,
    FeatureFlag,
    Job,
    JobSource,
    JobSyncLog,
    PaymentOrder,
    Profile,
    Resume,
    Subscription,
    SubscriptionPlan,
    UsageLog,
)
from app.db.session import get_db
from app.services.jobs.providers import get_job_provider, sync_job_source

router = APIRouter(prefix="/admin", tags=["Admin Console"])


class AdminUserUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(user|admin)$")
    is_active: bool | None = None


class AdminPlanUpdate(BaseModel):
    price_inr_paise: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    limits_json: dict | None = None


class AdminFlagUpdate(BaseModel):
    enabled: bool


@router.get("/overview")
def admin_overview(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.query(func.count(Profile.id)).scalar() or 0
    total_resumes = db.query(func.count(Resume.id)).scalar() or 0
    total_jobs = db.query(func.count(Job.id)).filter(Job.is_expired.is_(False)).scalar() or 0
    total_apps = db.query(func.count(Application.id)).scalar() or 0
    active_paid = (
        db.query(func.count(Subscription.id))
        .filter(Subscription.status == "active", Subscription.plan_code != "free")
        .scalar()
        or 0
    )
    revenue_paise = (
        db.query(func.coalesce(func.sum(PaymentOrder.amount_inr_paise), 0))
        .filter(PaymentOrder.status == "paid")
        .scalar()
        or 0
    )
    ai_requests = db.query(func.coalesce(func.sum(UsageLog.units), 0)).scalar() or 0
    est_cost_usd = float(db.query(func.coalesce(func.sum(UsageLog.estimated_cost_usd), 0.0)).scalar() or 0.0)
    error_count = db.query(func.count(ErrorLog.id)).scalar() or 0

    return {
        "metrics": {
            "total_users": total_users,
            "total_resumes_count_only": total_resumes,  # Never exposes resume contents
            "active_jobs": total_jobs,
            "total_applications_tracked": total_apps,
            "active_paid_subscriptions": active_paid,
            "test_mode_revenue_inr": round(revenue_paise / 100.0, 2),
            "total_ai_and_analysis_requests": int(ai_requests),
            "estimated_ai_cost_usd": round(est_cost_usd, 4),
            "logged_errors": error_count,
        },
        "note": "Revenue and analytics reflect local/test-mode data only. Private resume content is never exposed here.",
        "viewed_by": admin.email,
    }


@router.get("/users")
def list_users(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(Profile).order_by(Profile.created_at.desc()).limit(100).all()
    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
                "email_verified": u.email_verified,
                "onboarding_completed": u.onboarding_completed,
                "profile_completion_pct": u.profile_completion_pct,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: AdminUserUpdate,
    request: Request,
    admin: Profile = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(Profile).filter(Profile.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(target, k, v)
    db.commit()
    log_audit(db, actor_user_id=admin.id, action="admin.user_updated", resource_type="profile", resource_id=target.id, request=request, meta=data)
    return {"status": "updated", "user_id": target.id, "role": target.role, "is_active": target.is_active}


@router.get("/plans")
def admin_list_plans(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    plans = db.query(SubscriptionPlan).all()
    return {
        "plans": [
            {
                "code": p.code,
                "name": p.name,
                "price_inr_paise": p.price_inr_paise,
                "interval": p.interval,
                "is_active": p.is_active,
                "limits_json": p.limits_json or {},
            }
            for p in plans
        ]
    }


@router.patch("/plans/{plan_code}")
def admin_update_plan(
    plan_code: str,
    payload: AdminPlanUpdate,
    request: Request,
    admin: Profile = Depends(require_admin),
    db: Session = Depends(get_db),
):
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == plan_code).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(plan, k, v)
    db.commit()
    log_audit(db, actor_user_id=admin.id, action="admin.plan_updated", resource_type="plan", resource_id=plan_code, request=request, meta=data)
    return {"status": "updated", "plan_code": plan_code}


@router.get("/job-sources")
def list_job_sources(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    sources = db.query(JobSource).all()
    logs = db.query(JobSyncLog).order_by(JobSyncLog.started_at.desc()).limit(20).all()
    return {
        "sources": [
            {
                "id": s.id,
                "provider_key": s.provider_key,
                "display_name": s.display_name,
                "is_active": s.is_active,
                "is_demo": s.is_demo,
                "last_synced_at": s.last_synced_at.isoformat() if s.last_synced_at else None,
            }
            for s in sources
        ],
        "sync_logs": [
            {
                "id": lg.id,
                "provider_key": lg.provider_key,
                "status": lg.status,
                "fetched_count": lg.fetched_count,
                "added_count": lg.added_count,
                "updated_count": lg.updated_count,
                "skipped_duplicates": lg.skipped_duplicates,
                "expired_count": lg.expired_count,
                "error_message": lg.error_message,
                "started_at": lg.started_at.isoformat(),
            }
            for lg in logs
        ],
    }


@router.post("/job-sources/{provider_key}/sync")
def trigger_job_sync(
    provider_key: str,
    request: Request,
    admin: Profile = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if provider_key not in ("demo", "remotive", "adzuna"):
        raise HTTPException(status_code=400, detail="Unsupported job provider key.")
    provider = get_job_provider(provider_key)
    sync_log = sync_job_source(db, provider)
    log_audit(db, actor_user_id=admin.id, action="admin.job_sync_triggered", resource_type="job_source", resource_id=provider_key, request=request, meta={"status": sync_log.status})
    return {
        "status": sync_log.status,
        "added": sync_log.added_count,
        "updated": sync_log.updated_count,
        "skipped_duplicates": sync_log.skipped_duplicates,
        "expired": sync_log.expired_count,
        "error": sync_log.error_message,
    }


@router.get("/flags")
def list_flags(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    flags = db.query(FeatureFlag).all()
    return {"flags": [{"key": f.key, "description": f.description, "enabled": f.enabled} for f in flags]}


@router.patch("/flags/{flag_key}")
def update_flag(
    flag_key: str,
    payload: AdminFlagUpdate,
    request: Request,
    admin: Profile = Depends(require_admin),
    db: Session = Depends(get_db),
):
    flag = db.query(FeatureFlag).filter(FeatureFlag.key == flag_key).first()
    if not flag:
        raise HTTPException(status_code=404, detail="Feature flag not found.")
    flag.enabled = payload.enabled
    db.commit()
    log_audit(db, actor_user_id=admin.id, action="admin.flag_toggled", resource_type="feature_flag", resource_id=flag_key, request=request, meta={"enabled": payload.enabled})
    return {"key": flag.key, "enabled": flag.enabled}


@router.get("/audit-logs")
def list_audit_logs(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()
    return {
        "logs": [
            {
                "id": lg.id,
                "actor_user_id": lg.actor_user_id,
                "action": lg.action,
                "resource_type": lg.resource_type,
                "resource_id": lg.resource_id,
                "meta": lg.meta_json or {},
                "created_at": lg.created_at.isoformat(),
            }
            for lg in logs
        ]
    }


@router.get("/errors")
def list_error_logs(admin: Profile = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(ErrorLog).order_by(ErrorLog.created_at.desc()).limit(50).all()
    return {
        "errors": [
            {
                "id": e.id,
                "level": e.level,
                "path": e.path,
                "method": e.method,
                "error_type": e.error_type,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
            }
            for e in rows
        ]
    }
