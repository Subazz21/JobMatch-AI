# Production Launch Checklist

- [ ] Replace all dev secrets (`JWT_SECRET_KEY`, `SUPABASE_JWT_SECRET`, DB password).
- [ ] Switch `AUTH_MODE=supabase` and verify Google OAuth callback URLs + email verification SMTP.
- [ ] Migrate database to PostgreSQL + `pgvector` via `alembic upgrade head` and enable daily automated backups.
- [ ] Replace `localStorage` JWT storage with `HttpOnly; Secure; SameSite=Lax` cookies / Supabase SSR auth helpers.
- [ ] Replace in-memory rate limiter with Redis.
- [ ] Add malware scanning (ClamAV or storage webhook scanner) for uploaded PDFs/DOCX.
- [ ] Configure real job provider (`adzuna` / `remotive`) and disable demo seed in production.
- [ ] Complete Razorpay KYC, test webhooks over HTTPS, and replace test keys only after verification.
- [ ] Review `Privacy Policy`, `Terms of Service`, and `Contact` email with legal counsel.
- [ ] Set up error monitoring (e.g. Sentry) and uptime alerts on `/api/v1/health` and `/api/v1/ready`.
- [ ] Upgrade Node.js in CI/production to Node 20+ LTS (already set in `frontend/Dockerfile` and `.github/workflows/ci.yml`).
- [ ] Run Playwright E2E smoke tests against staging before flipping DNS.
