from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import get_client_key, rate_limiter
from app.db.models import InterviewSession, Job, Profile, Resume
from app.db.session import get_db
from app.services.ai.interview import interview_generator
from app.services.billing.service import check_and_consume_quota

router = APIRouter(prefix="/interviews", tags=["Interview Preparation"])


class CreateInterviewRequest(BaseModel):
    target_role: str = Field(default="Junior Backend Developer", max_length=200)
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    focus_categories: list[str] = Field(default_factory=lambda: ["technical", "hr", "behavioral", "situational"])
    resume_id: str | None = None
    job_id: str | None = None


class SubmitAnswerRequest(BaseModel):
    question_id: str = Field(min_length=1, max_length=32)
    answer: str = Field(min_length=5, max_length=4000)


def serialize_session(s: InterviewSession) -> dict:
    return {
        "id": s.id,
        "target_role": s.target_role,
        "difficulty": s.difficulty,
        "focus_categories": s.focus_categories or [],
        "questions": s.questions_json or [],
        "answers": s.answers_json or {},
        "evaluations": s.evaluations_json or {},
        "overall_score": s.overall_score,
        "provider_used": s.provider_used,
        "created_at": s.created_at.isoformat(),
        "updated_at": s.updated_at.isoformat(),
    }


@router.get("")
def list_sessions(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .limit(30)
        .all()
    )
    return {"sessions": [serialize_session(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: CreateInterviewRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "interview", user.id), settings.rate_limit_ai_per_min)
    check_and_consume_quota(db, user.id, "interview", provider_used="curated-bank")

    resume = None
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == user.id).first()
    if not resume:
        resume = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.is_primary.desc()).first()

    job = db.query(Job).filter(Job.id == payload.job_id).first() if payload.job_id else None
    skills = list(
        dict.fromkeys(
            (job.required_skills if job else [])
            + (resume.extracted_skills if resume else [])
            + (user.skills or [])
        )
    )
    role = job.title if job else payload.target_role

    questions = interview_generator.generate(
        target_role=role,
        difficulty=payload.difficulty,
        skills=skills,
        categories=payload.focus_categories,
    )

    session = InterviewSession(
        user_id=user.id,
        resume_id=resume.id if resume else None,
        job_id=job.id if job else None,
        target_role=role,
        difficulty=payload.difficulty,
        focus_categories=payload.focus_categories,
        questions_json=questions,
        answers_json={},
        evaluations_json={},
        provider_used="curated-bank",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"session": serialize_session(session)}


@router.post("/{session_id}/answer")
def submit_answer(
    session_id: str,
    payload: SubmitAnswerRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    target_q = next((q for q in (session.questions_json or []) if q.get("id") == payload.question_id), None)
    if not target_q:
        raise HTTPException(status_code=404, detail="Question not found in session.")

    evaluation = interview_generator.evaluate_answer(target_q, payload.answer)
    answers = dict(session.answers_json or {})
    evaluations = dict(session.evaluations_json or {})
    answers[payload.question_id] = payload.answer.strip()
    evaluations[payload.question_id] = evaluation

    session.answers_json = answers
    session.evaluations_json = evaluations
    scores = [float(ev["score_out_of_10"]) for ev in evaluations.values()]
    session.overall_score = round(sum(scores) / len(scores), 1) if scores else None
    db.commit()
    db.refresh(session)

    return {"evaluation": evaluation, "session": serialize_session(session)}
