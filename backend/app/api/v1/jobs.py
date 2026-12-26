from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.db.models import Job, JobMatch, Profile, Resume, SavedJob
from app.db.session import get_db
from app.services.ai.embeddings import embedding_service
from app.services.ai.matching import matching_engine

router = APIRouter(prefix="/jobs", tags=["Jobs & Matching"])


def serialize_job(job: Job, match: dict | None = None, is_saved: bool = False) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "work_mode": job.work_mode,
        "employment_type": job.employment_type,
        "experience_min": job.experience_min,
        "experience_max": job.experience_max,
        "salary_min_inr": job.salary_min_inr,
        "salary_max_inr": job.salary_max_inr,
        "education_requirements": job.education_requirements or [],
        "description": job.description,
        "required_skills": job.required_skills or [],
        "preferred_skills": job.preferred_skills or [],
        "apply_url": job.apply_url,
        "source_name": job.source_name,
        "is_demo": job.is_demo,
        "is_expired": job.is_expired,
        "posted_at": job.posted_at.isoformat() if job.posted_at else None,
        "expires_at": job.expires_at.isoformat() if job.expires_at else None,
        "is_saved": is_saved,
        "match": match,
    }


def _candidate_context(user: Profile, db: Session) -> tuple[list[str], list[float], Resume | None]:
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .first()
    )
    skills = list(dict.fromkeys((user.skills or []) + (resume.extracted_skills if resume else [])))
    if resume and resume.embedding_json:
        vec = resume.embedding_json
    else:
        text = " ".join(skills + (user.preferred_roles or []))
        vec = embedding_service.embed(text) if text.strip() else []
    return skills, vec, resume


def _compute_and_store_match(db: Session, user: Profile, job: Job, skills: list[str], vec: list[float], resume: Resume | None) -> dict:
    res = matching_engine.score(
        candidate_skills=skills,
        candidate_embedding=vec,
        candidate_experience_years=user.experience_years or 0.0,
        candidate_education=user.education or {},
        candidate_locations=user.preferred_locations or [],
        candidate_work_mode=user.work_mode_pref or "any",
        candidate_roles=user.preferred_roles or [],
        job_title=job.title,
        job_required_skills=job.required_skills or [],
        job_preferred_skills=job.preferred_skills or [],
        job_embedding=job.embedding_json or [],
        job_exp_min=job.experience_min,
        job_exp_max=job.experience_max,
        job_education_reqs=job.education_requirements or [],
        job_location=job.location,
        job_work_mode=job.work_mode,
    )

    cached = db.query(JobMatch).filter(JobMatch.user_id == user.id, JobMatch.job_id == job.id).first()
    if cached:
        cached.total_score = res.total_score
        cached.breakdown_json = res.breakdown
        cached.matched_skills = res.matched_skills
        cached.missing_skills = res.missing_skills
        cached.relevant_experience = res.relevant_experience
        cached.reasons_json = res.reasons
        cached.scoring_version = res.scoring_version
        cached.resume_id = resume.id if resume else None
        cached.computed_at = datetime.now(timezone.utc)
    else:
        db.add(
            JobMatch(
                user_id=user.id,
                resume_id=resume.id if resume else None,
                job_id=job.id,
                total_score=res.total_score,
                breakdown_json=res.breakdown,
                matched_skills=res.matched_skills,
                missing_skills=res.missing_skills,
                relevant_experience=res.relevant_experience,
                reasons_json=res.reasons,
                scoring_version=res.scoring_version,
            )
        )
    db.commit()

    return {
        "total_score": res.total_score,
        "breakdown": res.breakdown,
        "matched_skills": res.matched_skills,
        "missing_skills": res.missing_skills,
        "relevant_experience": res.relevant_experience,
        "reasons": res.reasons,
        "scoring_version": res.scoring_version,
    }


@router.get("")
def list_jobs(
    q: str = Query(default="", max_length=120),
    location: str = Query(default="", max_length=100),
    work_mode: str = Query(default="", max_length=20),
    employment_type: str = Query(default="", max_length=30),
    min_salary_inr: int | None = Query(default=None, ge=0),
    max_experience: float | None = Query(default=None, ge=0),
    include_expired: bool = Query(default=False),
    saved_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    user: Profile | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Job).filter(Job.is_active.is_(True))
    if not include_expired:
        query = query.filter(Job.is_expired.is_(False))
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(or_(Job.title.ilike(like), Job.company.ilike(like), Job.description.ilike(like)))
    if location.strip():
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))
    if work_mode.strip():
        query = query.filter(Job.work_mode == work_mode.strip().lower())
    if employment_type.strip():
        query = query.filter(Job.employment_type == employment_type.strip().lower())
    if min_salary_inr is not None:
        query = query.filter(or_(Job.salary_max_inr.is_(None), Job.salary_max_inr >= min_salary_inr))
    if max_experience is not None:
        query = query.filter(Job.experience_min <= max_experience)

    saved_ids: set[str] = set()
    if user:
        saved_ids = {s.job_id for s in db.query(SavedJob).filter(SavedJob.user_id == user.id).all()}
        if saved_only:
            query = query.filter(Job.id.in_(saved_ids or {"__none__"}))

    total = query.count()
    jobs = (
        query.order_by(Job.posted_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    skills, vec, resume = _candidate_context(user, db) if user else ([], [], None)
    items = []
    for job in jobs:
        match = _compute_and_store_match(db, user, job, skills, vec, resume) if user else None
        items.append(serialize_job(job, match=match, is_saved=(job.id in saved_ids)))

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_demo_data": any(i["is_demo"] for i in items),
    }


@router.get("/recommendations")
def get_recommendations(
    limit: int = Query(default=10, ge=1, le=30),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skills, vec, resume = _candidate_context(user, db)
    saved_ids = {s.job_id for s in db.query(SavedJob).filter(SavedJob.user_id == user.id).all()}
    jobs = db.query(Job).filter(Job.is_active.is_(True), Job.is_expired.is_(False)).all()

    scored = []
    for job in jobs:
        match = _compute_and_store_match(db, user, job, skills, vec, resume)
        scored.append((match["total_score"], serialize_job(job, match=match, is_saved=(job.id in saved_ids))))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return {
        "recommendations": [item for _, item in scored[:limit]],
        "resume_used_id": resume.id if resume else None,
        "disclaimer": "Recommendations are decision-support estimates and do not guarantee interviews or employment.",
    }


@router.get("/{job_id}")
def get_job_detail(
    job_id: str,
    user: Profile | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    match = None
    is_saved = False
    if user:
        skills, vec, resume = _candidate_context(user, db)
        match = _compute_and_store_match(db, user, job, skills, vec, resume)
        is_saved = (
            db.query(SavedJob)
            .filter(SavedJob.user_id == user.id, SavedJob.job_id == job.id)
            .first()
            is not None
        )
    return {"job": serialize_job(job, match=match, is_saved=is_saved)}


@router.post("/{job_id}/save")
def toggle_save_job(
    job_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    existing = db.query(SavedJob).filter(SavedJob.user_id == user.id, SavedJob.job_id == job.id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"saved": False, "job_id": job.id}

    db.add(SavedJob(user_id=user.id, job_id=job.id))
    db.commit()
    return {"saved": True, "job_id": job.id}
