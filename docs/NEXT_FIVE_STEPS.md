# Five-step development batch

1. API admission: bounded in-flight requests, two concurrent expensive authentication operations, 64 KiB body limit, ten-second request body timeout. Process-local only, not distributed rate limiting or DDoS mitigation. The existing database account lock remains. Health requests remain exempt. Edge proxy and distributed quotas remain release gates.
2. Password changes: current password required, per-account throttling, HMAC credential binding, revoke existing sessions after a change. The new token format requires reauthentication at rollout. No schema changes.
3. Recovery: reviewed design only. Email ownership is not verified yet. Self-service recovery remains disabled until secure delivery and verified email challenges can be implemented.
4. Monthly reports: owner-scoped exact-decimal income, expenses, cash flow, budget limits, spent, remaining and unbudgeted expenses. Multiple reads are not an atomic snapshot. No bank-balance claims.
5. CSV export: month-scoped, owner-only, 10,000-row cap, decimal amounts, escaped spreadsheet formula-like user text. Includes no credential data. Private download; JSON export remains available.

New backend regressions and browser journey extensions are committed for verification. Do not deploy until green CI. Existing staging data and legacy databases are not touched. Roll out API before frontend; older sessions must sign in again. No paid provider or schema migration introduced.
