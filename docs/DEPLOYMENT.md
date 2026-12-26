# Deployment Guide — Vercel, Railway, Supabase & Razorpay

> Do **not** deploy publicly or activate live payments until every item in `LAUNCH_CHECKLIST.md` is verified.

## 1. Database (PostgreSQL + pgvector)
- Provision Supabase Postgres or Railway Postgres with `pgvector` enabled.
- Run:
  ```powershell
  alembic upgrade head
  ```
- Note: `0001_initial_schema.py` runs `CREATE EXTENSION IF NOT EXISTS vector` on PostgreSQL automatically.

## 2. Backend (Railway)
- Connect repository; set root directory to `backend/` (uses `backend/Dockerfile` + `backend/railway.json`).
- Configure environment variables:
  - `APP_ENV=production`
  - `AUTH_MODE=supabase`
  - `DATABASE_URL=postgresql+psycopg://...`
  - `SUPABASE_URL`, `SUPABASE_JWT_SECRET`, `SUPABASE_SERVICE_ROLE_KEY`
  - `CORS_ORIGINS=https://your-domain.vercel.app`
  - `BILLING_MODE=razorpay_test` (switch to live only after KYC + approval)
  - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
  - `JOB_PROVIDER=adzuna` (with keys) or `remotive`
- Healthcheck path: `/api/v1/health`.

## 3. Frontend (Vercel)
- Connect repository; set root directory to `frontend/` (uses `frontend/vercel.json`).
- Set public env vars only:
  - `NEXT_PUBLIC_APP_URL=https://your-domain.vercel.app`
  - `NEXT_PUBLIC_API_URL=https://your-backend.up.railway.app/api/v1`
  - `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`

## 4. Rollback Procedure
- Vercel: promote previous deployment from dashboard.
- Railway: roll back service deployment; if schema migration rollback is needed, run `alembic downgrade -1` **only after taking a verified database snapshot**.
- Backup: enable daily automated Postgres backups in Supabase/Railway and test restoration into staging monthly.
