# Cloud deployment checklist

- [x] Confirm CI is green at recovery commit b1cb14a (rerun for subsequent changes).
- [ ] Review Alembic operations before using any cloud database.
- [x] Create a separate Neon staging branch and independent synthetic recovery lab; never use production.
- [x] Verify fresh install, failed migration rollback and logical backup/restore in disposable GitHub CI.
- [x] Verify native Neon snapshot restoration in the synthetic recovery lab (equivalent SQL, restored financial values and trigger presence).
- [ ] Independently verify staging using the actual Alembic CLI and confirm schema parity.
- [ ] Confirm protected historical SQLite databases remain untouched.
- [ ] Close the documented database incident through owner review.
- [ ] Configure encrypted Render variables and exact allowed host/CORS origins. Use staging endpoint only, with EXPECTED_DATABASE_HOST and EXPECTED_DATABASE_NAME set independently; startup performs no migrations.
- [ ] Deploy API and verify liveness/readiness.
- [ ] Configure Vercel VITE_API_URL and deploy the frontend.
- [ ] Test registration, login, owner isolation, Decimal arithmetic, budgets, savings ledger, and logout.
- [ ] Verify backup restore and retention.
- [ ] Configure shared rate limiting, alerting, and monitoring.
- [ ] Review privacy, terms, data export/deletion, and support process.
- [ ] Obtain explicit owner approval before production migration or importing real financial data.

No production database should be connected to CI or used as a test target.
