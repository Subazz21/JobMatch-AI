from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import (
    admin,
    applications,
    ats_assistant,
    auth,
    billing,
    health,
    interviews,
    jobs,
    resumes,
)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.middleware import SecurityHeadersMiddleware
from app.db.base import Base
from app.db.models import ErrorLog
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    # Create tables automatically for zero-friction local dev; Alembic manages prod migrations.
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Production-oriented career intelligence SaaS API for Indian freshers and job seekers. "
            "Disclaimer: Match scores, heuristic ATS checks, and AI suggestions are decision-support estimates "
            "and do not guarantee interviews or employment."
        ),
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Razorpay-Signature", "X-Razorpay-Event-Id"],
    )

    @app.exception_handler(Exception)
    async def global_error_handler(request: Request, exc: Exception):
        try:
            db = SessionLocal()
            db.add(
                ErrorLog(
                    level="error",
                    path=str(request.url.path)[:250],
                    method=request.method,
                    error_type=type(exc).__name__,
                    message=str(exc)[:400],
                )
            )
            db.commit()
            db.close()
        except Exception:
            pass
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred."},
        )

    prefix = settings.api_v1_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(resumes.router, prefix=prefix)
    app.include_router(jobs.router, prefix=prefix)
    app.include_router(ats_assistant.router, prefix=prefix)
    app.include_router(interviews.router, prefix=prefix)
    app.include_router(applications.router, prefix=prefix)
    app.include_router(billing.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)

    @app.get("/")
    def root():
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": f"{prefix}/health",
        }

    return app


app = create_app()
