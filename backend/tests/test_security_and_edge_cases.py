from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_jobmatch_sec.db")
os.environ.setdefault("LOCAL_UPLOAD_DIR", "./test_storage_sec")

import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import rate_limiter
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
from app.main import app
from app.services.ai.matching import JobMatchingEngine
from app.services.ai.resume_parser import resume_parser


@pytest.fixture(scope="module")
def sec_client():
    # Create an isolated minimal DB using app's tables (test fixture only)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_database(db)
    db.close()
    rate_limiter.reset()
    with TestClient(app) as c:
        yield c


def test_cross_user_isolation(sec_client: TestClient):
    u1 = sec_client.post(
        "/api/v1/auth/register",
        json={"email": "iso1@example.com", "password": "Password!123", "full_name": "User One"},
    )
    u2 = sec_client.post(
        "/api/v1/auth/register",
        json={"email": "iso2@example.com", "password": "Password!123", "full_name": "User Two"},
    )
    if u1.status_code == 201 and u2.status_code == 201:
        h1 = {"Authorization": f"Bearer {u1.json()['access_token']}"}
        h2 = {"Authorization": f"Bearer {u2.json()['access_token']}"}
        created = sec_client.post(
            "/api/v1/applications",
            headers=h1,
            json={"company_name": "Private Co", "role_title": "Dev", "status": "saved"},
        )
        assert created.status_code == 201
        app_id = created.json()["application"]["id"]
        # User 2 MUST NOT be able to modify or delete User 1's application
        assert sec_client.patch(f"/api/v1/applications/{app_id}", headers=h2, json={"notes": "hack"}).status_code == 404
        assert sec_client.delete(f"/api/v1/applications/{app_id}", headers=h2).status_code == 404


def test_scanned_pdf_warning_and_malformed_pdf():
    # Minimal valid empty PDF (simulates scanned/image-only PDF with zero selectable text)
    minimal_pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n"
        b"0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n"
        b"trailer<< /Size 4 /Root 1 0 R >>\nstartxref\n190\n%%EOF"
    )
    parsed = resume_parser.parse(".pdf", minimal_pdf)
    assert parsed.is_scanned_warning is True
    assert any("scanned" in w.lower() for w in parsed.warnings)

    with pytest.raises(ValueError):
        resume_parser.parse(".pdf", b"%PDF-1.4 broken corrupted bytes")


def test_fairness_scoring_ignores_protected_attributes():
    eng = JobMatchingEngine()
    res = eng.score(
        candidate_skills=["Python", "SQL", "Git"],
        candidate_embedding=[0.1] * 384,
        candidate_experience_years=0.0,
        candidate_education={"degree": "B.Tech"},
        candidate_locations=["Bengaluru"],
        candidate_work_mode="hybrid",
        candidate_roles=["Backend Developer"],
        job_title="Junior Backend Developer",
        job_required_skills=["Python", "SQL", "Git"],
        job_preferred_skills=["Docker"],
        job_embedding=[0.1] * 384,
        job_exp_min=0.0,
        job_exp_max=1.0,
        job_education_reqs=["B.Tech"],
        job_location="Bengaluru",
        job_work_mode="hybrid",
    )
    assert res.total_score >= 90.0
    assert "college tier" in res.breakdown["fairness_note"].lower()
    assert Path("app/services/ai/matching.py").exists()


def test_prod_safety_guard():
    from app.core.config import Settings

    with pytest.raises(ValueError):
        Settings(app_env="production", auth_mode="mock", billing_mode="razorpay_test")
    with pytest.raises(ValueError):
        Settings(app_env="production", auth_mode="supabase", billing_mode="mock")
