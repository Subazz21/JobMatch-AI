from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import FeatureFlag, JobSource, Profile, SubscriptionPlan
from app.services.jobs.providers import DemoJobProvider, sync_job_source

DEFAULT_PLANS = [
    {
        "code": "free",
        "name": "Free",
        "description": "Essential tools for Indian freshers to audit resumes and explore matched roles.",
        "price_inr_paise": 0,
        "interval": "none",
        "limits_json": {
            "resume_analysis": 3,
            "ats_check": 3,
            "ai_chat": 10,
            "interview": 2,
            "optimize": 2,
            "recommendations": 10,
        },
        "features_json": [
            "Resume PDF/DOCX parsing & editable profile",
            "3 heuristic ATS checks / month",
            "10 AI career assistant messages / month",
            "Up to 10 personalized match breakdowns",
            "Basic application tracker (Kanban & list)",
            "JSON data export & account deletion",
        ],
    },
    {
        "code": "pro_monthly",
        "name": "Pro Monthly",
        "description": "Built for active placement season and off-campus sprints.",
        "price_inr_paise": 19900,
        "interval": "month",
        "limits_json": {
            "resume_analysis": 50,
            "ats_check": 50,
            "ai_chat": 200,
            "interview": 25,
            "optimize": 40,
            "recommendations": 200,
        },
        "features_json": [
            "50 heuristic ATS checks & skill gap roadmaps / month",
            "200 AI career assistant messages / month",
            "40 grounded bullet rewrite sessions / month",
            "25 tailored interview prep & evaluation sessions / month",
            "Enhanced personalized job matching",
            "Razorpay test-mode checkout & verified invoices",
        ],
    },
    {
        "code": "pro_annual",
        "name": "Pro Annual",
        "description": "Best value across a full campus or career transition year (₹125/mo effective).",
        "price_inr_paise": 149900,
        "interval": "year",
        "limits_json": {
            "resume_analysis": 100,
            "ats_check": 100,
            "ai_chat": 500,
            "interview": 60,
            "optimize": 100,
            "recommendations": 500,
        },
        "features_json": [
            "Everything in Pro Monthly",
            "Save ~37% compared to monthly billing",
            "Highest AI & interview evaluation quotas",
            "Priority support channel",
            "Cancel anytime with full data export",
        ],
    },
]

DEFAULT_FLAGS = [
    ("ai_career_assistant", "Enable AI career assistant chat endpoint", True),
    ("external_job_sync", "Allow syncing non-demo legitimate job providers", False),
    ("razorpay_checkout", "Enable test-mode checkout flows", True),
    ("docx_upload", "Allow DOCX resume uploads alongside PDF", True),
]


def seed_database(db: Session) -> None:
    settings = get_settings()

    # 1. Subscription plans (update prices only on initial insert to preserve admin edits)
    for item in DEFAULT_PLANS:
        existing = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == item["code"]).first()
        if not existing:
            db.add(SubscriptionPlan(**item, is_active=True))

    # 2. Feature flags
    for key, desc, enabled in DEFAULT_FLAGS:
        if not db.query(FeatureFlag).filter(FeatureFlag.key == key).first():
            db.add(FeatureFlag(key=key, description=desc, enabled=enabled))

    # 3. Default demo job source + synthetic listings (clearly marked is_demo=True)
    demo_source = db.query(JobSource).filter(JobSource.provider_key == "demo").first()
    if not demo_source:
        demo_source = JobSource(
            provider_key="demo",
            display_name="Synthetic Demo Data (Fictional Employers)",
            is_active=True,
            is_demo=True,
            sync_interval_minutes=1440,
        )
        db.add(demo_source)
        db.commit()
        sync_job_source(db, DemoJobProvider())

    # Optional dev-only admin account (never seeded in production!)
    if settings.app_env in ("development", "testing") and settings.seed_demo_admin_email:
        admin_email = settings.seed_demo_admin_email.lower().strip()
        if not db.query(Profile).filter(Profile.email == admin_email).first():
            db.add(
                Profile(
                    email=admin_email,
                    password_hash=hash_password(settings.seed_demo_admin_password),
                    full_name="Platform Admin (Dev)",
                    role="admin",
                    email_verified=True,
                    onboarding_completed=True,
                    profile_completion_pct=100,
                    data_processing_consent=True,
                )
            )
            db.commit()

    db.commit()
