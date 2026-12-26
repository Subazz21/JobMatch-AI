# Security & Privacy Controls

## Implemented Controls

1. **Secrets Hygiene**: Zero hardcoded production credentials. All secrets (`JWT_SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `RAZORPAY_KEY_SECRET`, `LLM_API_KEY`) live only in backend env vars — never prefixed with `NEXT_PUBLIC_`.
2. **Production Mode Guard**: `Settings` rejects `AUTH_MODE=mock`, `BILLING_MODE=mock`, default JWT secrets, and missing `SUPABASE_JWT_SECRET` when `APP_ENV=production`.
3. **Password & Token Security**: Passwords hashed via stdlib `scrypt` with random salt and constant-time comparison (`hmac.compare_digest`). JWT verification checks audience and signature.
4. **Upload Security**: Accepts PDF and DOCX only, enforces 5 MB max size, checks MIME type + magic bytes (`%PDF-` / `PK\x03\x04`), stores under random UUID keys outside the web root, and blocks path traversal.
5. **Authorization & Isolation**: All private endpoints scope queries by `user_id == current_user.id`. Admin routes require `role == 'admin'`.
6. **Payment Integrity**: Server-side order creation with authoritative pricing; HMAC-SHA256 verification on both checkout callback and webhook; idempotent `webhook_events` deduplication; test-key prefix enforcement (`rzp_test_*`).
7. **Rate Limiting & Headers**: Sliding-window per-user/IP limits on auth, uploads, and AI endpoints. Security headers (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`) applied on both frontend and backend.
8. **DPDP Act 2023 Alignment**: Explicit consent recorded, JSON data export (`/api/v1/auth/export`), permanent account & resume hard delete (`/api/v1/auth/account`), cookie notice banner, and exclusion of resume contents from admin analytics.

## Known Limitations (Pre-Launch Items)

- Rate limiter is in-memory per process; replace with Redis when horizontally scaling multiple backend replicas.
- Auth JWTs are stored in browser `localStorage` for local simplicity; switch to `HttpOnly; Secure; SameSite=Lax` cookies or Supabase SSR cookie sessions before public launch.
- Virus/malware scanning (e.g. ClamAV) is recommended for uploaded files at public scale.
- Password reset / email verification uses mock dev tokens until SMTP/Supabase Auth email templates are configured.
