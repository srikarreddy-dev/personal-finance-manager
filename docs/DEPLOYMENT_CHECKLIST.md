# Cloud deployment checklist

- [ ] Confirm CI is green on cloud-first-v1.
- [ ] Review Alembic operations before using any cloud database.
- [ ] Create a separate Neon branch/database for migration rehearsal; never use production.
- [ ] Test fresh install, upgrade, failed migration, backup, and restore on disposable cloud data.
- [ ] Confirm protected historical SQLite databases remain untouched.
- [ ] Close the documented database incident through owner review.
- [ ] Configure encrypted Render variables and exact allowed host/CORS origins.
- [ ] Deploy API and verify liveness/readiness.
- [ ] Configure Vercel VITE_API_URL and deploy the frontend.
- [ ] Test registration, login, owner isolation, Decimal arithmetic, budgets, savings ledger, and logout.
- [ ] Verify backup restore and retention.
- [ ] Configure shared rate limiting, alerting, and monitoring.
- [ ] Review privacy, terms, data export/deletion, and support process.
- [ ] Obtain explicit owner approval before production migration or importing real financial data.

No production database should be connected to CI or used as a test target.
