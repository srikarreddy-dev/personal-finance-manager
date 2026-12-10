# Security model

## Data isolation
Every transaction, budget, and goal query is scoped to the authenticated user. Goal entries are reachable only through an owner-scoped goal lookup. Foreign resources return 404.

## Authentication
Passwords are hashed with Argon2. Access tokens are signed JWTs with issuer, issued-at, and expiry claims. Login failures are counted against a SHA-256 hash of normalized email and throttled after five failures in fifteen minutes. PostgreSQL transaction-scoped advisory locks serialize attempts against the same normalized account; unsuccessful unknown-account attempts perform a dummy Argon2 verification, which reduces password-verification timing differences but does not guarantee indistinguishable response times. Successful login clears failures. The 429 response carries a conservative Retry-After of 900 seconds. This is account-based protection, not API-wide or distributed IP-based throttling.

## Financial data
Amounts use PostgreSQL NUMERIC(14,2) and Python Decimal. Positive-amount and enum checks are enforced in the database. Savings entries are append-only: a PostgreSQL trigger rejects updates and deletes. Goals with ledger entries cannot be deleted.

## Transport and browser protections
Remote PostgreSQL connections require TLS. Production disables interactive API docs, validates allowed hosts, restricts CORS to configured origins, and emits security headers. Hosting providers must enforce HTTPS at the edge.

## Known gaps before production
Shared API-wide rate limiting and bot protection; account recovery, email verification, MFA/passkeys, session revocation; audit events; backup retention and restore drills; monitoring, alerting and incident response; privacy/terms and user export/deletion flows; external security and accessibility reviews. The historical database incident remains unresolved.

## Verification gates
CI runs concurrent login regressions on isolated PostgreSQL 16 and 18, a strict Python requirements audit, npm audit, and the browser journey. Python audit findings must be reviewed and remediated before deployment. The audit tool is installed in a separate CI job; its version and resolved dependencies are not yet locked. No schema migration is required for the new per-account lock.

## Data portability and financial query safeguards
The owner-only account export provides JSON with Decimal strings, account metadata, transactions, budgets, goals, and ledger entries. It never includes password hashes or tokens, rejects unauthenticated requests, and limits each collection to 10,000 rows. It is not an atomic database snapshot or a replacement for tested backups. Keep downloaded exports private. Date-range queries use stable ordering and the existing owner/date index; goal mutations lock the parent goal. Production configuration rejects wildcard CORS origins and extra database URL connection options; loopback HTTP is allowed only for the existing CI smoke-test configuration. No schema migration is introduced.
