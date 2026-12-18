# Test and acceptance plan
> CyberLab Specification v2.0. These acceptance cases remain in force; test infrastructure is introduced only in its approved milestone.

Backend unit/integration tests use a dedicated PostgreSQL test database (never `cyberlab`) and fake adapters; frontend API client tests use Node's built-in test runner; Vite production build; browser acceptance is manual. SQLite is allowed only as a copied legacy-import fixture opened read-only. No live VM operations or application-database tests in the default suite. Manual authorized smoke tests are separate. `TEST_DATABASE_URL` and a distinct-role `TEST_MIGRATION_DATABASE_URL` are mandatory; absence is a test failure, never a passing skip.

M05 migration and integration tests create random `m05_test_*` / `m05_migration_*` schemas only inside `cyberlab_test`. The migration owner creates and removes those schemas; the runtime role performs API DML and verifies effective grants. Coverage includes fresh and M03 upgrades, repeat-at-head, legacy row preservation, stable provider identity, FK/asset retention, complete vs partial scans, one-to-one link/unlink, RBAC, job idempotency, actor permission recheck, lease recovery, audit and DDL denial. Provider execution in tests uses a fake adapter only; the Windows host smoke is a separate read-only check and cannot prove a real lifecycle operation.

M06 frontend acceptance runs the API-client and route tests, ESLint, a TypeScript check over configured production JavaScript/JSX source, declarations and Vite configuration, and the Vite build. The application remains JavaScript/JSX; do not report a TypeScript conversion. Live browser workflows require the approved application schema to be migrated and an actual provider configuration; test fixtures are never shown as live records.

## Latest M04–M06 execution evidence (2026-12-18)

- Backend full regression after BUG-M04-002: 92 passed, 13 subtests passed, 0 failures/skips; one Starlette/httpx TestClient deprecation warning. Targeted M04/M05 suite: 59 passed; BUG-M03-001 regression: 9 passed (included in the full suite).
- M05 isolated PostgreSQL module: 16 passed. Coverage includes migration/data retention, least grants, sync partial/empty/concurrent cases, assets/link retention, job concurrency and recovery, permission revocation, and ambiguous provider outcomes.
- Frontend: Node tests 23/23; configured ESLint, full-source ESLint, strict TypeScript check over production JS/JSX, declarations and Vite config, and Vite production build PASS (1602 modules). A clean copy with source/config and package manifests passed `npm ci` (180 packages installed; zero vulnerabilities). An in-place `npm ci` had earlier hit EPERM while the running Vite process held generated files.
- Full source ESLint probe: FAIL on 31 unused imports in two unreferenced legacy pages; active-scope configured lint passes and those legacy pages were not changed.
- Approved application migration advanced `cyberlab` to `20261217_03`; a repeat upgrade was idempotent and existing application data was preserved. The prior authenticated refresh stored 3 VMware observations (`unknown`), 1 stopped VirtualBox observation, and 8 sync runs. BUG-M04-002 post-fix read-only smoke now finds 2 VMware stopped and 1 VMware unknown due to a lock marker; an authenticated app refresh is still pending. The UI/health endpoints return 200. No VM lifecycle action ran.
- Browser checks passed for the observed workflows in M06-ACCEPTANCE.md. Spoken screen-reader review, selected confirmation/error/cleanup interactions, and real VM lifecycle remain NOT RUN. `cyberlab_test` was used for automated PostgreSQL tests; no automated test targets `cyberlab`.
| ID | Test | Expected |
|---|---|---|
| T01 | login valid/invalid/disabled | session or generic rejection; Argon2id verified against PostgreSQL test DB |
| T02 | no session / viewer mutation | 401/403, deny-by-default against PostgreSQL test DB |
| T03 | CSRF / foreign Origin | rejected |
| T04 | user CRUD / duplicate username | validation/conflict |
| T05 | inventory both adapters | four configured entries, real state or unknown |
| T06 | fake start/stop/restart | correct fixed argv, job transitions |
| T07 | malicious identifier/path | rejected before subprocess |
| T08 | timeout/missing executable | failed job, backend responsive |
| T09 | concurrent action | conflict |
| T10 | unregister | inventory only, disk untouched |
| T11 | group/network CRUD | FK and IP uniqueness validation |
| T12 | metrics | real host samples, bounded history |
| T13 | Wazuh JSON fixture | correct normalized alert |
| T14 | duplicate/rotation/partial line | no duplicates or silent loss |
| T15 | collector disconnect | degraded status, retry |
| T16 | policy match | one incident per alert |
| T17 | notification ownership | no cross-user access |
| T18 | WebSocket reconnect | recover missed unread alerts |
| T19 | incident transitions | invalid rejected, history recorded |
| T20 | simulation correlation | unrelated alerts not auto-linked |
| T21 | CSV | filtered, formula-safe |
| T22 | audit | actor/action/result persisted |
| T23 | restart backend | PostgreSQL data survives |
| T24 | frontend build | passes |
| T25 | bootstrap settings / health | non-loopback app host and invalid port rejected before listen; `/api/v1/health` returns only `{"status":"ok"}` over loopback without opening a database connection |
| T26 | Alembic and PostgreSQL schema | clean upgrade/downgrade on dedicated test DB; JSONB, timestamp, FK, unique and index checks pass |
| T27 | SQLite legacy importer | read-only dry-run and copied-file import into PostgreSQL test DB preserve row counts, IDs, audit fields and timestamp meaning; rerun is safely rejected/idempotent |
| T28 | PostgreSQL role and URL safety | application URL is loopback and non-superuser; missing, malformed, or non-local URLs fail safely |
| T29 | Alembic graph and hardening regression | empty isolated schema initializes; revision `20261217_01` upgrades to graph head preserving rows; head rerun is idempotent; unknown revisions, schemas, missing runtime roles and unsupported branch graphs are rejected; effective runtime grants and ownership are verified |
| L01 | approved real VM start/stop each platform | verified observed state |
| L02 | isolated Kali SSH test | real Wazuh alert + toast |
| L03 | analyst incident workflow | resolved/closed with audit |
| L04 | isolation | no route to outside from test network |
Record actual date, environment, expected/actual, pass/fail, evidence path. Targets normal API <2s, notification <=15s after Wazuh alert; report sample count and measured values. Do not mark pending tests passed.
