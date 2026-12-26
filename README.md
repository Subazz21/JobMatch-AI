# JobMatch AI

**Career intelligence, transparent job matching, heuristic ATS analysis, interview preparation, and application tracking — built for Indian freshers and early-career job seekers.**

> **Disclaimer**: JobMatch AI is a decision-support tool. Match scores, heuristic ATS checks, and AI-assisted suggestions do not guarantee interviews, shortlisting, or employment. Demo job listings use fictional employers and are explicitly marked **Demo Data**. Payments in development run in **mock / test mode only**.

---

## Features Implemented (Phases 0–10)

- **Landing Page & Legal Pages**: Premium dark/light theme SaaS UI (blue/violet accents), transparent scoring breakdown, Free / Pro Monthly (₹199) / Pro Annual (₹1,499) pricing, FAQ, cookie consent banner, Privacy Policy & Terms templates, Contact page, `robots.txt`, and `sitemap.xml`.
- **Auth & Onboarding**: Registration, login, logout, email verification flow, forgot/reset password, JWT validation, `user`/`admin` RBAC, onboarding wizard (fresher/experienced, education, skills, roles, locations, work mode, expected CTC INR), profile completion %, consent controls, JSON data export, and permanent account deletion.
- **Resume Intelligence**: PDF/DOCX upload with extension/MIME/size (5 MB)/magic-byte validation, SHA-256 duplicate detection, private UUID storage, scanned/malformed PDF warnings, deterministic skill/contact/education/project/cert extraction, confidence scoring, editable skills, and deletion.
- **Job Discovery & Hybrid Matching**: `JobProvider` abstraction (`demo`, `remotive`, `adzuna`), deduplication, expiration handling, search & filters, saved jobs, and explainable hybrid match scoring (35% skills, 30% semantic, 15% experience, 10% education, 10% location).
- **ATS Analysis & AI Coach**: Deterministic heuristic ATS score (clearly labeled), keyword coverage, formatting warnings, skill-gap learning roadmap, grounded bullet rewrites (never fabricates metrics/experience), AI career coach chat + conversation history, and graceful local fallback.
- **Interview Prep & Application Tracker**: Technical, HR, behavioral, and situational prompts across beginner/intermediate/advanced difficulties, evidence-based rubric evaluation, Kanban & list tracker with external-submission honesty guardrail, and CSV export.
- **Billing & Quotas (Test Mode)**: Free (₹0), Pro Monthly (₹199), Pro Annual (₹1,499), server-side order creation, HMAC-SHA256 payment & webhook signature verification, idempotent webhook events, subscription cancel/status, usage bars, and invoice references.
- **Admin Console**: Overview metrics (no private resume content exposed), user list, job source sync triggers, feature flags toggles, audit logs, and error logs.

---

## Quick Start on Windows 11 (PowerShell — No Docker or Paid Keys Required)

### 1. Start the Backend (FastAPI + SQLite dev fallback)

Open **PowerShell Window 1**:

```powershell
cd D:\Jobmtach\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- API Health: `http://localhost:8000/api/v1/health`
- Interactive OpenAPI Docs: `http://localhost:8000/docs`
- Default dev admin account (mock dev mode only): `admin@jobmatch-dev.com` / `ChangeMeAdmin!2026`

### 2. Start the Frontend (Next.js)

Open **PowerShell Window 2**:

```powershell
cd D:\Jobmtach\frontend
npm install
Copy-Item .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### 3. Run Verification Checks

```powershell
# Backend tests & lint
cd D:\Jobmtach\backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check app tests --ignore E501

# Frontend typecheck, lint & production build
cd D:\Jobmtach\frontend
npm run typecheck
npm run lint
npm run build
```

---

## Switching from Mock Mode to Production Services

Edit `backend/.env` (see `.env.example` for all options):

| Variable | Local Dev Default | Production Option |
| --- | --- | --- |
| `AUTH_MODE` | `mock` | `supabase` (requires `SUPABASE_URL`, `SUPABASE_JWT_SECRET`) |
| `DATABASE_URL` | `sqlite:///./jobmatch_dev.db` | `postgresql+psycopg://...` (with `pgvector`) |
| `AI_PROVIDER` | `mock` | `openai` / `custom` (requires `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`) |
| `EMBEDDING_PROVIDER` | `mock` | `sentence_transformers` (install `requirements-ml.txt`) |
| `JOB_PROVIDER` | `demo` | `remotive` or `adzuna` (requires `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`) |
| `BILLING_MODE` | `mock` | `razorpay_test` (requires `rzp_test_*` keys) |

---

## Documentation Index

- [Architecture](docs/ARCHITECTURE.md)
- [Database Design & Schema](docs/DATABASE_DESIGN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [AI Scoring & Fairness](docs/AI_SCORING.md)
- [Security & Privacy](docs/SECURITY.md)
- [Deployment Guide (Vercel + Railway + Supabase)](docs/DEPLOYMENT.md)
- [Test Report](docs/TEST_REPORT.md)
- [Launch Checklist](docs/LAUNCH_CHECKLIST.md)
- [Roadmap](docs/ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
