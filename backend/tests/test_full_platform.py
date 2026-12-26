from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
from pathlib import Path

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_jobmatch.db")
os.environ.setdefault("LOCAL_UPLOAD_DIR", "./test_storage")
os.environ.setdefault("AUTH_MODE", "mock")
os.environ.setdefault("BILLING_MODE", "mock")

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
from app.main import app


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture(scope="module")
def client():
    test_db = Path("test_jobmatch.db")
    if test_db.exists():
        test_db.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_database(db)
    db.close()
    rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    # Clean up test database & uploaded files inside test dir
    engine.dispose()
    if test_db.exists():
        test_db.unlink()


def test_health_and_readiness(client: TestClient):
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.headers.get("X-Content-Type-Options") == "nosniff"
    assert h.headers.get("X-Frame-Options") == "DENY"

    r = client.get("/api/v1/ready")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"
    weights = r.json()["scoring_weights"]
    assert abs(sum(weights.values()) - 1.0) < 0.01


def test_auth_onboarding_and_authorization(client: TestClient):
    # Register user A
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "fresher.a@example.com",
            "password": "StrongPassword!123",
            "full_name": "Aarav Test",
            "data_processing_consent": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token_a = reg.json()["access_token"]
    verify_token = reg.json()["dev_verification_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Verify email
    ver = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert ver.status_code == 200

    # Complete onboarding profile
    upd = client.patch(
        "/api/v1/auth/me",
        headers=headers_a,
        json={
            "candidate_type": "fresher",
            "current_city": "Bengaluru",
            "education": {"degree": "B.Tech", "branch": "CSE", "graduation_year": "2026"},
            "skills": ["python", "sql", "fastapi", "git"],
            "preferred_roles": ["Backend Developer"],
            "preferred_locations": ["Bengaluru", "Remote India"],
            "work_mode_pref": "hybrid",
            "expected_salary_min_inr": 450000,
            "expected_salary_max_inr": 750000,
            "onboarding_completed": True,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["user"]["profile_completion_pct"] == 100
    assert "Python" in upd.json()["user"]["skills"]

    # Protected route blocks unauthenticated requests
    assert client.get("/api/v1/auth/me").status_code == 401
    # Non-admin blocked from admin endpoints
    assert client.get("/api/v1/admin/overview", headers=headers_a).status_code == 403

    # Forgot + reset password flow
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "fresher.a@example.com"})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "NewStrongPassword!456"},
    )
    assert reset.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "fresher.a@example.com", "password": "NewStrongPassword!456"},
    )
    assert login.status_code == 200


def test_resume_upload_validation_duplicate_and_ats(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "fresher.a@example.com", "password": "NewStrongPassword!456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Reject disguised executable / invalid magic bytes
    bad = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("malware.pdf", b"MZ\x90\x00not a pdf", "application/pdf")},
    )
    assert bad.status_code == 400

    # Reject unsupported extension
    txt = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("resume.txt", b"hello world", "text/plain")},
    )
    assert txt.status_code == 400

    # Valid synthetic DOCX resume upload
    docx_bytes = _make_docx_bytes([
        "Aarav Test",
        "fresher.a@example.com | +91 9876543210",
        "https://github.com/aarav-demo",
        "Education",
        "B.Tech Computer Science 2026 CGPA: 8.4",
        "Skills",
        "Python, SQL, FastAPI, REST APIs, Git, PostgreSQL",
        "Projects",
        "Worked on a REST API service with FastAPI and PostgreSQL serving 120 test requests.",
        "Built a CLI task manager in Python with automated pytest coverage.",
    ])
    up = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("aarav_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up.status_code == 201, up.text
    resume = up.json()["resume"]
    assert not up.json()["duplicate_detected"]
    assert "Python" in resume["extracted_skills"]
    assert "FastAPI" in resume["extracted_skills"]
    assert resume["confidence_score"] >= 70.0

    # Duplicate upload detection
    dup = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("aarav_resume_copy.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert dup.status_code == 201
    assert dup.json()["duplicate_detected"] is True

    # ATS analysis (heuristic score + grounded bullet rewrites + skill roadmap)
    ats = client.post(
        "/api/v1/assistant/ats/analyze",
        headers=headers,
        json={"resume_id": resume["id"], "target_role": "Backend Developer"},
    )
    assert ats.status_code == 200, ats.text
    report = ats.json()["report"]
    assert report["is_heuristic"] is True
    assert 0 <= report["heuristic_score"] <= 100
    assert len(report["bullet_rewrites"]) >= 1
    assert report["bullet_rewrites"][0]["requires_approval"] is True

    # AI career assistant chat
    chat = client.post(
        "/api/v1/assistant/chat",
        headers=headers,
        json={"message": "How do I improve my ATS score?", "resume_id": resume["id"]},
    )
    assert chat.status_code == 200
    assert "heuristic" in chat.json()["reply"]["content"].lower()


def test_jobs_matching_interview_and_applications(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "fresher.a@example.com", "password": "NewStrongPassword!456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Job search + filters + demo labels
    jobs = client.get("/api/v1/jobs?work_mode=remote", headers=headers)
    assert jobs.status_code == 200
    assert jobs.json()["has_demo_data"] is True
    assert all(j["work_mode"] == "remote" for j in jobs.json()["items"])

    # Personalized recommendations ranked descending
    recs = client.get("/api/v1/jobs/recommendations?limit=5", headers=headers)
    assert recs.status_code == 200
    items = recs.json()["recommendations"]
    assert len(items) == 5
    scores = [i["match"]["total_score"] for i in items]
    assert scores == sorted(scores, reverse=True)
    assert "fairness_note" in items[0]["match"]["breakdown"]

    # Save/unsave job
    job_id = items[0]["id"]
    s1 = client.post(f"/api/v1/jobs/{job_id}/save", headers=headers)
    assert s1.json()["saved"] is True

    # Interview session & evidence-based answer evaluation
    iv = client.post(
        "/api/v1/interviews",
        headers=headers,
        json={"target_role": "Junior Backend Developer", "difficulty": "beginner", "job_id": job_id},
    )
    assert iv.status_code == 201
    sid = iv.json()["session"]["id"]
    qid = iv.json()["session"]["questions"][0]["id"]
    ev = client.post(
        f"/api/v1/interviews/{sid}/answer",
        headers=headers,
        json={
            "question_id": qid,
            "answer": "For example, when I built my FastAPI project, the main tradeoff was synchronous vs async DB queries. I fixed a timeout issue by tracing the root cause and adding indexes to PostgreSQL.",
        },
    )
    assert ev.status_code == 200
    assert ev.json()["evaluation"]["score_out_of_10"] >= 4.0

    # Application honesty guardrail (must confirm external submission before 'applied')
    unconfirmed = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"company_name": "Kaveri Cloud Labs [Demo]", "role_title": "Backend Dev", "status": "applied", "confirmed_submitted": False},
    )
    assert unconfirmed.status_code == 400

    confirmed = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"company_name": "Kaveri Cloud Labs [Demo]", "role_title": "Backend Dev", "status": "applied", "confirmed_submitted": True},
    )
    assert confirmed.status_code == 201
    csv_resp = client.get("/api/v1/applications/export/csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "Kaveri Cloud Labs [Demo]" in csv_resp.text


def test_billing_signatures_webhooks_and_admin(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "fresher.a@example.com", "password": "NewStrongPassword!456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Plans match updated INR pricing
    plans = client.get("/api/v1/billing/plans").json()["plans"]
    by_code = {p["code"]: p["price_inr"] for p in plans}
    assert by_code == {"free": 0, "pro_monthly": 199, "pro_annual": 1499}

    # Create mock order
    order_resp = client.post("/api/v1/billing/orders", headers=headers, json={"plan_code": "pro_monthly"})
    assert order_resp.status_code == 200
    rzp_order_id = order_resp.json()["order"]["razorpay_order_id"]

    # Invalid signature must fail
    bad_verify = client.post(
        "/api/v1/billing/verify",
        headers=headers,
        json={
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": "pay_mock_bad",
            "razorpay_signature": "tampered_signature",
        },
    )
    assert bad_verify.status_code == 400

    # Valid signature succeeds
    pay_id = "pay_mock_12345"
    sig = client.post(
        "/api/v1/billing/mock-sign",
        headers=headers,
        json={"razorpay_order_id": rzp_order_id, "razorpay_payment_id": pay_id},
    ).json()["razorpay_signature"]
    ok_verify = client.post(
        "/api/v1/billing/verify",
        headers=headers,
        json={
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_id,
            "razorpay_signature": sig,
        },
    )
    assert ok_verify.status_code == 200
    assert ok_verify.json()["verified"] is True

    # Idempotent webhook verification
    payload_bytes = json.dumps({
        "event": "payment.captured",
        "payload": {"payment": {"entity": {"id": pay_id, "order_id": rzp_order_id}}},
    }).encode("utf-8")
    wh_secret = get_settings().jwt_secret_key
    wh_sig = hmac.new(wh_secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()

    wh1 = client.post(
        "/api/v1/billing/webhook/razorpay",
        content=payload_bytes,
        headers={"X-Razorpay-Signature": wh_sig, "X-Razorpay-Event-Id": "evt_test_001", "Content-Type": "application/json"},
    )
    assert wh1.status_code == 200
    assert wh1.json()["status"] == "processed"

    wh2 = client.post(
        "/api/v1/billing/webhook/razorpay",
        content=payload_bytes,
        headers={"X-Razorpay-Signature": wh_sig, "X-Razorpay-Event-Id": "evt_test_001", "Content-Type": "application/json"},
    )
    assert wh2.status_code == 200
    assert wh2.json()["status"] == "ignored_duplicate"

    # Admin login & audit checks
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@jobmatch-dev.com", "password": "ChangeMeAdmin!2026"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    ov = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    assert ov.json()["metrics"]["total_users"] >= 2

    # Account export & deletion
    exp = client.get("/api/v1/auth/export", headers=headers)
    assert exp.status_code == 200
    assert exp.json()["profile"]["email"] == "fresher.a@example.com"

    deleted = client.delete("/api/v1/auth/account", headers=headers)
    assert deleted.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
