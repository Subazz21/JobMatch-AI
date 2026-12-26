from __future__ import annotations

import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Application, Profile
from app.db.session import get_db

router = APIRouter(prefix="/applications", tags=["Application Tracker"])

VALID_STATUSES = ("saved", "applied", "shortlisted", "interview", "rejected", "offer")


class ApplicationCreateRequest(BaseModel):
    job_id: str | None = None
    company_name: str = Field(min_length=1, max_length=200)
    role_title: str = Field(min_length=1, max_length=255)
    location: str = Field(default="", max_length=180)
    status: str = Field(default="saved", pattern="^(saved|applied|shortlisted|interview|rejected|offer)$")
    confirmed_submitted: bool = False
    external_url: str = Field(default="", max_length=1024)
    applied_date: datetime | None = None
    interview_date: datetime | None = None
    follow_up_date: datetime | None = None
    salary_expected_inr: int | None = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=3000)


class ApplicationUpdateRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(saved|applied|shortlisted|interview|rejected|offer)$")
    confirmed_submitted: bool | None = None
    external_url: str | None = Field(default=None, max_length=1024)
    applied_date: datetime | None = None
    interview_date: datetime | None = None
    follow_up_date: datetime | None = None
    salary_expected_inr: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=3000)


def serialize_app(a: Application) -> dict:
    return {
        "id": a.id,
        "job_id": a.job_id,
        "company_name": a.company_name,
        "role_title": a.role_title,
        "location": a.location,
        "status": a.status,
        "confirmed_submitted": a.confirmed_submitted,
        "external_url": a.external_url,
        "applied_date": a.applied_date.isoformat() if a.applied_date else None,
        "interview_date": a.interview_date.isoformat() if a.interview_date else None,
        "follow_up_date": a.follow_up_date.isoformat() if a.follow_up_date else None,
        "salary_expected_inr": a.salary_expected_inr,
        "notes": a.notes,
        "created_at": a.created_at.isoformat(),
        "updated_at": a.updated_at.isoformat(),
    }


@router.get("")
def list_applications(
    status_filter: str = Query(default="", alias="status"),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Application).filter(Application.user_id == user.id)
    if status_filter and status_filter in VALID_STATUSES:
        query = query.filter(Application.status == status_filter)
    rows = query.order_by(Application.updated_at.desc()).all()
    return {"applications": [serialize_app(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Honesty guardrail: never imply an application was submitted unless user explicitly confirms
    if payload.status in ("applied", "shortlisted", "interview", "offer") and not payload.confirmed_submitted:
        raise HTTPException(
            status_code=400,
            detail="Please confirm that you submitted this application externally before setting an applied status.",
        )

    app_row = Application(
        user_id=user.id,
        job_id=payload.job_id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        location=payload.location.strip(),
        status=payload.status,
        confirmed_submitted=payload.confirmed_submitted,
        external_url=payload.external_url.strip(),
        applied_date=payload.applied_date,
        interview_date=payload.interview_date,
        follow_up_date=payload.follow_up_date,
        salary_expected_inr=payload.salary_expected_inr,
        notes=payload.notes,
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return {"application": serialize_app(app_row)}


@router.patch("/{app_id}")
def update_application(
    app_id: str,
    payload: ApplicationUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")

    data = payload.model_dump(exclude_unset=True)
    new_status = data.get("status", app_row.status)
    new_confirmed = data.get("confirmed_submitted", app_row.confirmed_submitted)
    if new_status in ("applied", "shortlisted", "interview", "offer") and not new_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Confirm external submission before moving application to an applied stage.",
        )

    for k, v in data.items():
        setattr(app_row, k, v)
    db.commit()
    db.refresh(app_row)
    return {"application": serialize_app(app_row)}


@router.delete("/{app_id}")
def delete_application(
    app_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_row)
    db.commit()
    return {"status": "deleted", "id": app_id}


@router.get("/export/csv")
def export_applications_csv(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Application)
        .filter(Application.user_id == user.id)
        .order_by(Application.created_at.desc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Company", "Role", "Location", "Status", "Confirmed Submitted",
        "Applied Date", "Interview Date", "Follow-up Date", "Expected Salary (INR)", "Notes",
    ])
    for a in rows:
        writer.writerow([
            a.company_name,
            a.role_title,
            a.location,
            a.status,
            "Yes" if a.confirmed_submitted else "No",
            a.applied_date.isoformat() if a.applied_date else "",
            a.interview_date.isoformat() if a.interview_date else "",
            a.follow_up_date.isoformat() if a.follow_up_date else "",
            a.salary_expected_inr or "",
            a.notes,
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="jobmatch_applications.csv"'},
    )
