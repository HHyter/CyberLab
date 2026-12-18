# Overnight execution progress

Date: 2026-12-18 (Asia/Saigon)

## Current status — owner acceptance and migration complete

> The lower M04–M06 sections are dated execution snapshots. Their earlier pending-approval and pre-migration statements are superseded by the owner-acceptance and live-migration record at the end of this file.

- M03 remains ACCEPTED. The project owner accepted M04–M06 on 2026-12-18; M07 has not started.
- Following explicit approval, `20261218_01` was applied to `cyberlab` after isolated migration and PostgreSQL regression checks and a fresh archive-list-verified backup. The app is at head; a repeated migration was idempotent.
- All 16 application-table row counts matched their pre-migration values. `cyberlab_app` retained SELECT/INSERT/UPDATE only on `assets`, without DELETE/TRUNCATE or schema CREATE.
- Focused migration/PostgreSQL tests passed 33/33. Previously recorded full backend (100 plus 13 subtests) and frontend (26) suites, lint, typecheck, build, Ruff, Mypy, compileall and isolated browser workflows passed. One Starlette/httpx deprecation warning remains.
- Post-acceptance M00–M06 recheck: backend 100/100 and frontend 26/26 passed; Ruff/Mypy/compileall, strict JS/JSX typecheck, production build, migration-head check, Markdown local-link check, PostgreSQL loopback/pg_hba verification, read-only hypervisor discovery and read-only live data-integrity queries passed. No real data repair was needed.
- Operational follow-up (resolved): the generated Vite cache was not locked. Descendant ACLs in ignored `frontend/node_modules` allowed write but not delete for the operator; an elevated, narrowly scoped Modify grant processed all 676 existing entries with zero failures. Repo-local `npm ci --prefix frontend --no-audit --no-fund` then added 180 packages from the unchanged lockfile. Frontend tests (26), lint, strict JS/JSX typecheck and 1607-module build passed. `scripts/start.ps1` started the app and live Health/UI/Swagger checks returned HTTP 200 on loopback. Chrome loaded authenticated Dashboard and Host Resources read-only; four VMs have unknown configured capacity values, displayed as Unknown and excluded from totals. The host snapshot showed CPU 88.5% and memory 87% used. No app data or VM state changed.
- Real VM lifecycle, real SQLite import and spoken screen-reader output remain NOT RUN; see BLOCKERS.md for reason, prerequisite and exact procedure. No merge, force-push, tag or M07 work.

## Earlier continuation update — 2026-12-18 (historical; superseded by owner acceptance below)

- Final backend suite after the local migration-role credential rotation: 100 passed, 0 failed/skipped, 13 subtests passed; one Starlette/httpx warning. Ruff, Mypy (63 source files) and external-cache compileall passed.
- Latest isolated frontend `npm ci` used the unchanged lockfile and added 180 packages; `npm audit` found 0 vulnerabilities. Full-source ESLint, strict typecheck, 26 tests and a 1607-module production build passed. ESLint now actually covers all frontend JS/JSX; the prior render-time clock warning was removed.
- Read-only host inventory and the isolated authenticated browser refresh both showed 3 VMware and 1 VirtualBox VMs, all stopped; no VM lifecycle command was issued. Browser-tested create-from-VM, Asset detail/list, unlink cancellation, dashboard counts and audit only in a disposable `cyberlab_test` schema.
- `cyberlab` remains at `20261217_03`, has four persisted stopped VM observations and one historical uncertain VM job; `assets.registration_source` is absent and Assets/links are zero. No live database row/schema migration occurred. The generated browser schema and listeners were removed.
- The current live UI and Health API return HTTP 200. Migration role credentials were rotated locally after an unsafe diagnostic error; only ignored `backend/.env` changed, and connections to both databases passed. No runtime role/grants changed.
- M03 remains accepted; ENH implementation is complete for isolated review. Applying `20261218_01` to `cyberlab` requires separate approval. Spoken screen-reader audio, real VM lifecycle and real SQLite import remain NOT RUN under the stated tool/safety/approval boundaries. M04–M06 owner acceptance is pending; no commit/push or M07 work occurred.

## Final checkpoint

- M03 was accepted by the project owner on 2026-12-17 and remains the approved baseline.
- M04-001..010 passed their isolated software gates. Local VMware and VirtualBox executables were detected with read-only inventory; no real VM lifecycle command ran.
- M05-001..012 passed the isolated PostgreSQL software gate. After separate owner approval and local backup verification, revision 20261217_03 was applied to cyberlab and re-run idempotently.
- M06 frontend/API implementation and clean isolated install passed; all 10/10 software ticket gates are VERIFIED. Isolated browser tests covered auth/session, protected routes, dashboard, viewer RBAC, provider status refresh, asset CRUD, duplicate rejection, VM link/unlink, fake job success/failure/uncertain/cancel, audit, route normalization and responsive keyboard behavior. This continuation asserted login AX names/roles and Username → Password → Sign in keyboard focus. Confirmation/cancel, session expiry, duplicate submission and polling cleanup have automated coverage. Spoken screen-reader output is conditionally NOT RUN because audio input is unavailable; real lifecycle and real-data import remain NOT RUN by explicit boundaries. Owner acceptance is pending.
- Final backend suite: 92 passed, 0 failed/skipped, 13 subtests passed, one Starlette/httpx deprecation warning. Focused M04/M05 suite: 59 passed, including BUG-M04-002 state/action regressions and dispatch-time permission revocation. BUG-M03-001 regression: included in full suite; its prior focused result was 9 passed. Five isolated SQLite importer tests passed.
- A fresh security regression found and fixed a VM job authorization race across awaited provider discovery. A blocked-discovery test changes the actor role to viewer and verifies no adapter call, a failed job, and an `authorization_revoked` audit entry.
- Frontend: fresh isolated `npm ci` using the existing lockfile added 180 packages, audited 181 and found 0 vulnerabilities; 24 tests, full-source ESLint, strict full-source JS/JSX typecheck and 1602-module build passed. The first scratch copy omitted `eslint.config.js`; adding it fixed the test harness without changing dependencies. Removed unused imports from two unreferenced legacy pages without behavior changes. Ruff, Mypy (64 files), compileall and migration checks passed.
- Latest database inspection: cyberlab at 20261217_03; existing user/role/session/audit/legacy counts preserved, expected permission rows added, runtime grant allowlist PASS; cyberlab_test exists; zero temporary milestone schemas remain.
- Current branch: feature/m04-hypervisors; commit `63ba87a2957ef58f524929ec691829786ae7772d` is pushed and remote hash verified. The branch base is two commits behind `origin/main`; no merge, tag, force-push or history rewrite occurred. One fake-provider harness remains under user TEMP; it contains no credential markers and has no running listener.
- Current loopback services remain on 8000/5173. The local VM job worker was enabled only after a read-only query confirmed there were zero rows in `vm_jobs`; the app was restarted and health returned 200. The worker did not execute a VM command. Temporary isolated browser services on 8011/5181 and their exact test schema were stopped/removed.
- No M07 work was performed.

## M04 evidence and limitation

Typed contracts, shell-free bounded runner, provider discovery, VMware/VirtualBox adapters, conservative state normalization, API authorization, audit and fake lifecycle tests passed. Provider discovery supports configured paths, PATH, Registry and standard installation paths. Host smoke was read-only and did not record VM names, UUIDs or paths. Real lifecycle acceptance remains NOT RUN.

## M05 evidence and limitation

PostgreSQL models, additive migration, repositories/services/APIs, inventory sync, asset CRUD/archive, explicit VM link/unlink, durable lifecycle jobs, authorization, audit, concurrency and recovery were verified in isolated schemas. The owner separately approved the app migration; a local ignored custom-format backup was archive-list/checksum verified, and `cyberlab` upgraded from `20261217_02` to `20261217_03`. Existing data counts were checked; no SQLite import occurred. The backup was not restore-rehearsed.

## M06 evidence and limitation

The UI is API-connected and uses no fake live records. Browser workflows used temporary schemas and were stopped/removed after verification. Read-only provider UI refresh and fake-adapter job/asset flows passed. The app DB deployment is complete and live UI/health smoke returned 200. The operator's latest refresh persisted 3 VMware entries (`unknown`), one stopped VirtualBox record and 8 sync runs; the supplied VMX identity matched exactly once. Automated SQLite import tests used copied files and disposable schemas only. Spoken screen-reader output is NOT RUN because the user made it conditional on suitable tools and this session lacks audio input; no human action is required for the software gate. Real VM lifecycle and real SQLite import remain NOT RUN under explicit safety/approval boundaries. Clean isolated `npm ci`, full-source ESLint, strict full-source typecheck and build pass.

## Security incident and recovery

A diagnostic error briefly emitted the local ignored PostgreSQL URL into tool output. After disclosure, the user approved rotation; the runtime credential was replaced in ignored backend/.env, both API backends were restarted, and the 8000 health endpoint returned status ok. The credential value is omitted from all project files and this report. No credential was staged or committed.

## Next checkpoint

Stop here for M04–M06 owner acceptance. Do not operate a real VM, import legacy SQLite data, publish/rewrite Git history or begin M07 without the applicable authorization and clean history review.
