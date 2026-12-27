# Test and acceptance plan
> CyberLab Specification v2.0. These acceptance cases remain in force; test infrastructure is introduced only in its approved milestone.

Backend unit/integration tests use a dedicated PostgreSQL test database (never `cyberlab`) and fake adapters; frontend API client tests use Node's built-in test runner; Vite production build; browser acceptance is manual. SQLite is allowed only as a copied legacy-import fixture opened read-only. No live VM operations or application-database tests in the default suite. Manual authorized smoke tests are separate. `TEST_DATABASE_URL` and a distinct-role `TEST_MIGRATION_DATABASE_URL` are mandatory; absence is a test failure, never a passing skip.

M05 migration and integration tests create random `m05_test_*` / `m05_migration_*` schemas only inside `cyberlab_test`. The migration owner creates and removes those schemas; the runtime role performs API DML and verifies effective grants. Coverage includes fresh and M03 upgrades, repeat-at-head, legacy row preservation, stable provider identity, FK/asset retention, complete vs partial scans, one-to-one link/unlink, RBAC, job idempotency, actor permission recheck, lease recovery, audit and DDL denial. Provider execution in tests uses a fake adapter only; the Windows host smoke is a separate read-only check and cannot prove a real lifecycle operation.

M06 frontend acceptance runs the API-client and route tests, ESLint, a TypeScript check over configured production JavaScript/JSX source, declarations and Vite configuration, and the Vite build. The application remains JavaScript/JSX; do not report a TypeScript conversion. Live browser workflows require the approved application schema to be migrated and an actual provider configuration; test fixtures are never shown as live records.

Current live VM lifecycle evidence is recorded separately from fake-adapter regressions. A VMware graceful shutdown may take longer than 30 seconds. Lifecycle CLI timeout is bounded at 90 seconds, the runner hard ceiling at 120 seconds, and the worker lease at 300 seconds. Regression coverage pins these bounds and prevents lease expiry during the bounded stop/wait/start envelope. A real provider timeout remains `uncertain`; never replay it automatically.

## Latest M04–M06 execution evidence (2026-12-18, post-acceptance recheck)

- Backend full regression: **PASS** — `backend/.venv/Scripts/python.exe -B -m pytest -q --tb=short` from `backend`: 100 passed, 0 failed/skipped, 13 subtests passed. One Starlette/httpx TestClient deprecation warning remains. Ruff (`ruff check app tests`), Mypy (`mypy app`), compileall with an external ignored bytecode cache, and Alembic `--verify-head` all passed; the database head is `20261218_01`.
- Read-only `cyberlab` integrity review: **PASS** — all 16 table counts were readable through the restricted runtime role; foreign-key orphans, invalid manual Asset identity, unvalidated foreign keys, running jobs without leases, and jobs attempted more than once were all zero. Four persisted VMs were `stopped`; jobs were one `succeeded` and one historical `uncertain`. No real application data was changed.
- PostgreSQL Windows service and network rules: **PASS** — service running, listeners only on `127.0.0.1` and `::1`, four active host rules, zero `trust` rules, and zero non-loopback host rules. Runtime access to `alembic_version` is denied as intended; Alembic head was checked separately with the migration tool.
- VMware/VirtualBox read-only smoke: **PASS** — VMware available with three complete stopped observations; VirtualBox 7.2.20 available with one complete stopped observation. No VM lifecycle action was issued.
- Frontend verification: **PASS in an isolated copy** — all 51 non-Markdown source/config/package files matched the repository byte-for-byte; lockfile install, 26 tests, ESLint, whole-production-source TypeScript `checkJs` typecheck, and Vite build (1607 modules) passed.
- Repo-local `npm ci --no-audit --no-fund`: **FAIL** with Windows `EPERM unlink` on the generated Vite cache metadata under `frontend/node_modules/.vite/deps`. No Vite process held the file and a read/write exclusive-open check passed, but the tool execution policy rejected a direct rename/delete diagnostic. The repository's Vite package is missing, so local frontend/backend service startup is currently **BLOCKED**; no live HTTP health claim is made for this recheck. The source and lockfile are healthy, as shown by the exact isolated-copy checks.
- Prior isolated browser acceptance remains PASS for the workflows recorded in `M06-ACCEPTANCE.md`. A new live browser session against the migrated local application was NOT RUN because the repository frontend dependencies cannot be repaired inside this execution context. Spoken screen-reader output, real VM lifecycle, and real SQLite import remain NOT RUN under their documented capability/approval boundaries. Automated PostgreSQL tests never target `cyberlab`.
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
| T20 | simulation correlation and manual outcomes | unrelated alerts not auto-linked; multiple confirmed alerts use the earliest source event and its earliest persisted notification; manual outcomes require notes and a manually linked alert timestamp inside the session; no timestamp means unknown and manual latency stays unknown; timeline orders stored timestamps |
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
