from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import compute_profile_completion, get_current_user
from app.core.config import get_settings
from app.core.rate_limit import get_client_key, rate_limiter
from app.db.models import JobMatch, Profile, Resume
from app.db.session import get_db
from app.services.ai.embeddings import embedding_service
from app.services.ai.resume_parser import resume_parser, sanitize_filename, validate_resume_file
from app.services.ai.skills import normalize_skill
from app.services.billing.service import check_and_consume_quota
from app.services.storage.storage import get_storage

router = APIRouter(prefix="/resumes", tags=["Resume Intelligence"])


class ResumeUpdateRequest(BaseModel):
    skills: list[str] | None = None
    parsed_json: dict | None = None
    is_primary: bool | None = None


def serialize_resume(r: Resume) -> dict:
    return {
        "id": r.id,
        "original_filename": r.original_filename,
        "mime_type": r.mime_type,
        "file_extension": r.file_extension,
        "file_size_bytes": r.file_size_bytes,
        "sha256_hash": r.sha256_hash,
        "extracted_skills": r.extracted_skills or [],
        "parsed_json": r.parsed_json or {},
        "parser_used": r.parser_used,
        "embedding_model": r.embedding_model,
        "confidence_score": r.confidence_score,
        "warnings": r.warnings_json or [],
        "is_scanned_warning": r.is_scanned_warning,
        "is_primary": r.is_primary,
        "created_at": r.created_at.isoformat(),
        "updated_at": r.updated_at.isoformat(),
    }


@router.get("")
def list_resumes(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .all()
    )
    return {"resumes": [serialize_resume(r) for r in rows]}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(get_client_key(request, "resume_upload", user.id), settings.rate_limit_upload_per_min)

    data = await file.read()
    try:
        ext, canonical_mime = validate_resume_file(
            file.filename or "resume.pdf",
            file.content_type,
            data,
            settings.max_upload_size_bytes,
        )
        parsed = resume_parser.parse(ext, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Duplicate upload detection per user
    duplicate = (
        db.query(Resume)
        .filter(Resume.user_id == user.id, Resume.sha256_hash == parsed.sha256_hash)
        .first()
    )
    if duplicate:
        return {
            "duplicate_detected": True,
            "message": "This exact resume file was already uploaded.",
            "resume": serialize_resume(duplicate),
        }

    # Check monthly resume analysis quota
    check_and_consume_quota(db, user.id, "resume_analysis", provider_used=parsed.parser_used)

    storage = get_storage()
    storage_key = storage.save(data, ext)

    # First uploaded resume automatically becomes primary
    has_any = db.query(Resume).filter(Resume.user_id == user.id).count() > 0
    embed_source = f"{' '.join(parsed.extracted_skills)} {parsed.extracted_text[:4000]}"
    vec = embedding_service.embed(embed_source)

    resume = Resume(
        user_id=user.id,
        original_filename=sanitize_filename(file.filename or "resume.pdf"),
        storage_key=storage_key,
        mime_type=canonical_mime,
        file_extension=ext,
        file_size_bytes=len(data),
        sha256_hash=parsed.sha256_hash,
        extracted_text=parsed.extracted_text,
        parsed_json=parsed.parsed_json,
        extracted_skills=parsed.extracted_skills,
        embedding_json=vec,
        embedding_model=embedding_service.model_name,
        parser_used=parsed.parser_used,
        confidence_score=parsed.confidence_score,
        warnings_json=parsed.warnings,
        is_scanned_warning=parsed.is_scanned_warning,
        is_primary=not has_any,
    )
    db.add(resume)

    # Enrich profile skills non-destructively (never delete user-added skills)
    existing_skills = list(user.skills or [])
    merged = list(dict.fromkeys(existing_skills + parsed.extracted_skills))
    user.skills = merged
    user.profile_completion_pct = compute_profile_completion(user)

    # Invalidate cached matches so fresh recommendations recompute
    db.query(JobMatch).filter(JobMatch.user_id == user.id).delete()
    db.commit()
    db.refresh(resume)

    return {"duplicate_detected": False, "resume": serialize_resume(resume)}


@router.get("/{resume_id}")
def get_resume(resume_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"resume": serialize_resume(resume)}


@router.patch("/{resume_id}")
def update_resume(
    resume_id: str,
    payload: ResumeUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    if payload.skills is not None:
        cleaned = list(dict.fromkeys(normalize_skill(s) for s in payload.skills if s.strip()))
        resume.extracted_skills = cleaned
        if isinstance(resume.parsed_json, dict):
            updated_parsed = dict(resume.parsed_json)
            updated_parsed["skills"] = cleaned
            resume.parsed_json = updated_parsed
        resume.embedding_json = embedding_service.embed(f"{' '.join(cleaned)} {resume.extracted_text[:4000]}")

    if payload.parsed_json is not None:
        resume.parsed_json = payload.parsed_json

    if payload.is_primary is True:
        db.query(Resume).filter(Resume.user_id == user.id).update({"is_primary": False})
        resume.is_primary = True

    db.query(JobMatch).filter(JobMatch.user_id == user.id).delete()
    db.commit()
    db.refresh(resume)
    return {"resume": serialize_resume(resume)}


@router.get("/{resume_id}/download")
def download_resume(resume_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    try:
        content = get_storage().read(resume.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file is no longer available.")
    return Response(
        content=content,
        media_type=resume.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{resume.original_filename}"'},
    )


@router.delete("/{resume_id}")
def delete_resume(resume_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    was_primary = resume.is_primary
    get_storage().delete(resume.storage_key)
    db.delete(resume)
    db.commit()

    if was_primary:
        replacement = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).first()
        if replacement:
            replacement.is_primary = True
            db.commit()

    return {"status": "deleted", "id": resume_id}
