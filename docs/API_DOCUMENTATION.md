# JobMatch AI — API Documentation

Base URL (local): `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`  
OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`

## Authentication
Pass `Authorization: Bearer <access_token>` on all protected routes.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Liveness probe |
| `GET` | `/ready` | Public | Readiness probe (DB + active providers + weights) |
| `GET` | `/auth/providers` | Public | Auth mode & OAuth availability |
| `POST` | `/auth/register` | Public | Register new user |
| `POST` | `/auth/login` | Public | Issue JWT token |
| `POST` | `/auth/logout` | User | Stateless logout |
| `POST` | `/auth/verify-email` | Public | Verify email token |
| `POST` | `/auth/forgot-password` | Public | Issue password reset token |
| `POST` | `/auth/reset-password` | Public | Set new password |
| `GET` | `/auth/me` | User | Current profile + billing summary |
| `PATCH` | `/auth/me` | User | Update profile, onboarding & privacy prefs |
| `GET` | `/auth/export` | User | Export user data as JSON |
| `DELETE` | `/auth/account` | User | Permanently delete account & resumes |
| `GET` | `/resumes` | User | List user resumes |
| `POST` | `/resumes/upload` | User | Upload PDF/DOCX (max 5 MB), validate & parse |
| `GET` | `/resumes/{id}` | User | Get parsed resume details |
| `PATCH` | `/resumes/{id}` | User | Edit extracted skills / set primary |
| `GET` | `/resumes/{id}/download` | User | Authorized file download |
| `DELETE` | `/resumes/{id}` | User | Delete resume & stored file |
| `GET` | `/jobs` | Optional | Search, filter, paginate jobs |
| `GET` | `/jobs/recommendations` | User | Ranked personalized matches |
| `GET` | `/jobs/{id}` | Optional | Job details + match breakdown |
| `POST` | `/jobs/{id}/save` | User | Toggle saved bookmark |
| `POST` | `/assistant/ats/analyze` | User | Heuristic ATS analysis, roadmap & bullet suggestions |
| `GET` | `/assistant/ats/reports` | User | List ATS report history |
| `POST` | `/assistant/chat` | User | Grounded AI career assistant chat |
| `GET` | `/assistant/conversations` | User | Chat history |
| `GET` | `/interviews` | User | List interview sessions |
| `POST` | `/interviews` | User | Generate tailored interview questions |
| `POST` | `/interviews/{id}/answer` | User | Submit answer for rubric evaluation |
| `GET` | `/applications` | User | List tracked applications |
| `POST` | `/applications` | User | Add application (requires confirmation for applied+) |
| `PATCH` | `/applications/{id}` | User | Update status/notes/dates |
| `DELETE` | `/applications/{id}` | User | Delete application |
| `GET` | `/applications/export/csv` | User | Export applications CSV |
| `GET` | `/billing/plans` | Public | List Free / Pro Monthly / Pro Annual |
| `GET` | `/billing/me` | User | Subscription, usage & payment history |
| `POST` | `/billing/orders` | User | Create authoritative server-side payment order |
| `POST` | `/billing/verify` | User | Verify HMAC-SHA256 payment signature |
| `POST` | `/billing/cancel` | User | Cancel active subscription |
| `POST` | `/billing/webhook/razorpay` | Webhook | HMAC-verified idempotent webhook handler |
| `GET` | `/admin/overview` | Admin | Platform metrics (no resume content) |
| `GET` | `/admin/users` | Admin | User management list |
| `PATCH` | `/admin/users/{id}` | Admin | Update user role / active status |
| `GET` | `/admin/plans` | Admin | List plan configs |
| `PATCH` | `/admin/plans/{code}` | Admin | Edit plan pricing / limits |
| `GET` | `/admin/job-sources` | Admin | Job sources & sync logs |
| `POST` | `/admin/job-sources/{key}/sync` | Admin | Trigger source sync |
| `GET` | `/admin/flags` | Admin | List feature flags |
| `PATCH` | `/admin/flags/{key}` | Admin | Toggle feature flag |
| `GET` | `/admin/audit-logs` | Admin | Sensitive operation audit logs |
| `GET` | `/admin/errors` | Admin | Logged runtime errors |
