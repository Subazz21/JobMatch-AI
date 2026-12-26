# JobMatch AI — Database Design (PostgreSQL + pgvector)

> **Engine**: PostgreSQL 15+ with `pgvector` extension  
> **ORM & Migrations**: SQLAlchemy 2.0 + Alembic (Phase 3)  
> **Local Dev Fallback**: SQLite mode (JSON-serialized vectors + Python cosine similarity) so Phase 2/3 can run on Windows without Docker before switching to PostgreSQL + pgvector.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    PROFILES ||--o{ RESUMES : owns
    PROFILES ||--o{ JOB_MATCHES : receives
    PROFILES ||--o{ APPLICATIONS : tracks
    PROFILES ||--o{ SAVED_JOBS : bookmarks
    PROFILES ||--o{ SUBSCRIPTIONS : holds
    PROFILES ||--o{ USAGE_LOGS : consumes
    PROFILES ||--o{ INTERVIEW_SESSIONS : practices
    PROFILES ||--o{ AUDIT_LOGS : generates

    RESUMES ||--o{ ATS_REPORTS : analyzed_by
    RESUMES ||--o{ SKILL_GAP_REPORTS : produces
    RESUMES ||--o{ RESUME_OPTIMIZATIONS : improved_by

    JOBS ||--o{ JOB_MATCHES : scored_in
    JOBS ||--o{ APPLICATIONS : applied_to
    JOBS ||--o{ SAVED_JOBS : saved_as
    JOBS ||--o{ SKILL_GAP_REPORTS : benchmarked_by
    JOB_SOURCES ||--o{ JOBS : supplies

    SUBSCRIPTION_PLANS ||--o{ SUBSCRIPTIONS : defines
    PAYMENT_ORDERS ||--o| SUBSCRIPTIONS : activates
```

---

## 2. Tables & Key Columns

### `profiles`
Stores application user state linked to Supabase Auth `auth.users.id`.
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `UUID PK` | Matches Supabase `auth.users.id` (or generated UUID in mock auth) |
| `email` | `VARCHAR(255) UNIQUE NOT NULL` | Normalized lowercase |
| `full_name` | `VARCHAR(160)` | User display name (excluded from match scoring) |
| `role` | `VARCHAR(20) NOT NULL DEFAULT 'user'` | `'user'` \| `'admin'` |
| `education` | `JSONB` | `{ degree, branch, college, graduation_year, cgpa }` |
| `skills` | `JSONB NOT NULL DEFAULT '[]'` | Normalized skill strings |
| `experience_years` | `NUMERIC(4,1) DEFAULT 0` | `0.0` for freshers |
| `preferred_locations` | `JSONB NOT NULL DEFAULT '[]'` | e.g., `["Bengaluru", "Remote India"]` |
| `target_roles` | `JSONB NOT NULL DEFAULT '[]'` | e.g., `["Software Engineer", "Data Analyst"]` |
| `onboarding_completed` | `BOOLEAN NOT NULL DEFAULT FALSE` | Gates dashboard onboarding checklist |
| `ai_consent_at` | `TIMESTAMPTZ` | Explicit consent for resume AI processing |
| `retention_opt_in` | `BOOLEAN NOT NULL DEFAULT TRUE` | Privacy preference |
| `deleted_at` | `TIMESTAMPTZ` | Soft-delete marker prior to hard purge job |
| `created_at` / `updated_at` | `TIMESTAMPTZ NOT NULL` | Audit timestamps |

### `resumes`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `UUID PK` | |
| `user_id` | `UUID FK -> profiles(id) ON DELETE CASCADE` | Indexed |
| `original_filename` | `VARCHAR(255) NOT NULL` | Sanitized display name only |
| `storage_key` | `VARCHAR(512) NOT NULL UNIQUE` | Random UUID key in private bucket |
| `mime_type` | `VARCHAR(100) NOT NULL` | Must be `application/pdf` |
| `file_size_bytes` | `INTEGER NOT NULL` | Enforced max (`5 MB`) |
| `sha256_hash` | `CHAR(64) NOT NULL` | Integrity & duplicate detection |
| `extracted_text` | `TEXT` | Plain text extracted by `ResumeParser` |
| `parsed_json` | `JSONB` | Structured education, skills, projects, experience, links |
| `extracted_skills` | `JSONB NOT NULL DEFAULT '[]'` | Canonical skill list with evidence spans |
| `embedding` | `vector(384)` | pgvector column (HNSW index for cosine search) |
| `embedding_model` | `VARCHAR(100)` | e.g., `all-MiniLM-L6-v2` or `mock-hash-384` |
| `is_primary` | `BOOLEAN NOT NULL DEFAULT FALSE` | Active resume for matching |
| `created_at` | `TIMESTAMPTZ NOT NULL` | |

### `job_sources`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `UUID PK` | |
| `provider_key` | `VARCHAR(60) UNIQUE NOT NULL` | `'demo'`, `'adzuna'`, `'remotive'`, etc. |
| `display_name` | `VARCHAR(120) NOT NULL` | |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | Controlled via Admin dashboard |
| `is_demo` | `BOOLEAN NOT NULL DEFAULT FALSE` | Marks synthetic demo feeds |
| `last_synced_at` | `TIMESTAMPTZ` | |
| `config_meta` | `JSONB NOT NULL DEFAULT '{}'` | Non-secret metadata only |

### `jobs`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `UUID PK` | |
| `source_id` | `UUID FK -> job_sources(id)` | |
| `external_id` | `VARCHAR(255)` | Unique per source for idempotent sync |
| `is_demo` | `BOOLEAN NOT NULL DEFAULT FALSE` | **UI MUST display Demo badge when true** |
| `title` | `VARCHAR(255) NOT NULL` | Indexed |
| `company` | `VARCHAR(200) NOT NULL` | |
| `location` | `VARCHAR(180) NOT NULL` | e.g., `Bengaluru, Karnataka` |
| `work_mode` | `VARCHAR(30) NOT NULL` | `'onsite'` \| `'hybrid'` \| `'remote'` |
| `employment_type` | `VARCHAR(40) NOT NULL` | `'full_time'` \| `'internship'` \| `'contract'` |
| `experience_min` | `NUMERIC(4,1) DEFAULT 0` | |
| `experience_max` | `NUMERIC(4,1)` | |
| `salary_min_inr` | `INTEGER` | Annual CTC in INR (nullable) |
| `salary_max_inr` | `INTEGER` | Annual CTC in INR (nullable) |
| `description` | `TEXT NOT NULL` | Plain sanitized description |
| `required_skills` | `JSONB NOT NULL DEFAULT '[]'` | Normalized canonical skills |
| `preferred_skills` | `JSONB NOT NULL DEFAULT '[]'` | Nice-to-have skills |
| `apply_url` | `VARCHAR(1024)` | Validated `https://` URL (null for demo) |
| `embedding` | `vector(384)` | pgvector cosine index |
| `embedding_model` | `VARCHAR(100)` | |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | |
| `posted_at` | `TIMESTAMPTZ` | |
| `created_at` | `TIMESTAMPTZ NOT NULL` | |

### `job_matches`
Caches transparent match score breakdowns per `(user_id, resume_id, job_id)`.
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `UUID PK` | |
| `user_id` | `UUID FK -> profiles(id) ON DELETE CASCADE` | |
| `resume_id` | `UUID FK -> resumes(id) ON DELETE CASCADE` | |
| `job_id` | `UUID FK -> jobs(id) ON DELETE CASCADE` | |
| `total_score` | `NUMERIC(5,2) NOT NULL` | `0.00` to `100.00` |
| `breakdown_json` | `JSONB NOT NULL` | `{ semantic, skills, role, experience, location, weights }` |
| `matched_skills` | `JSONB NOT NULL DEFAULT '[]'` | With evidence |
| `missing_skills` | `JSONB NOT NULL DEFAULT '[]'` | Required vs preferred |
| `explanation` | `TEXT NOT NULL` | Human-readable evidence summary |
| `scoring_version` | `VARCHAR(40) NOT NULL` | Tracks weight config version |
| `computed_at` | `TIMESTAMPTZ NOT NULL` | UNIQUE(`resume_id`, `job_id`) |

### `ats_reports`, `skill_gap_reports`, `resume_optimizations`, `interview_sessions`
- **`ats_reports`**: `id`, `user_id`, `resume_id`, `target_role`, `heuristic_score` (`0–100`), `is_heuristic` (`TRUE`), `section_checks` (`JSONB`), `keyword_coverage` (`JSONB`), `recommendations` (`JSONB`), `created_at`.
- **`skill_gap_reports`**: `id`, `user_id`, `resume_id`, `job_id` (nullable), `target_role`, `missing_required` (`JSONB`), `missing_preferred` (`JSONB`), `roadmap` (`JSONB`), `created_at`.
- **`resume_optimizations`**: `id`, `user_id`, `resume_id`, `job_id` (nullable), `provider_used`, `suggestions` (`JSONB` — original vs suggested bullets + grounding warnings), `created_at`.
- **`interview_sessions`**: `id`, `user_id`, `resume_id` (nullable), `job_id` (nullable), `target_role`, `difficulty`, `provider_used`, `questions` (`JSONB` — technical, project, HR + evaluation tips), `created_at`.

### `applications` & `saved_jobs`
- **`applications`**: `id`, `user_id`, `job_id` (nullable if manually added), `company_name`, `role_title`, `status` (`'applied' | 'shortlisted' | 'interview' | 'rejected' | 'offer'`), `applied_date`, `next_follow_up`, `notes`, `salary_expected_inr`, `created_at`, `updated_at`.
- **`saved_jobs`**: `id`, `user_id`, `job_id`, `created_at` — UNIQUE(`user_id`, `job_id`).

### Billing & Quotas (`subscription_plans`, `subscriptions`, `payment_orders`, `webhook_events`, `usage_logs`)
- **`subscription_plans`**: `code` (`'free' | 'pro_monthly' | 'pro_quarterly'`), `name`, `price_inr_paise`, `interval`, `limits_json` (e.g., ATS checks/month, resume uploads, optimizations, interview gens).
- **`subscriptions`**: `id`, `user_id`, `plan_code`, `status` (`'active' | 'cancelled' | 'expired' | 'past_due'`), `current_period_start`, `current_period_end`, `razorpay_subscription_id`, `updated_at`.
- **`payment_orders`**: `id`, `user_id`, `plan_code`, `amount_inr_paise`, `currency` (`'INR'`), `razorpay_order_id UNIQUE`, `razorpay_payment_id`, `status` (`'created' | 'paid' | 'failed'`), `verified_at`, `created_at`.
- **`webhook_events`**: `id`, `provider` (`'razorpay'`), `event_id UNIQUE`, `event_type`, `signature_verified`, `payload_json`, `processed_at` (prevents replay/double-activation).
- **`usage_logs`**: `id`, `user_id`, `feature_key` (`'ats_check' | 'resume_parse' | 'optimize' | 'interview'`), `period_ym` (`'2026-12'`), `units`, `provider_used`, `created_at`.

### `audit_logs`
- `id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `ip_hash`, `meta_json`, `created_at`.

---

## 3. Indexes & Performance Strategy

- `pgvector` HNSW indexes on `resumes.embedding` and `jobs.embedding` using `vector_cosine_ops`.
- B-tree indexes on `profiles(email)`, `resumes(user_id, is_primary)`, `jobs(is_active, work_mode, posted_at DESC)`, `applications(user_id, status)`, `usage_logs(user_id, feature_key, period_ym)`.
- GIN indexes on `jobs.required_skills` and `resumes.extracted_skills` for fast JSONB containment queries.
- Unique constraints on `saved_jobs(user_id, job_id)`, `job_matches(resume_id, job_id)`, `webhook_events(event_id)`, and `jobs(source_id, external_id)`.

---

## 4. Row-Level Security (RLS) Policy Plan (Supabase Postgres)

When deployed on Supabase, RLS is enabled on every user-owned table:
- `profiles`: `id = auth.uid()` for SELECT/UPDATE; admins via service role on backend.
- `resumes`, `ats_reports`, `skill_gap_reports`, `resume_optimizations`, `interview_sessions`, `job_matches`, `applications`, `saved_jobs`, `subscriptions`, `payment_orders`, `usage_logs`: `user_id = auth.uid()`.
- `jobs`, `job_sources`, `subscription_plans`: read-only for authenticated/anon active rows; write restricted to backend service role / admin.
- `webhook_events`, `audit_logs`: backend service role only.

---

## 5. Data Retention & Deletion Policy

- **Account deletion**: Triggers cascade delete on `profiles` and removes physical PDF objects from storage, revokes auth session, and writes an anonymized audit event (`actor_user_id = NULL`).
- **Retention**: Users can delete any individual resume at any time; associated embeddings and ATS reports cascade immediately.
