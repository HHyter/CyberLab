# Test results — M04–M06 final verification

Date: 2026-12-18 (Asia/Saigon)

## Automated suites

| Command / check | Result | Evidence and scope |
|---|---|---|
| `backend/.venv/Scripts/python.exe -B -m pytest -q --tb=short` (working directory `backend`) | PASS — 92 passed, 0 failed, 0 skipped; 13 subtests passed | Full M03 regression plus M04/M05 PostgreSQL, importer and fake-adapter lifecycle coverage, including permission revocation during awaited provider discovery. One Starlette/httpx TestClient deprecation warning. Tests write only to isolated `cyberlab_test` schemas. |
| `backend/.venv/Scripts/python.exe -B -m pytest tests/test_m04_hypervisors.py tests/test_m05_inventory_postgres.py -q --tb=short` (working directory `backend`) | PASS — 59 passed | Focused M04/M05 provider/job regressions after the dispatch authorization correction; one Starlette/httpx warning. |
| `backend/.venv/Scripts/python.exe -m ruff check app tests` | PASS | No findings. |
| `backend/.venv/Scripts/python.exe -m mypy app tests/test_m04_hypervisors.py tests/test_m05_inventory_postgres.py` | PASS — 64 files | No findings. |
| Python compileall with external `PYTHONPYCACHEPREFIX` | PASS | `app` and `main.py` compiled; bytecode stayed outside source tree. |
| `backend/.venv/Scripts/python.exe -B -m pytest tests/test_m03_sqlite_importer_postgres.py -q` (working directory `backend`) | PASS — 5 passed | Copied SQLite fixtures, random `m03_test_<uuid>` schemas in `cyberlab_test`, separate non-superuser migration/runtime roles; no `cyberlab` import. Covered source-byte preservation, duplicate fingerprint/idempotency, duplicate-target rollback, malformed timestamps, schema/FK rejection, and unsafe schema names. |
| M04 lifecycle fake-adapter suite in full pytest | PASS | Success, provider failure, timeout, invalid transitions, duplicate concurrency, authorization/capability checks and audit persistence are asserted without operating real VMs. |
| Frontend `npm ci` in a fresh isolated copy using the existing lockfile | PASS — 180 packages added, 181 audited, 0 vulnerabilities | No dependency-version change was needed. In-place Windows EPERM from earlier runs is retained as historical recovery evidence; the safe isolated install succeeded. |
| `frontend/npm test` | PASS — 24 passed, 0 failed/skipped | API/session/CSRF/errors/timeout/cancellation, route normalization, browser confirmation dispatch/cancel, duplicate writes, polling overlap/abort/timer cleanup/effect cleanup, loopback proxy, BUG-M04-002 action/state explanations and unavailable-provider guard. |
| `frontend/npm run lint` | PASS | Configured active routes, shared client, inventory and jobs lint scope. |
| Full-source ESLint: `npm exec eslint -- src` | PASS | All frontend source, including the two unreferenced legacy pages, passes without rule overrides after removing unused imports. |
| `frontend/npm run typecheck` | PASS — strict | All `src/**/*.js`, `src/**/*.jsx`, declarations and `vite.config.js`; TypeScript `strict` remains enabled, including `noImplicitAny`, `strictNullChecks` and unknown catch variables. Tests run separately. |
| `frontend/npm run build` | PASS — 1602 modules | Vite production build. |
| Live UI and health endpoints | PASS — HTTP 200 | Unauthenticated GET of `/login` and `/api/v1/health`; no authenticated API call or database write. |

## Recovery note

One full-suite invocation was started from the repository root while using a backend-relative interpreter path; pytest collection failed with `ModuleNotFoundError: app` and ran no tests. Re-running the same suite from `backend/` passed 84 tests with no failures or skips. The first clean frontend-copy attempt omitted `eslint.config.js`, so ESLint could not locate its flat config; the copy was rebuilt with that config and the full clean install, lint, typecheck, tests and build passed. This copy setup error did not change project files or dependency versions and is recorded separately from test totals.

## Acceptance behavior and real-host checks

| Check | Result | Evidence / limit |
|---|---|---|
| Login, reload, logout, protected routes | PASS for prior isolated browser flow | Existing test-schema browser session covered login/reload/logout and anonymous protected-route redirect. The current post-fix live browser state could not be observed because Chrome activation failed twice; no new session was created. |
| Session expiration | PASS | Frontend API-client test confirms expired protected-session notification returns the app shell to login; no live user session was expired. |
| Dashboard partial/stale data contract | PASS | PostgreSQL integration test verifies incomplete provider results preserve the prior observation, then a complete empty result marks it stale and the dashboard API counts it exactly. The dashboard was not reread in the browser after the latest live refresh. |
| Viewer RBAC, assets, explicit VM links and jobs | PASS for exercised isolated workflows | Temporary PostgreSQL schemas and a fake adapter; CRUD, duplicate rejection, audit, cancel-before-dispatch, success, failure and uncertain outcomes persisted only in test data. |
| Confirmation/cancellation and duplicate submissions | PASS at automated contract level | Native `window.confirm` dispatch and cancellation-with-zero-action are unit tested; destructive UI call sites use the helper. Single-flight tests prove duplicate writes are suppressed and locks release after success/failure. Authenticated native dialog speech was not observed. |
| Polling, request cancellation and cleanup | PASS at cleanup-contract level | Recursive polling does not overlap, passes `AbortSignal`, clears timers, aborts in-flight reads and does not reschedule after stop. The JobsPage effect returns the tested cleanup function. API tests cover caller cancellation and expiry. |
| Keyboard navigation, focus and responsive layout | PASS for observed cases | Prior browser check: named sign-in fields/button, correct Tab order, 390 px menu focus/Escape restoration and hidden links excluded from tab order; tested pages had no horizontal overflow. |
| Browser AX names/roles and keyboard focus | PASS | Current `/login` AX assertion found Username, Password and Sign in; keyboard focus traversed Username → Password → Sign in without form submission. Prior isolated browser checks cover the signed-in shell, dashboard, roles, assets, VM inventory/jobs and 390 px menu focus/Escape behavior. This is browser accessibility-tree evidence, not a full WCAG conformance scan. |
| Spoken screen-reader and native-dialog announcements | NOT RUN | The user made actual screen-reader testing conditional on suitable tools. Narrator is installed, but `cua.computer.start_audio_recording({max_duration_ms:5000})` returned “requires a model that supports audio input” before any page keypress. No human intervention is required for the software gate under this condition; optional procedure is in M06-ACCEPTANCE.md. |
| Read-only VMware/VirtualBox host verification | PASS | Latest rerun: `vmrun -T ws list` exited 0 and returned 0 running; VMware application smoke found 3 complete observations (2 `stopped` with validated clean VMX evidence, 1 `unknown` with a lock marker). `VBoxManage --version`, `list vms` and `list runningvms` exited 0 (7.2.20r175154; 1 registered, 0 running); application smoke found 1 complete `stopped` observation. No VM names/IDs/paths are recorded. No lifecycle command ran. |
| Authenticated post-fix browser refresh | BLOCKED | Attempted twice to activate the existing Chrome window; both attempts failed with “failed to activate captured window.” No refresh was submitted and no database write occurred. UI and Health API returned HTTP 200. Manual procedure: sign in, open Virtual machines, select Refresh providers, then review two stopped VMware rows, one lock-marked Unknown row and Kali Start. This refresh persists observations/audit only; do not invoke lifecycle controls without separate approval. |
| Real VM lifecycle | NOT RUN | Explicit current boundary prohibits changing real VM power states. Fake-adapter lifecycle cases passed. Missing prerequisite and exact future acceptance procedure are documented in M06-ACCEPTANCE.md. |
| Isolated SQLite-to-PostgreSQL importer | PASS | Five tests passed only on copied sources and disposable `cyberlab_test` schemas; source bytes and all transaction rollback invariants were checked. |
| Import of the existing legacy SQLite database | NOT RUN | No approval to import real legacy data; source was not altered and `cyberlab` was untouched. |
| Owner acceptance of M04–M06 | NOT RUN | The project owner has not accepted these milestones. M03 remains ACCEPTED. No M07 work occurred. |

## PostgreSQL baseline and deployment

- `cyberlab` remains at Alembic revision `20261217_03`; this continuation did not write to the application database.
- The earlier owner-approved M05 migration followed a verified local backup and preserved the checked M03 rows; runtime privileges and the separate migration role were verified. The backup was not restore-rehearsed and remains outside Git.
- `cyberlab_test` is dedicated to automated PostgreSQL tests. The final read-only check found one stale UUID-named M06 test schema; it was verified against the disposable test-schema pattern, expected 17-table set and migration-role ownership, then removed from `cyberlab_test`. Final post-regression verification found `cyberlab` at `20261217_03` with users 3, roles 4, sessions 3, audit logs 19, legacy tables 0, hypervisors 2, VM observations 4, assets/links/jobs 0 and sync runs 8; `cyberlab_test` has no remaining M03–M06 test schemas. PostgreSQL integration suites explicitly require both test URLs to name `cyberlab_test`. The `cyberlab` runtime role could not read `alembic_version` as intended; its revision was confirmed through the migration role. No real SQLite source was imported.
- Loopback URLs: UI `http://127.0.0.1:5173`, Swagger `http://127.0.0.1:8000/docs`, health `http://127.0.0.1:8000/api/v1/health`.

## Status interpretation

PASS means the stated command or assertion ran and passed. FAIL identifies an executed check that did not pass at the time; automated suites have 0 failures. BLOCKED means a concrete tool-integrity/manual prerequisite prevents a verification; the post-fix authenticated UI refresh is BLOCKED because Chrome activation failed twice. NOT RUN means no evidence exists for a conditional or explicitly withheld case. Spoken screen-reader output was conditional on suitable audio tools and was not run; real VM lifecycle and production SQLite import remain withheld by explicit safety boundaries. Fake-adapter results are not evidence of live VM lifecycle. M04–M06 remain unaccepted; do not start M07.
