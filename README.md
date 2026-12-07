# Zero to Freedom

A cloud-first personal finance application designed to help people understand cash flow, build budgets, and make progress toward savings goals.

## Product status

The original Python CLI project remains preserved on main. The cloud-first application is being developed on cloud-first-v1. This branch is not production-ready until CI, Neon migration rehearsal, restore testing, deployment configuration, and live smoke tests pass.

## Architecture

- Frontend: React, TypeScript, Vite; Vercel deployment configuration.
- API: FastAPI, SQLAlchemy 2, Pydantic; Docker deployment configuration for Render.
- Database: Managed PostgreSQL (Neon recommended); Psycopg 3 and Alembic.
- Authentication: Argon2 password hashing and short-lived JWT bearer tokens.
- Money: PostgreSQL NUMERIC(14,2) and Python Decimal.
- Tests: GitHub Actions PostgreSQL service with a uniquely named temporary schema.

## Implemented features

Account registration and sign-in; owner-scoped transaction CRUD; monthly budgets; cash-flow and expense-category analytics; savings goals; append-only savings ledger; login failure throttling; TLS-required remote PostgreSQL; CORS allow-list; trusted-host validation; security headers.

## Cloud setup (no local PostgreSQL)

1. Create a Neon PostgreSQL project. Use its pooled URL for DATABASE_URL and its direct URL for MIGRATION_DATABASE_URL. Require TLS. Never place credentials in Git.
2. Deploy the backend from this repository using Render Blueprint. Set DATABASE_URL, MIGRATION_DATABASE_URL, and CORS_ORIGINS as encrypted environment variables. Review the migration and Neon target before the first deploy.
3. Deploy the frontend to Vercel. Set VITE_API_URL to the Render API URL.
4. Set backend CORS_ORIGINS to the exact Vercel production origin and ALLOWED_HOSTS to the exact API hostname.
5. Verify health endpoints, register a test account, confirm isolation with a second account, and inspect logs. Do not import real financial records until the database incident review and restore procedure are formally closed.

## CI testing

GitHub Actions starts a disposable PostgreSQL 16 service on the hosted runner. The isolated, ephemeral CI service uses trust authentication only inside that runner; it contains no real user data and is destroyed after the job. Tests reject non-PostgreSQL URLs and databases other than finance_ci, create a random schema, and drop only that schema. CI never uses Neon credentials.

The three protected historical SQLite databases are out of scope and must not be opened, queried, backed up, migrated, or modified.

## Security and operational caveats

Use a unique production JWT secret. Enable MFA on provider accounts. Configure backups and restore drills before onboarding users. Shared API-wide rate limiting, monitoring, account recovery, email verification, audit events, privacy/terms, data export/deletion, and external security review remain outstanding. Free hosting plans can sleep or change limits. The historical database incident remains unresolved.

## API overview

POST /auth/register, POST /auth/token, GET /auth/me
GET|POST /transactions, GET|PUT|DELETE /transactions/{id}
GET|POST /budgets, PUT|DELETE /budgets/{id}
GET|POST /goals, GET|PUT|DELETE /goals/{id}
GET|POST /goals/{id}/entries
GET /analytics/summary
GET /health/live, GET /health/ready

Interactive API docs are enabled only outside production.
