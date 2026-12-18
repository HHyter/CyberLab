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
| Owner acceptance of M04–M06 | ACCEPTED | The project owner accepted M04–M06 on 2026-12-18. This is a human decision, not an automated test result. M03 remains ACCEPTED; no M07 work occurred. |

## PostgreSQL baseline and deployment

- `cyberlab` remains at Alembic revision `20261217_03`; this continuation did not write to the application database.
- The earlier owner-approved M05 migration followed a verified local backup and preserved the checked M03 rows; runtime privileges and the separate migration role were verified. The backup was not restore-rehearsed and remains outside Git.
- `cyberlab_test` is dedicated to automated PostgreSQL tests. The final read-only check found one stale UUID-named M06 test schema; it was verified against the disposable test-schema pattern, expected 17-table set and migration-role ownership, then removed from `cyberlab_test`. Final post-regression verification found `cyberlab` at `20261217_03` with users 3, roles 4, sessions 3, audit logs 19, legacy tables 0, hypervisors 2, VM observations 4, assets/links/jobs 0 and sync runs 8; `cyberlab_test` has no remaining M03–M06 test schemas. PostgreSQL integration suites explicitly require both test URLs to name `cyberlab_test`. The `cyberlab` runtime role could not read `alembic_version` as intended; its revision was confirmed through the migration role. No real SQLite source was imported.
- Loopback URLs: UI `http://127.0.0.1:5173`, Swagger `http://127.0.0.1:8000/docs`, health `http://127.0.0.1:8000/api/v1/health`.

## Status interpretation

PASS means the stated command or assertion ran and passed. FAIL identifies an executed check that did not pass at the time; automated suites have 0 failures. BLOCKED means a concrete tool-integrity/manual prerequisite prevents a verification. NOT RUN means no evidence exists for a conditional or explicitly withheld case. Spoken screen-reader output was conditional on suitable audio tools and was not run; real VM lifecycle and production SQLite import remain withheld by their separate boundaries. Fake-adapter results are not evidence of live VM lifecycle. This is the earlier test checkpoint; milestone acceptance and later live migration are recorded below. M07 has not started.

## Continuation verification — 2026-12-18 (supersedes earlier run totals and browser block for isolated evidence)

| Check | Result | Final evidence / scope |
|---|---|---|
| Full backend suite after migration-role rotation | PASS — 100 passed, 0 failed/skipped, 13 subtests passed | From `backend/`: `.venv\Scripts\python.exe -B -m pytest -q`; one Starlette/httpx TestClient deprecation warning. PostgreSQL tests use only `cyberlab_test` schemas. |
| Ruff | PASS | `.venv\Scripts\python.exe -B -m ruff check app tests migrations` — all checks passed. |
| Mypy | PASS — 63 source files | `.venv\Scripts\python.exe -B -m mypy app` — no issues. |
| Python compileall | PASS | `PYTHONPYCACHEPREFIX=<external temp cache> .venv\Scripts\python.exe -m compileall -q app migrations tests`; bytecode stayed outside the source tree. |
| Fresh frontend install and package audit | PASS | `npm ci --no-audit --no-fund` in the isolated source/config copy used the unchanged lockfile and added 180 packages; separate `npm audit --no-fund` reported 0 vulnerabilities. |
| Frontend ESLint | PASS — 0 warnings/errors | `npm run lint` now runs `eslint src`; the flat config covers all frontend `.js` and `.jsx` files. |
| Frontend strict typecheck | PASS | `npm run typecheck`; `allowJs`, `checkJs`, `strict` enabled for all production source JS/JSX, declarations and `vite.config.js`; tests are executed separately. |
| Frontend automated tests | PASS — 26/26 | `npm test`; includes route/API/session/CSRF/error/timeout/cancellation, confirmation/cancel, VMware action explanations, single-flight duplicate suppression, polling overlap/abort/timer/effect cleanup and loopback proxy. |
| Frontend production build | PASS — 1607 modules | `npm run build` using the fresh isolated installation. |
| Read-only VMware / VirtualBox host verification | PASS for detection only | Absolute executable checks: VMware inventory 3/3 `stopped` with validated clean VMX evidence; VirtualBox `7.2.20r175154`, 1 registered/0 running, adapter observation `stopped`; `vmrun -T ws list` and `VBoxManage list runningvms` each found zero running VMs. No names, UUIDs or paths were recorded, and no lifecycle command ran. |
| Isolated browser workflow | PASS for exercised routes | Temporary authenticated browser/API used a disposable schema in `cyberlab_test`: refresh showed both providers available and four discovered VMs stopped; create-from-VM left unverified guest fields unknown; Asset details/list, Overview counts, audit and unlink-cancel behavior were verified. Cancel retained the association. Temporary listeners and only that temporary schema were removed. No real app database or VM action was used. |
| Live application health | PASS — HTTP 200 | `http://127.0.0.1:5173/login` and `http://127.0.0.1:8000/api/v1/health` returned 200; health body was `{"status":"ok"}`. |

### Earlier database checkpoint (superseded by owner-approved migration below)

- Read-only verification through the local non-superuser migration role found `cyberlab` at revision `20261217_03`, four persisted VM observations (`stopped`), two VM jobs including one historical `uncertain` job, zero Assets and zero VM–Asset links. `assets.registration_source` is absent, confirming that `20261218_01` was not applied. The existing app data/schema were not written by this continuation; the one VM-job outcome was not retried or changed.
- Test schema cleanup was scoped to a generated `m06_test_<32-hex>` schema in `cyberlab_test`; it was dropped after stopping listeners on 8011/5181. The full backend suite then confirmed database connectivity after the local migration credential rotation.
- **FAIL:** 0 final backend/frontend test cases. An initial reading of the dashboard state-chip sequence was corrected by checking DOM order; it showed 0 running and 4 stopped, matching the summary, so no erroneous code change was made. A single ESLint purity warning was fixed by removing render-time `Date.now()` and explaining freshness through the stored timestamp.
- At this earlier checkpoint, live VM–Asset operations were blocked pending approval for `20261218_01`; the owner subsequently approved and the migration was applied and verified, as recorded below.
- **NOT RUN:** real VM lifecycle (explicit no-power-change boundary); real legacy SQLite import (no approval); spoken screen-reader/native-dialog audio (no audio-capable tool; conditional requirement); live Host Resources browser view. The last browser navigation to `http://127.0.0.1:5173/resources` redirected to login because the disposable test session is not valid in `cyberlab`; no credential was entered and no DB write occurred. Its shared inventory/API contract and unknown-resource semantics passed the PostgreSQL integration test. Optional exact procedure: sign in through the live UI, open Host Resources, compare its discovered count with Overview, and confirm null resource values are Unknown and configured totals are not called runtime utilization. A dedicated Axe/Pa11y conformance scan is unavailable in existing dependencies.

No merge, force-push, tag or M07 work occurred at the earlier checkpoint. M03 remains ACCEPTED and unchanged as the approved baseline.

## Owner acceptance and live migration — 2026-12-18

The project owner accepted M04–M06. Separately, the owner approved applying additive revision `20261218_01` to the existing `cyberlab` database. The migration ran only after the following checks:

- `cd backend; .\.venv\Scripts\python.exe -B -m app.tools.db_migrate --target test` — **PASS**, isolated schema reached head `20261218_01`.
- `pytest tests\test_m05_inventory_postgres.py tests\test_m03_db_migrate_regression.py -q --tb=short` — **PASS**, 33 passed; one existing Starlette/httpx deprecation warning.
- Fresh ignored custom-format backup `logs/backups/cyberlab_pre_20261218_01_20261218_165101.dump` — **PASS**, `pg_restore --list` reported 149 archive items; 59,457 bytes; SHA-256 `4db38b3d5a9825e6fcf06fbefc302c3613e54fa3112f3aee2f0f86b078e7e5fb`. No restore rehearsal was performed and the dump is not a Git candidate.
- `python -B -m app.tools.db_migrate --target app` — **PASS**, migration role upgraded `cyberlab` from `20261217_03` to `20261218_01`; repeated run was idempotent. `--verify-head` — **PASS**.
- Post-migration checks — **PASS**: new non-null `assets.registration_source varchar` with default `manual`, expected check constraints, runtime role `cyberlab_app` remains non-superuser and has no inherited roles, ownership, schema CREATE, DELETE or TRUNCATE on `assets`; its needed table/column SELECT/INSERT/UPDATE privileges are present.
- Pre/post row counts were identical across all 16 application tables: assets 0; audit_logs 27; hypervisors 2; inventory_sync_runs 14; legacy alerts/audit/import batches/VMs 0; permissions 20; role_permissions 41; roles 4; sessions 4; users 3; virtual_machines 4; vm_assets 0; vm_jobs 2. No SQLite data was imported.

This approval did not authorize a downgrade, real VM lifecycle action or M07. Real VM lifecycle, real SQLite import and spoken screen-reader output remain **NOT RUN** under their separate boundaries. The earlier live Host Resources browser attempt remains supplemental NOT RUN because the disposable test session redirected to login; its PostgreSQL contract tests passed.

## M00–M06 post-acceptance recheck — 2026-12-18

- PASS — Backend regression: 100 passed, 0 failed/skipped, 13 subtests. Ruff, Mypy (63 files), compileall with external ignored cache, and Alembic head verification passed. One Starlette/httpx deprecation warning remains.
- PASS — Live database review was transactionally READ ONLY. All 16 table counts were readable; FK orphans, invalid manual Asset identity, unvalidated foreign keys, running jobs without leases, and jobs attempted more than once were all zero. Four VMs were stopped; jobs were one succeeded and one historical uncertain. No data was changed.
- PASS — PostgreSQL service was running with only 127.0.0.1 and ::1 listeners; pg_hba.conf had zero trust and zero non-loopback host rules.
- PASS — Read-only provider smoke found VMware available with three complete stopped observations and VirtualBox available with one complete stopped observation. No lifecycle command ran.
- PASS — Frontend checks in a clean isolated copy: all 51 non-Markdown source/config/package files matched the repository byte-for-byte; lockfile install, 26 tests, ESLint, strict JavaScript/JSX typecheck, and 1607-module production build passed.
- PASS — Repo-local npm ci recovery: ACL inspection found no file lock; generated dependency descendants lacked delete permission for the operator. An elevated, project-local Modify grant processed 676 entries with zero failures. `npm ci --prefix frontend --no-audit --no-fund` used the unchanged lockfile and added 180 packages.
- PASS — Repo-local frontend verification after recovery: `npm test` — 26 passed; `npm run lint`, `npm run typecheck`, and `npm run build` passed; Vite transformed 1607 modules.
- PASS — Live service readiness after recovery: `scripts/start.ps1` succeeded. UI root, Swagger and `/api/v1/health` each returned HTTP 200; backend and frontend listeners were 127.0.0.1 only. Chrome loaded the signed-in dashboard with real PostgreSQL summary data; this was read-only.
- PASS — Live Host Resources visual check: authenticated Chrome displayed the four actual VM inventory rows and current host snapshot. vCPU/RAM/storage configuration remains Unknown for 4/4 VMs and is excluded from aggregates; host CPU was 88.5% and memory 87% used (about 1.9 GB available) at capture time. No mutation was performed.
- No database migration/write/import or real VM lifecycle command occurred during recovery.
- NOT RUN — Spoken screen-reader output, real VM lifecycle, and real SQLite import retain their documented capability/approval boundaries.

## Git publication — 2026-12-18

The accepted implementation was committed on `feature/m04-hypervisors` as `9f5748601d6a1ca98c9ce15de5bffd21316d55a8`, then pushed with a normal fast-forward push. `git ls-remote origin refs/heads/feature/m04-hypervisors` returned the same hash. Candidate/staged secret and machine-path scans found no matches; no `.env`, database dump, SQLite file, private key or local VM path was included. The branch preserves the existing feature-branch ancestry; `main` was not merged or changed.
