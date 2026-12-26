# JobMatch AI — System Architecture

> **Status**: Phase 0 Baseline Architecture  
> **Target Audience**: Indian freshers, final-year students, and early-career job seekers  
> **Disclaimer**: JobMatch AI provides decision-support recommendations and heuristic analyses. Match scores, ATS checks, and AI suggestions do not guarantee employment or interview selection.

---

## 1. Environment Audit (Phase 0)

| Item | Result | Notes |
| --- | --- | --- |
| Workspace (`d:\Jobmtach`) | Empty directory | Safe greenfield scaffold; no existing files to preserve |
| OS / Shell | Windows 11 / PowerShell 5.1 | All scripts and README instructions will use Windows PowerShell syntax |
| Node.js | `v18.18.1` | Supports **Next.js 14.2.x / 15.x** (note: Next.js 16 requires Node 20.9+; we pin Next.js `15.x` or `14.2.x` to guarantee compatibility on Node 18.18.1) |
| npm | `9.8.1` | Primary JS package manager unless `pnpm` is available |
| Python | `3.13.15` | Backend FastAPI target; note that some ML wheels (`spacy`, `torch`) have better Windows wheel support on Python 3.11–3.12, so local dev supports mock AI mode without heavy ML installs |
| Git | `2.56.0.windows.1` | Available |

---

## 2. High-Level Architecture

JobMatch AI follows a modular monorepo layout designed for independent deployment of the frontend (**Vercel**) and backend (**Railway**), backed by **PostgreSQL + pgvector** (Supabase Postgres or Railway Postgres) and **Supabase Auth**.

```mermaid
flowchart LR
    User["Job Seeker / Admin (Browser)"] --> Web["Next.js Frontend (Vercel)<br/>TypeScript + Tailwind CSS"]
    Web --> Auth["Supabase Auth<br/>JWT + Email/OAuth"]
    Web --> API["FastAPI Backend (Railway)<br/>REST + OpenAPI + Rate Limiter"]
    API --> AuthVerify["JWT Verifier + RBAC"]
    API --> DB[("PostgreSQL + pgvector<br/>Users, Resumes, Jobs, Matches, Billing")]
    API --> Store["Private Object Storage<br/>(Local dev / Supabase Storage)"]
    API --> AI["AI Service Layer<br/>(Mock or Production Providers)"]
    API --> Jobs["JobProvider Abstraction<br/>(Demo / Adzuna / JSearch / Jooble)"]
    API --> Billing["Razorpay Billing<br/>(Test Mode / Webhook HMAC Verify)"]

    subgraph AI["Reusable AI Modules"]
        RP["ResumeParser (PyMuPDF)"]
        SE["SkillExtractor (spaCy / Mock)"]
        ES["EmbeddingService (Sentence Transformers / Hash-Vec)"]
        JM["JobMatchingEngine (Hybrid Scoring)"]
        ATS["ATSAnalyzer (Heuristic + Rules)"]
        SG["SkillGapAnalyzer"]
        RO["ResumeOptimizer (Configurable LLM)"]
        IG["InterviewGenerator (Configurable LLM)"]
    end
```

---

## 3. Repository Structure

```text
d:\Jobmtach\
├── docs/
│   ├── ARCHITECTURE.md          # This file
│   ├── DATABASE_DESIGN.md       # PostgreSQL + pgvector schema & RLS
│   └── ROADMAP.md               # Phased implementation plan
├── frontend/                    # Next.js (App Router) + TypeScript + Tailwind CSS
│   ├── src/
│   │   ├── app/                 # Routes: landing, auth, dashboard, admin
│   │   ├── components/          # UI primitives, layout, landing, theme
│   │   ├── lib/                 # API client, config, validation, utilities
│   │   └── types/               # Shared TypeScript API types
│   ├── public/                  # Static assets
│   └── package.json             # Pinned dependencies
├── backend/                     # Python FastAPI service (Phase 2+)
│   ├── app/
│   │   ├── api/v1/              # Versioned routers
│   │   ├── core/                # Config, security, rate limiting, logging
│   │   ├── db/                  # SQLAlchemy 2.0 models, session, Alembic migrations
│   │   ├── schemas/             # Pydantic v2 DTOs
│   │   ├── services/
│   │   │   ├── ai/              # Reusable AI modules (8 services)
│   │   │   ├── jobs/            # JobProvider abstraction + demo dataset
│   │   │   ├── billing/         # Razorpay test-mode & usage quota service
│   │   │   └── storage/         # File validation & resume storage adapter
│   │   └── main.py
│   ├── tests/                   # pytest unit & integration tests
│   ├── requirements.txt         # Pinned core dependencies
│   └── requirements-ml.txt      # Optional heavy ML dependencies (PyMuPDF, spaCy, Sentence Transformers)
├── infra/                       # Docker & deployment docs (Phase 9)
├── .env.example                 # Root reference environment template
├── .gitignore
└── README.md                    # Beginner-friendly Windows PowerShell setup guide
```

---

## 4. Reusable AI Service Modules

Every AI capability is isolated behind an interface supporting **Mock Mode** (`AI_PROVIDER=mock`, zero paid API keys, no Docker required) and **Production Mode** (`AI_PROVIDER=openai|gemini|anthropic|custom`).

| Module | Responsibility | Production Implementation | Mock / Dev Mode | Labeling Rule |
| --- | --- | --- | --- | --- |
| `ResumeParser` | Validate PDF bytes/MIME/size, strip unsafe content, extract structured text & sections (education, projects, experience, skills, links) | PyMuPDF (`fitz`) + strict section heuristics | Lightweight PDF text extractor fallback / sample parser | Flags parsing confidence per section |
| `SkillExtractor` | Normalize canonical skills, detect aliases (e.g., `JS` → `JavaScript`, `ReactJS` → `React`), categorize (languages, frameworks, cloud, DB, soft skills) | spaCy `EntityRuler` + curated Indian fresher tech/business taxonomy | Deterministic alias-dictionary matcher | Returns matched evidence spans from resume text |
| `EmbeddingService` | Generate dense vectors for resumes and job descriptions for semantic search | `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dim) | Deterministic local TF-IDF/hash-projection 384-dim vector | Stored with `embedding_model` version tag |
| `JobMatchingEngine` | Combine semantic similarity + structured skill match + experience/role/location alignment | Configurable weighted formula + pgvector cosine similarity | Same formula using in-memory cosine similarity | Exposes exact weight breakdown & evidence; no fabrication |
| `ATSAnalyzer` | Inspect formatting, section completeness, keyword coverage, quantified impact, contact info, file hygiene | Deterministic rule engine + target-role keyword checks | Same deterministic rule engine | Explicitly labeled **Heuristic ATS Score** |
| `SkillGapAnalyzer` | Compare candidate skills against target role / job requirements; prioritize missing skills into a learning roadmap | Gap diff + prerequisite graph + curated free/public learning tracks | Same deterministic engine | Distinguishes *required* vs *preferred* gaps |
| `ResumeOptimizer` | Rewrite bullet points, suggest stronger action verbs, highlight missing keywords **without fabricating experience** | Configurable LLM API with strict grounding prompt | Template-based non-fabricating suggestion generator | Marks suggestions as *AI-assisted draft — verify facts* |
| `InterviewGenerator` | Generate role-specific technical, project-deep-dive, and HR/behavioral interview questions with evaluation rubrics | Configurable LLM API grounded in extracted resume + JD | Curated question bank keyed by role & missing skills | Notes source (LLM vs curated bank) |

### Configurable Match Scoring Formula

Default weights (configurable via environment / admin config, normalized to sum to `1.0`):

```text
match_score =
    w_semantic   (0.35) * cosine_similarity(resume_vec, job_vec)
  + w_skills     (0.40) * weighted_skill_overlap(candidate_skills, required_and_preferred)
  + w_role       (0.10) * title_and_domain_alignment(target_roles, job_title)
  + w_experience (0.10) * fresher_experience_fit(candidate_years, job_min_max_years)
  + w_location   (0.05) * location_or_remote_compatibility(candidate_pref, job_location)
```

> **Fairness & Non-Discrimination Guardrail**: Scoring strictly excludes protected attributes (name, gender, age, caste, religion, marital status, photo, college tier bias, or postal code socioeconomic proxies). Only skills, education degree/field relevance, verified experience/projects, target role, and stated work-location preference are used.

---

## 5. External Provider Abstraction

### Job Data (`JobProvider`)
All listings flow through `BaseJobProvider.search(query, filters, page)`:
- `DemoJobProvider`: Clearly labeled synthetic demo listings (`is_demo = true`, badge shown in UI) tailored to Indian freshers (Bengaluru, Hyderabad, Pune, Chennai, Noida, Gurugram, Mumbai, Remote India; CTC in INR).
- `AdzunaJobProvider` / `RemotiveJobProvider` / custom adapter: Legitimate external APIs plugged in via env vars (`JOB_PROVIDER=demo|adzuna|remotive`). No scraping of restricted sites.

### Authentication
- **Production**: Supabase Auth (`AUTH_MODE=supabase`). Backend validates Supabase JWT signature and `aud`/`iss`, enforces role claims (`user`, `admin`) from the `profiles` table (never trusting client-supplied roles).
- **Local Dev (No Keys)**: Optional mock auth mode (`AUTH_MODE=mock`) using signed HS256 dev JWTs with a clearly marked local-only warning banner. Never enabled in production (`ENV=production` rejects `AUTH_MODE=mock`).

### Payments (Razorpay — Test Mode Only)
- Backend creates Razorpay Orders server-side using authoritative plan pricing in INR paise (`Free: ₹0`, `Pro Monthly: ₹299`, `Pro Quarterly: ₹749` — configurable).
- Checkout verifies `razorpay_order_id | razorpay_payment_id` HMAC-SHA256 signature.
- Webhook endpoint `/api/v1/billing/webhook/razorpay` verifies `X-Razorpay-Signature` against raw request body using `RAZORPAY_WEBHOOK_SECRET`, handles events idempotently via `webhook_events` table, and never grants Pro access from client redirects alone.

---

## 6. Security & Privacy Architecture

1. **Secrets Hygiene**: Zero hardcoded keys. `.env.example` documents every variable. Service-role keys (`SUPABASE_SERVICE_ROLE_KEY`, `RAZORPAY_KEY_SECRET`, `LLM_API_KEY`) exist **only** in the backend environment — never prefixed with `NEXT_PUBLIC_`.
2. **Upload Security**:
   - Accept PDF only (`application/pdf` + `%PDF-` magic byte verification).
   - Configurable max size (default `5 MB`).
   - Random UUID storage keys (never trust user filename); strip path separators.
   - Store privately outside public web root; serve only via authorized endpoints or short-lived signed URLs.
   - Reject encrypted/password-locked or malformed PDFs gracefully.
3. **Authorization (RBAC)**: Every private resource filters by `user_id == current_user.id`. Admin endpoints require `profile.role == 'admin'`.
4. **Rate Limiting**: Per-user and per-IP sliding-window limits on auth, upload, ATS analysis, resume optimizer, and interview generation endpoints (in-memory for dev, Redis-ready interface for prod).
5. **Privacy, Consent & Data Controls (DPDP Act 2023 aligned)**:
   - Explicit consent timestamp stored at onboarding/upload for AI resume processing.
   - One-click JSON data export (`/api/v1/account/export`).
   - Account deletion & hard purge of resumes, embeddings, and personal profile data (`/api/v1/account`).
   - Configurable retention window for inactive unverified accounts and raw resume files.
6. **Input & Output Hardening**: Strict Pydantic validation, parameterized SQLAlchemy queries, CORS allowlist, security headers (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and XSS-safe React rendering (never `dangerouslySetInnerHTML` on AI/user text).
