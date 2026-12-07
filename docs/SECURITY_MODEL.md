# Security model

## Data isolation
Every transaction, budget, and goal query is scoped to the authenticated user. Goal entries are reachable only through an owner-scoped goal lookup. Foreign resources return 404.

## Authentication
Passwords are hashed with Argon2. Access tokens are signed JWTs with issuer, issued-at, and expiry claims. Login failures are counted against a SHA-256 hash of normalized email and throttled after five failures in fifteen minutes.

## Financial data
Amounts use PostgreSQL NUMERIC(14,2) and Python Decimal. Positive-amount and enum checks are enforced in the database. Savings entries are append-only: a PostgreSQL trigger rejects updates and deletes. Goals with ledger entries cannot be deleted.

## Transport and browser protections
Remote PostgreSQL connections require TLS. Production disables interactive API docs, validates allowed hosts, restricts CORS to configured origins, and emits security headers. Hosting providers must enforce HTTPS at the edge.

## Known gaps before production
Shared API-wide rate limiting and bot protection; account recovery, email verification, MFA/passkeys, session revocation; audit events; backup retention and restore drills; monitoring, alerting and incident response; privacy/terms and user export/deletion flows; external security and accessibility reviews. The historical database incident remains unresolved.
