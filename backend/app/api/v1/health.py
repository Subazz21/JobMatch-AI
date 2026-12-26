from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db

router = APIRouter(tags=["System Health"])


@router.get("/health")
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    settings = get_settings()
    return {
        "status": "ready",
        "database": "connected",
        "providers": {
            "auth": settings.auth_mode,
            "ai": settings.ai_provider,
            "embeddings": settings.embedding_provider,
            "jobs": settings.job_provider,
            "billing": settings.billing_mode,
        },
        "scoring_weights": settings.scoring_weights,
    }
