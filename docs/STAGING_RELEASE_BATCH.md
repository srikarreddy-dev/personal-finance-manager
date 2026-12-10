# Staging release batch

Ten workstreams selected for this batch:

1. Python dependency remediation (FastAPI, Starlette, PyJWT, multipart, pytest, test HTTP client).
2. Strict deployment configuration validation (exact CORS origins, hostname allowlist, URL options, token lifetime).
3. Parent-goal locking for update and deletion.
4. Exact zero-balance formatting and stable savings-ledger ordering.
5. Single-query monthly summaries and indexed reporting date ranges.
6. Stable transaction ordering and API offset pagination (UI still shows the latest 100).
7. Trim and reject blank category/goal names and validate reporting year boundaries.
8. Authenticated account export in JSON, with a size limit and a browser download control.
9. Keyboard focus, Escape dismissal, accessible dialog labeling, visible focus, mobile form improvements.
10. Regression and release verification: owner isolation, decimals, report boundaries, pagination, input rejection, configuration, download and keyboard checks; pinned Python audit tool.

## Evidence and limitations
The Python requirements audit for commit 125d7f6 returned “No known vulnerabilities found” (run 48651547654). That run failed on two Ruff line-length findings, addressed in the follow-up. It did not establish that the upgraded backend functions correctly. The new code needs green CI on the exact head, including PostgreSQL 16/18 and Chromium, before manual staging deployment. The export depends on both the new API and frontend; deploy the verified backend first and then the frontend. No new database schema, hosting resource, or real data import is required.

The export is bounded, not atomic, and is not a backup; user account deletion, verified recovery email/MFA, broader abuse prevention, dependency lockfiles, full accessibility assessment, recovery policy, and historical incident closure remain production gates. No production deployment or historical database access is authorized.
