from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import get_client_key, rate_limiter
from app.db.models import AssistantConversation, AssistantMessage, ATSReport, Job, Profile, Resume
from app.db.session import get_db
from app.services.ai.ats import ats_analyzer
from app.services.ai.optimizer import resume_optimizer
from app.services.billing.service import check_and_consume_quota

router = APIRouter(prefix="/assistant", tags=["ATS Analysis & AI Career Assistant"])


class ATSAnalyzeRequest(BaseModel):
    resume_id: str
    job_id: str | None = None
    target_role: str = Field(default="", max_length=200)
    custom_job_description: str = Field(default="", max_length=8000)


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str = Field(min_length=2, max_length=2000)
    job_id: str | None = None
    resume_id: str | None = None


def serialize_ats(r: ATSReport) -> dict:
    return {
        "id": r.id,
        "resume_id": r.resume_id,
        "job_id": r.job_id,
        "target_role": r.target_role,
        "heuristic_score": r.heuristic_score,
        "is_heuristic": r.is_heuristic,
        "completeness_score": r.completeness_score,
        "keyword_coverage_pct": r.keyword_coverage_pct,
        "section_checks": r.section_checks or {},
        "formatting_warnings": r.formatting_warnings or [],
        "matched_keywords": r.matched_keywords or [],
        "missing_keywords": r.missing_keywords or [],
        "recommendations": r.recommendations or [],
        "bullet_rewrites": r.bullet_rewrites or [],
        "roadmap": r.roadmap_json or [],
        "provider_used": r.provider_used,
        "created_at": r.created_at.isoformat(),
    }


@router.post("/ats/analyze")
def analyze_resume_ats(
    payload: ATSAnalyzeRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "ats", user.id), settings.rate_limit_ai_per_min)

    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    job = None
    if payload.job_id:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Target job not found.")

    check_and_consume_quota(db, user.id, "ats_check", provider_used="deterministic-heuristic")

    target_role = payload.target_role or (job.title if job else (user.preferred_roles[0] if user.preferred_roles else "Backend Developer"))
    jd_text = payload.custom_job_description or (job.description if job else "")
    req_skills = (job.required_skills if job else []) or []

    analysis = ats_analyzer.analyze(
        resume_text=resume.extracted_text,
        parsed_json=resume.parsed_json or {},
        extracted_skills=resume.extracted_skills or [],
        target_role=target_role,
        required_skills=req_skills,
        job_description=jd_text,
    )

    bullets = ((resume.parsed_json or {}).get("experience") or []) + ((resume.parsed_json or {}).get("projects") or [])
    rewrites = resume_optimizer.rewrite_bullets(bullets, analysis["missing_keywords"])

    report = ATSReport(
        user_id=user.id,
        resume_id=resume.id,
        job_id=job.id if job else None,
        target_role=target_role,
        heuristic_score=analysis["heuristic_score"],
        is_heuristic=True,
        completeness_score=analysis["completeness_score"],
        keyword_coverage_pct=analysis["keyword_coverage_pct"],
        section_checks=analysis["section_checks"],
        formatting_warnings=analysis["formatting_warnings"],
        matched_keywords=analysis["matched_keywords"],
        missing_keywords=analysis["missing_keywords"],
        recommendations=analysis["recommendations"],
        bullet_rewrites=rewrites,
        roadmap_json=analysis["roadmap"],
        provider_used=analysis["provider_used"],
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"report": serialize_ats(report)}


@router.get("/ats/reports")
def list_ats_reports(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ATSReport)
        .filter(ATSReport.user_id == user.id)
        .order_by(ATSReport.created_at.desc())
        .limit(20)
        .all()
    )
    return {"reports": [serialize_ats(r) for r in rows]}


@router.post("/chat")
async def career_chat(
    payload: ChatRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "ai_chat", user.id), settings.rate_limit_ai_per_min)

    check_and_consume_quota(db, user.id, "ai_chat", provider_used=settings.ai_provider)

    conv = None
    if payload.conversation_id:
        conv = (
            db.query(AssistantConversation)
            .filter(AssistantConversation.id == payload.conversation_id, AssistantConversation.user_id == user.id)
            .first()
        )
    if not conv:
        conv = AssistantConversation(
            user_id=user.id,
            title=payload.message[:60].strip(),
            job_id=payload.job_id,
            resume_id=payload.resume_id,
        )
        db.add(conv)
        db.flush()

    db.add(AssistantMessage(conversation_id=conv.id, role="user", content=payload.message, provider_used="user"))

    resume = None
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == user.id).first()
    if not resume:
        resume = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.is_primary.desc()).first()

    job = db.query(Job).filter(Job.id == payload.job_id).first() if payload.job_id else None
    resume_skills = list(dict.fromkeys((user.skills or []) + (resume.extracted_skills if resume else [])))
    missing_skills = (
        [s for s in (job.required_skills or []) if s.lower() not in {rs.lower() for rs in resume_skills}]
        if job
        else []
    )
    target_role = job.title if job else (user.preferred_roles[0] if user.preferred_roles else "")

    reply_text, provider_used = await resume_optimizer.chat_reply(
        user_message=payload.message,
        resume_skills=resume_skills,
        missing_skills=missing_skills,
        target_role=target_role,
    )

    msg = AssistantMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        provider_used=provider_used,
    )
    db.add(msg)
    db.commit()
    db.refresh(conv)
    db.refresh(msg)

    return {
        "conversation_id": conv.id,
        "reply": {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "provider_used": msg.provider_used,
            "created_at": msg.created_at.isoformat(),
        },
    }


@router.get("/conversations")
def list_conversations(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = (
        db.query(AssistantConversation)
        .filter(AssistantConversation.user_id == user.id)
        .order_by(AssistantConversation.updated_at.desc())
        .limit(25)
        .all()
    )
    return {
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "messages": [
                    {
                        "id": m.id,
                        "role": m.role,
                        "content": m.content,
                        "provider_used": m.provider_used,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in c.messages
                ],
                "updated_at": c.updated_at.isoformat(),
            }
            for c in convs
        ]
    }
