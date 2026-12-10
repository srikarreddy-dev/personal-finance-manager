# Dependency security review

Baseline: GitHub Actions run 48647059926 completed successfully on commit b799888fe4ee41af164cd3938fc97a8fd4b628e7. The isolated Chromium acceptance journey passed. Backend: 11 tests passed on PostgreSQL 18, rounded line coverage 91%. Failed migration rollback and logical recovery passed.

The npm audit in that run reported four affected dependency entries (one moderate and three high) related to two advisory chains:

- GHSA-67mh-4wv8-2f99: esbuild development-server origin handling, via Vite.
- GHSA-7mvr-c777-76hp: Playwright browser-download certificate verification, via @playwright/test.

Remediation: update Vite from 6.1.0 to 6.4.6 and @playwright/test from 1.51.1 to 1.66.0, following the exact versions recommended by the recorded audit. These are targeted upgrades rather than an unrestricted npm audit fix --force.

Release checks: fail CI if npm audit reports moderate or more severe vulnerabilities, compile the frontend, and repeat the Chromium acceptance journey against the disposable PostgreSQL service. Do not deploy an unverified revision to the staging site's primary domain.

The new versions require CI verification. The earlier browser-test success does not certify these newer dependencies. An npm audit is not a complete security assessment: Python dependency review, lockfile reproducibility, authentication hardening, public staging verification, and production security/incident gates remain outstanding. No real financial data is needed for any of these tests.
