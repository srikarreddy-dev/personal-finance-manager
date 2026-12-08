# Database recovery rehearsal

## Scope
The recovery job runs only in GitHub Actions, on dedicated PostgreSQL 16 and 18 service containers with synthetic data. No production, Neon, or historical SQLite credentials or data are used. It refuses other database URLs. The workflow does not publish backup artifacts.

## Checks
- Upgrade the actual Alembic migration on a fresh service and check schema drift.
- Attempt a synthetic failing Alembic revision using a temporary copy of the migration directory. Confirm the probe table is absent and the original revision remains current.
- Insert synthetic user, transaction, budget, goal and savings ledger records into the disposable CI database.
- Use matching-major-version pg_dump and pg_restore to restore into a separate database in the same disposable container.
- Compare revision, representative financial values, exact ledger balance and trigger presence; attempt an update and confirm the restored trigger rejects it.
- Discard the runner's databases and temporary archive with the runner.

## Release gates
A green CI job validates the logical backup/restore and migration rollback mechanism in CI. It is not a backup of Neon and does not establish a production recovery time or recovery point objective. Before accepting real user data, run a controlled Neon-specific recovery rehearsal on a separate synthetic-data environment, define retention, encrypted off-provider backups, recovery targets, access and alerting, and close the historical database incident with the owner. Never restore over production without explicit authorization.
