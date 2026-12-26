from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Job, JobSource, JobSyncLog
from app.services.ai.embeddings import embedding_service
from app.services.ai.skills import normalize_skill, skill_extractor


def _utc_days_ago(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def compute_job_dedup_hash(title: str, company: str, location: str) -> str:
    raw = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# Clearly labeled SYNTHETIC DEMO listings using fictional company names (never real employers!).
DEMO_SYNTHETIC_JOBS: list[dict] = [
    {
        "external_id": "demo-001",
        "title": "Junior Backend Developer (Python / FastAPI)",
        "company": "Kaveri Cloud Labs [Demo]",
        "location": "Bengaluru, Karnataka",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.5,
        "salary_min_inr": 450000,
        "salary_max_inr": 700000,
        "education_requirements": ["B.Tech", "B.E.", "MCA", "B.Sc", "Any Graduate"],
        "required_skills": ["Python", "SQL", "FastAPI", "REST APIs", "Git"],
        "preferred_skills": ["PostgreSQL", "Docker", "Unit Testing", "Redis"],
        "description": "Build and maintain RESTful backend APIs in Python and FastAPI for a B2B workflow platform. Write SQL queries, collaborate with frontend engineers, and add automated unit tests. Ideal for freshers with personal or internship projects.",
        "days_ago": 2,
    },
    {
        "external_id": "demo-002",
        "title": "Frontend Developer Trainee (React / TypeScript)",
        "company": "IndusWeb Studio [Demo]",
        "location": "Pune, Maharashtra",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.0,
        "salary_min_inr": 400000,
        "salary_max_inr": 650000,
        "education_requirements": ["B.Tech", "B.E.", "BCA", "MCA", "Any Graduate"],
        "required_skills": ["HTML", "CSS", "JavaScript", "React", "Git"],
        "preferred_skills": ["TypeScript", "Next.js", "Tailwind CSS", "Figma"],
        "description": "Develop accessible, responsive web interfaces using React, Tailwind CSS, and TypeScript. Work closely with designers to turn Figma specs into clean UI components.",
        "days_ago": 4,
    },
    {
        "external_id": "demo-003",
        "title": "Full Stack Engineer — Fresher",
        "company": "DeccanStack Systems [Demo]",
        "location": "Hyderabad, Telangana",
        "work_mode": "onsite",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 2.0,
        "salary_min_inr": 500000,
        "salary_max_inr": 800000,
        "education_requirements": ["B.Tech", "B.E.", "MCA", "M.Tech"],
        "required_skills": ["JavaScript", "React", "Node.js", "SQL", "REST APIs", "Git"],
        "preferred_skills": ["TypeScript", "PostgreSQL", "Docker", "AWS"],
        "description": "Join a product engineering pod building internal dashboards and customer portals across React and Node.js. Strong fundamentals in DBMS, OOP, and clean API design expected.",
        "days_ago": 1,
    },
    {
        "external_id": "demo-004",
        "title": "Data Analyst (Entry Level)",
        "company": "Narmada Metrics Pvt Ltd [Demo]",
        "location": "Gurugram, Haryana",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.5,
        "salary_min_inr": 380000,
        "salary_max_inr": 600000,
        "education_requirements": ["B.Tech", "B.Sc", "B.Com", "BCA", "Any Graduate"],
        "required_skills": ["SQL", "Excel", "Python", "Data Analysis", "Statistics"],
        "preferred_skills": ["Power BI", "Tableau", "Pandas", "Communication"],
        "description": "Clean datasets, write SQL queries, build weekly KPI dashboards in Power BI/Excel, and summarize trends clearly for product and operations teams.",
        "days_ago": 3,
    },
    {
        "external_id": "demo-005",
        "title": "Software Development Engineer (Java / Spring Boot)",
        "company": "Vindhya FinTech Sandbox [Demo]",
        "location": "Bengaluru, Karnataka",
        "work_mode": "onsite",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 2.0,
        "salary_min_inr": 600000,
        "salary_max_inr": 950000,
        "education_requirements": ["B.Tech", "B.E.", "MCA", "M.Tech"],
        "required_skills": ["Java", "Spring Boot", "SQL", "Data Structures", "OOP"],
        "preferred_skills": ["PostgreSQL", "REST APIs", "Unit Testing", "Git", "Docker"],
        "description": "Contribute to reliable backend services built in Java and Spring Boot. Write clean object-oriented code, review pull requests, and strengthen automated testing coverage.",
        "days_ago": 5,
    },
    {
        "external_id": "demo-006",
        "title": "AI / ML Intern (NLP & Python)",
        "company": "Sahyadri Intelligence Lab [Demo]",
        "location": "Remote India",
        "work_mode": "remote",
        "employment_type": "internship",
        "experience_min": 0.0,
        "experience_max": 0.5,
        "salary_min_inr": 240000,
        "salary_max_inr": 360000,
        "education_requirements": ["B.Tech", "B.E.", "B.Sc", "M.Sc", "MCA"],
        "required_skills": ["Python", "Machine Learning", "Pandas", "NumPy", "Git"],
        "preferred_skills": ["NLP", "Deep Learning", "FastAPI", "Statistics"],
        "description": "6-month remote internship evaluating lightweight text classification and semantic search pipelines in Python. Ideal for final-year students building ML portfolios.",
        "days_ago": 1,
    },
    {
        "external_id": "demo-007",
        "title": "QA Automation Engineer (Fresher)",
        "company": "Coromandel Quality Hub [Demo]",
        "location": "Chennai, Tamil Nadu",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.0,
        "salary_min_inr": 350000,
        "salary_max_inr": 520000,
        "education_requirements": ["B.Tech", "B.E.", "BCA", "B.Sc", "MCA"],
        "required_skills": ["Manual Testing", "SQL", "Problem Solving", "Git"],
        "preferred_skills": ["Playwright", "Selenium", "Python", "JavaScript", "Agile"],
        "description": "Write test plans, log reproducible defects, and build end-to-end automated regression suites with Playwright or Selenium.",
        "days_ago": 6,
    },
    {
        "external_id": "demo-008",
        "title": "Remote Python API Developer",
        "company": "Banyan Digital Works [Demo]",
        "location": "Remote India",
        "work_mode": "remote",
        "employment_type": "full_time",
        "experience_min": 0.5,
        "experience_max": 2.0,
        "salary_min_inr": 550000,
        "salary_max_inr": 850000,
        "education_requirements": ["B.Tech", "B.E.", "MCA", "Any Graduate"],
        "required_skills": ["Python", "Django", "PostgreSQL", "REST APIs", "Git"],
        "preferred_skills": ["Docker", "CI/CD", "AWS", "Redis", "Unit Testing"],
        "description": "Own API endpoints, background jobs, and database migrations for a distributed SaaS product with async-friendly remote culture.",
        "days_ago": 2,
    },
    {
        "external_id": "demo-009",
        "title": "Cloud & DevOps Trainee",
        "company": "Aravalli Infra Systems [Demo]",
        "location": "Noida, Uttar Pradesh",
        "work_mode": "onsite",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.0,
        "salary_min_inr": 420000,
        "salary_max_inr": 650000,
        "education_requirements": ["B.Tech", "B.E.", "BCA", "MCA"],
        "required_skills": ["Linux", "Git", "Docker", "Computer Networks"],
        "preferred_skills": ["AWS", "CI/CD", "Kubernetes", "Python"],
        "description": "Learn cloud infrastructure operations, container builds, deployment pipelines, and basic monitoring alongside senior platform engineers.",
        "days_ago": 7,
    },
    {
        "external_id": "demo-010",
        "title": "Junior Next.js Engineer (Remote)",
        "company": "Malabar Craft Tech [Demo]",
        "location": "Remote India",
        "work_mode": "remote",
        "employment_type": "contract",
        "experience_min": 0.0,
        "experience_max": 1.5,
        "salary_min_inr": 480000,
        "salary_max_inr": 720000,
        "education_requirements": ["Any Graduate", "B.Tech", "BCA", "MCA"],
        "required_skills": ["TypeScript", "React", "Next.js", "Tailwind CSS", "Git"],
        "preferred_skills": ["Node.js", "PostgreSQL", "Playwright", "Figma"],
        "description": "Build fast, SEO-friendly SaaS web pages and dashboards using Next.js App Router and Tailwind CSS. Strong portfolio links valued.",
        "days_ago": 0,
    },
    {
        "external_id": "demo-011",
        "title": "Associate Business Intelligence Analyst",
        "company": "Godavari Insight Partners [Demo]",
        "location": "Mumbai, Maharashtra",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 2.0,
        "salary_min_inr": 450000,
        "salary_max_inr": 700000,
        "education_requirements": ["B.Tech", "B.Com", "B.Sc", "BBA", "MBA"],
        "required_skills": ["SQL", "Power BI", "Excel", "Data Analysis", "Communication"],
        "preferred_skills": ["Python", "Tableau", "Statistics"],
        "description": "Partner with operations stakeholders to translate business questions into reliable dashboards and clear weekly reports.",
        "days_ago": 8,
    },
    {
        "external_id": "demo-012",
        "title": "Associate Software Engineer (C++ / Systems)",
        "company": "Nilgiri Embedded Co [Demo]",
        "location": "Bengaluru, Karnataka",
        "work_mode": "onsite",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.5,
        "salary_min_inr": 550000,
        "salary_max_inr": 880000,
        "education_requirements": ["B.Tech", "B.E.", "M.Tech"],
        "required_skills": ["C++", "Data Structures", "Operating Systems", "Linux", "Git"],
        "preferred_skills": ["C", "Computer Networks", "Python", "Unit Testing"],
        "description": "Develop low-latency utilities and diagnostic tools on Linux systems using modern C++ and strong CS fundamentals.",
        "days_ago": 9,
    },
    {
        "external_id": "demo-013",
        "title": "MERN Stack Internship",
        "company": "Satpura Launchpad [Demo]",
        "location": "Remote India",
        "work_mode": "remote",
        "employment_type": "internship",
        "experience_min": 0.0,
        "experience_max": 0.5,
        "salary_min_inr": 180000,
        "salary_max_inr": 300000,
        "education_requirements": ["B.Tech", "BCA", "B.Sc", "MCA", "Any Graduate"],
        "required_skills": ["JavaScript", "React", "Node.js", "MongoDB", "Git"],
        "preferred_skills": ["Express.js", "Tailwind CSS", "REST APIs", "TypeScript"],
        "description": "3-to-6 month guided internship contributing features to a student community web app using MongoDB, Express, React, and Node.js.",
        "days_ago": 3,
    },
    {
        "external_id": "demo-014",
        "title": "UI/UX & Frontend Design Intern",
        "company": "Tapi Pixel Foundry [Demo]",
        "location": "Hyderabad, Telangana",
        "work_mode": "hybrid",
        "employment_type": "internship",
        "experience_min": 0.0,
        "experience_max": 0.5,
        "salary_min_inr": 200000,
        "salary_max_inr": 320000,
        "education_requirements": ["Any Graduate", "B.Tech", "BCA", "B.Sc"],
        "required_skills": ["Figma", "HTML", "CSS", "Communication"],
        "preferred_skills": ["JavaScript", "React", "Tailwind CSS"],
        "description": "Create wireframes, accessible component specs, and interactive prototypes in Figma, then pair with engineers during UI QA.",
        "days_ago": 5,
    },
    {
        "external_id": "demo-015",
        "title": "Graduate Engineer Trainee — Backend & Data",
        "company": "Krishna DataWorks [Demo]",
        "location": "Pune, Maharashtra",
        "work_mode": "hybrid",
        "employment_type": "full_time",
        "experience_min": 0.0,
        "experience_max": 1.0,
        "salary_min_inr": 420000,
        "salary_max_inr": 620000,
        "education_requirements": ["B.Tech", "B.E.", "MCA", "M.Sc"],
        "required_skills": ["Python", "SQL", "DBMS", "Git", "Problem Solving"],
        "preferred_skills": ["FastAPI", "PostgreSQL", "Pandas", "Docker"],
        "description": "Rotational fresher role spanning backend API maintenance, SQL ETL pipelines, and automated data validation checks.",
        "days_ago": 1,
    },
]


class BaseJobProvider(ABC):
    provider_key: str
    display_name: str
    is_demo: bool = False

    @abstractmethod
    def fetch_jobs(self) -> list[dict]:
        """Return normalized job dicts."""


class DemoJobProvider(BaseJobProvider):
    provider_key = "demo"
    display_name = "Synthetic Demo Data (Fictional Employers)"
    is_demo = True

    def fetch_jobs(self) -> list[dict]:
        items: list[dict] = []
        for raw in DEMO_SYNTHETIC_JOBS:
            items.append(
                {
                    **raw,
                    "source_name": self.display_name,
                    "is_demo": True,
                    "apply_url": None,  # Synthetic listings have no external apply URL
                    "posted_at": _utc_days_ago(raw.get("days_ago", 1)),
                    "expires_at": datetime.now(timezone.utc) + timedelta(days=45),
                }
            )
        return items


class RemotiveJobProvider(BaseJobProvider):
    """Legitimate public Remotive API adapter (remote jobs)."""

    provider_key = "remotive"
    display_name = "Remotive Public API"
    is_demo = False

    def fetch_jobs(self) -> list[dict]:
        url = "https://remotive.com/api/remote-jobs?limit=25"
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        results: list[dict] = []
        for item in payload.get("jobs", [])[:25]:
            desc = (item.get("description") or "")[:4000]
            skills = skill_extractor.extract(f"{item.get('title', '')} {desc}")
            results.append(
                {
                    "external_id": f"remotive-{item.get('id')}",
                    "title": (item.get("title") or "Software Role")[:250],
                    "company": (item.get("company_name") or "Unknown")[:190],
                    "location": (item.get("candidate_required_location") or "Remote")[:170],
                    "work_mode": "remote",
                    "employment_type": "full_time" if "full" in str(item.get("job_type", "")).lower() else "contract",
                    "experience_min": 0.0,
                    "experience_max": 3.0,
                    "salary_min_inr": None,
                    "salary_max_inr": None,
                    "education_requirements": ["Any Graduate"],
                    "required_skills": skills[:8],
                    "preferred_skills": skills[8:12],
                    "description": desc,
                    "apply_url": item.get("url"),
                    "source_name": self.display_name,
                    "is_demo": False,
                    "posted_at": datetime.now(timezone.utc),
                    "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
                }
            )
        return results


class AdzunaJobProvider(BaseJobProvider):
    """Legitimate Adzuna India API adapter (requires ADZUNA_APP_ID and ADZUNA_APP_KEY)."""

    provider_key = "adzuna"
    display_name = "Adzuna India API"
    is_demo = False

    def fetch_jobs(self) -> list[dict]:
        settings = get_settings()
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            raise RuntimeError("ADZUNA_APP_ID and ADZUNA_APP_KEY must be configured.")
        url = f"https://api.adzuna.com/v1/api/jobs/{settings.adzuna_country}/search/1"
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "results_per_page": 20,
            "what": "software developer fresher",
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            payload = resp.json()

        results: list[dict] = []
        for item in payload.get("results", []):
            desc = (item.get("description") or "")[:4000]
            title = (item.get("title") or "Role")[:250]
            skills = skill_extractor.extract(f"{title} {desc}")
            loc_name = (item.get("location", {}) or {}).get("display_name", "India")[:170]
            results.append(
                {
                    "external_id": f"adzuna-{item.get('id')}",
                    "title": title,
                    "company": ((item.get("company", {}) or {}).get("display_name") or "Employer")[:190],
                    "location": loc_name,
                    "work_mode": "remote" if "remote" in loc_name.lower() else "hybrid",
                    "employment_type": "full_time",
                    "experience_min": 0.0,
                    "experience_max": 2.0,
                    "salary_min_inr": int(item["salary_min"]) if item.get("salary_min") else None,
                    "salary_max_inr": int(item["salary_max"]) if item.get("salary_max") else None,
                    "education_requirements": ["Any Graduate"],
                    "required_skills": skills[:8],
                    "preferred_skills": skills[8:12],
                    "description": desc,
                    "apply_url": item.get("redirect_url"),
                    "source_name": self.display_name,
                    "is_demo": False,
                    "posted_at": datetime.now(timezone.utc),
                    "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
                }
            )
        return results


def get_job_provider(key: str | None = None) -> BaseJobProvider:
    chosen = (key or get_settings().job_provider).lower()
    if chosen == "remotive":
        return RemotiveJobProvider()
    if chosen == "adzuna":
        return AdzunaJobProvider()
    return DemoJobProvider()


def sync_job_source(db: Session, provider: BaseJobProvider) -> JobSyncLog:
    source = db.query(JobSource).filter(JobSource.provider_key == provider.provider_key).first()
    if not source:
        source = JobSource(
            provider_key=provider.provider_key,
            display_name=provider.display_name,
            is_demo=provider.is_demo,
            is_active=True,
        )
        db.add(source)
        db.flush()

    log = JobSyncLog(
        source_id=source.id,
        provider_key=provider.provider_key,
        status="running",
    )
    db.add(log)
    db.flush()

    try:
        items = provider.fetch_jobs()
        log.fetched_count = len(items)
        now = datetime.now(timezone.utc)

        for item in items:
            title = item["title"].strip()
            company = item["company"].strip()
            location = item["location"].strip()
            dedup = compute_job_dedup_hash(title, company, location)

            existing = (
                db.query(Job)
                .filter(Job.source_id == source.id, Job.external_id == item["external_id"])
                .first()
            )
            if not existing:
                dup = db.query(Job).filter(Job.dedup_hash == dedup, Job.source_id != source.id).first()
                if dup:
                    log.skipped_duplicates += 1
                    continue

            req_skills = [normalize_skill(s) for s in item.get("required_skills", []) if s.strip()]
            pref_skills = [normalize_skill(s) for s in item.get("preferred_skills", []) if s.strip()]
            embed_text = f"{title} {' '.join(req_skills)} {' '.join(pref_skills)} {item.get('description', '')}"
            vec = embedding_service.embed(embed_text)

            if existing:
                existing.title = title
                existing.company = company
                existing.location = location
                existing.description = item.get("description", "")
                existing.required_skills = req_skills
                existing.preferred_skills = pref_skills
                existing.salary_min_inr = item.get("salary_min_inr")
                existing.salary_max_inr = item.get("salary_max_inr")
                existing.apply_url = item.get("apply_url")
                existing.embedding_json = vec
                existing.embedding_model = embedding_service.model_name
                existing.expires_at = item.get("expires_at")
                existing.is_expired = False
                log.updated_count += 1
            else:
                db.add(
                    Job(
                        source_id=source.id,
                        external_id=item["external_id"],
                        dedup_hash=dedup,
                        source_name=item.get("source_name", provider.display_name),
                        is_demo=item.get("is_demo", provider.is_demo),
                        title=title,
                        company=company,
                        location=location,
                        work_mode=item.get("work_mode", "hybrid"),
                        employment_type=item.get("employment_type", "full_time"),
                        experience_min=float(item.get("experience_min", 0.0)),
                        experience_max=float(item.get("experience_max", 2.0)),
                        salary_min_inr=item.get("salary_min_inr"),
                        salary_max_inr=item.get("salary_max_inr"),
                        education_requirements=item.get("education_requirements", []),
                        description=item.get("description", ""),
                        required_skills=req_skills,
                        preferred_skills=pref_skills,
                        apply_url=item.get("apply_url"),
                        embedding_json=vec,
                        embedding_model=embedding_service.model_name,
                        posted_at=item.get("posted_at", now),
                        expires_at=item.get("expires_at"),
                        is_active=True,
                        is_expired=False,
                    )
                )
                log.added_count += 1

        # Expire stale jobs whose expires_at is in the past
        expired_jobs = (
            db.query(Job)
            .filter(Job.is_expired.is_(False), Job.expires_at.isnot(None), Job.expires_at < now)
            .all()
        )
        for ej in expired_jobs:
            ej.is_expired = True
            log.expired_count += 1

        source.last_synced_at = now
        log.status = "success"
        log.finished_at = now
    except Exception as exc:
        log.status = "failed"
        log.error_message = str(exc)[:500]
        log.finished_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(log)
    return log
