from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment configuration for JobMatch AI."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Runtime
    app_env: Literal["development", "testing", "staging", "production"] = "development"
    app_name: str = "JobMatch AI API"
    app_version: str = "1.0.0"
    debug: bool = True
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:3000"

    # Provider switches
    auth_mode: Literal["mock", "supabase"] = "mock"
    ai_provider: Literal["mock", "local", "openai", "gemini", "anthropic", "custom"] = "mock"
    embedding_provider: Literal["mock", "sentence_transformers"] = "mock"
    resume_parser_mode: Literal["auto", "pypdf", "pymupdf", "mock"] = "auto"
    job_provider: Literal["demo", "remotive", "adzuna"] = "demo"
    storage_provider: Literal["local", "supabase"] = "local"
    billing_mode: Literal["mock", "razorpay_test"] = "mock"

    # Security & CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    jwt_secret_key: str = Field(
        default="dev-only-change-me-to-at-least-32-random-bytes-123456",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Database (SQLite for zero-Docker local dev; PostgreSQL + pgvector in prod)
    database_url: str = "sqlite:///./jobmatch_dev.db"

    # Supabase (backend only)
    supabase_url: str = ""
    supabase_jwt_secret: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "resumes"

    # Uploads
    local_upload_dir: str = "./storage/resumes"
    max_upload_size_mb: int = 5

    # LLM API (backend only)
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 25.0

    # Configurable hybrid match scoring weights (must sum to 1.0)
    weight_semantic: float = 0.30
    weight_skills: float = 0.35
    weight_experience: float = 0.15
    weight_education: float = 0.10
    weight_location: float = 0.10
    scoring_version: str = "v2.0-hybrid"

    # Legitimate external job providers (optional)
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "in"

    # Razorpay test mode (backend only)
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    pro_monthly_price_inr_paise: int = 19900   # ₹199 / month
    pro_annual_price_inr_paise: int = 149900   # ₹1,499 / year

    # Rate limits (requests per minute)
    rate_limit_default_per_min: int = 180
    rate_limit_auth_per_min: int = 30
    rate_limit_ai_per_min: int = 20
    rate_limit_upload_per_min: int = 12

    # Retention policy (days)
    data_retention_days: int = 365

    # Optional dev-only demo admin seed
    seed_demo_admin_email: str = "admin@jobmatch-dev.com"
    seed_demo_admin_password: str = "ChangeMeAdmin!2026"

    @field_validator("max_upload_size_mb")
    @classmethod
    def validate_upload_size(cls, value: int) -> int:
        if not 1 <= value <= 20:
            raise ValueError("max_upload_size_mb must be between 1 and 20")
        return value

    @model_validator(mode="after")
    def validate_weights_and_prod_safety(self) -> "Settings":
        total = (
            self.weight_semantic
            + self.weight_skills
            + self.weight_experience
            + self.weight_education
            + self.weight_location
        )
        if abs(total - 1.0) > 0.01:
            raise ValueError(
                f"Match scoring weights must sum to 1.0 (got {total:.4f})"
            )

        if self.app_env == "production":
            if self.auth_mode == "mock":
                raise ValueError("AUTH_MODE=mock is forbidden in production.")
            if self.billing_mode == "mock":
                raise ValueError("BILLING_MODE=mock is forbidden in production.")
            if "dev-only-change-me" in self.jwt_secret_key:
                raise ValueError("JWT_SECRET_KEY must be replaced in production.")
            if not self.supabase_jwt_secret:
                raise ValueError("SUPABASE_JWT_SECRET is required in production.")
            if self.debug:
                self.debug = False

        if self.billing_mode == "razorpay_test" and self.razorpay_key_id:
            if not self.razorpay_key_id.startswith("rzp_test_"):
                raise ValueError(
                    "Only Razorpay test keys (rzp_test_*) are permitted in razorpay_test mode."
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def scoring_weights(self) -> dict[str, float]:
        return {
            "semantic": self.weight_semantic,
            "skills": self.weight_skills,
            "experience": self.weight_experience,
            "education": self.weight_education,
            "location": self.weight_location,
        }

    @property
    def upload_path(self) -> Path:
        return Path(self.local_upload_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
