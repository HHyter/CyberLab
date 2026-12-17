# Test and acceptance plan
> CyberLab Specification v2.0. These acceptance cases remain in force; test infrastructure is introduced only in its approved milestone.

Backend unit/integration tests use a dedicated PostgreSQL test database (never `cyberlab`) and fake adapters; frontend API client tests use Node's built-in test runner; Vite production build; browser acceptance is manual. SQLite is allowed only as a copied legacy-import fixture opened read-only. No live VM operations or application-database tests in the default suite. Manual authorized smoke tests are separate. `TEST_DATABASE_URL` and a distinct-role `TEST_MIGRATION_DATABASE_URL` are mandatory; absence is a test failure, never a passing skip.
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
