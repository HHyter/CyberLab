# CyberLab M04–M06 overnight handover

> Historical handover. The authoritative status is the owner-acceptance and post-migration update at the end of this file.

Date: 2026-12-18 (Asia/Saigon)

## Final status

This summary is an earlier checkpoint and is superseded by the owner-acceptance and post-migration update below. M03 and M04–M06 are accepted. Migration `20261218_01` is applied and verified on `cyberlab`; spoken screen-reader output, real VM lifecycle and real SQLite import remain NOT RUN for their documented boundaries. **M07 has not started.**

The application migration was applied only after explicit approval and backup verification. No real VM lifecycle command, SQLite import, Git history rewrite, or M07 work occurred.

## Status of all 32 tickets

| Milestone | Ticket | Status | Evidence / remaining gate |
|---|---|---|---|
| M04 | M04-001 | VERIFIED | Typed provider contracts and error/capability tests. |
| M04 | M04-002 | VERIFIED | Shell-free bounded runner, path validation, timeout, output and redaction tests. |
| M04 | M04-003 | VERIFIED | Explicit, PATH, Registry and standard-directory discovery; both configured host CLIs detected. |
| M04 | M04-004 | VERIFIED — BUG-M04-002 fix pending owner review | VMware parsing distinguishes 2 evidence-backed stopped observations from 1 lock-marked unknown. Existing authenticated snapshot still contains the pre-fix unknown states; post-fix UI refresh is BLOCKED because Chrome activation failed twice. |
| M04 | M04-005 | VERIFIED | VirtualBox parsing/state tests; read-only inventory completed. |
| M04 | M04-006 | VERIFIED | Native-state normalization and unknown behavior. |
| M04 | M04-007 | VERIFIED | Discovery aggregation, partial failures, deduplication and API authorization. |
| M04 | M04-008 | VERIFIED | Fake-provider lifecycle validation, serialization, verification and failure cases. Real lifecycle NOT RUN. |
| M04 | M04-009 | VERIFIED | PostgreSQL RBAC, audit correlation and safe-error tests. |
| M04 | M04-010 | VERIFIED — software gate | Full regression and read-only host detection passed; human lifecycle review pending. |
| M05 | M05-001 | VERIFIED | PostgreSQL persistence models and relationships. |
| M05 | M05-002 | VERIFIED | Additive migration and grants tested in isolated cyberlab_test schema only. |
| M05 | M05-003 | VERIFIED | Inventory synchronization, partial results, repeat and concurrency cases. |
| M05 | M05-004 | VERIFIED | Authenticated paginated/filterable VM API and validation. |
| M05 | M05-005 | VERIFIED | Asset CRUD, IP/duplicate/archive validation and audit. |
| M05 | M05-006 | VERIFIED | Durable job state and bounded workers/recovery. |
| M05 | M05-007 | VERIFIED | Dispatch-time authorization, per-VM conflicts and no replay. |
| M05 | M05-008 | VERIFIED | Incomplete/stale observation handling and recovery. |
| M05 | M05-009 | VERIFIED | Explicit one-to-one link/unlink with entity retention. |
| M05 | M05-010 | VERIFIED | Server-side RBAC, audit and runtime least privilege. |
| M05 | M05-011 | VERIFIED | Concurrency, expired leases, timeout and database-outage recovery. |
| M05 | M05-012 | VERIFIED — software gate and approved app migration | Migration/API/RBAC/regression passed; owner-approved app migration reached `20261217_03` after local backup verification. |
| M06 | M06-001 | VERIFIED | Existing React/Vite retained; isolated npm ci, 24 frontend tests, configured/full-source ESLint, strict full-source typecheck and 1602-module build pass. |
| M06 | M06-002 | VERIFIED | Shell/routes, responsive layout and 390 px keyboard navigation pass; login AX names and keyboard sequence were rechecked. Spoken review is conditionally NOT RUN. |
| M06 | M06-003 | VERIFIED | API client tests, timeout/cancellation/no-retry and loopback proxy pass. |
| M06 | M06-004 | VERIFIED | Browser login/reload/logout/protected-route scenarios and automated session-expiry notification pass. |
| M06 | M06-005 | VERIFIED | Viewer navigation/direct-route denial and dispatch-time permission revocation tests pass; every role/route combination was not separately browser-clicked. |
| M06 | M06-006 | VERIFIED | Dashboard/API uses persisted counts; PostgreSQL test asserts partial refresh preservation and exact stale counts. Latest live dashboard reread remains NOT RUN. |
| M06 | M06-007 | VERIFIED | Provider UI and fake job states pass; native confirmation dispatch/cancel is unit-tested. Real VM lifecycle remains NOT RUN. |
| M06 | M06-008 | VERIFIED | Browser asset CRUD/duplicate/link workflows and archive confirm/cancel contract pass. Spoken dialog output is conditionally NOT RUN. |
| M06 | M06-009 | VERIFIED | Browser jobs/audit states and automated polling, abort, timer and effect-cleanup contracts pass. |
| M06 | M06-010 | VERIFIED | Clean install, strict typecheck, regression and browser AX/keyboard checks pass. Spoken output is NOT RUN because this session has no audio input; current user instruction makes that test conditional. |

**Ticket totals:** 32 VERIFIED, 0 IMPLEMENTED, 0 BLOCKED, 0 FAIL, 0 ACCEPTED. These counts describe software-ticket evidence only and do not mean any M04–M06 milestone was human-accepted. BUG-M04-002 adds a separate follow-up matrix with 8 PASS, 1 BLOCKED (authenticated UI refresh; Chrome activation failure), and 1 NOT RUN (owner review).

Across the 165 original ticket verification-matrix rows: **163 PASS, 0 FAIL, 0 BLOCKED, 2 NOT RUN**. Clean isolated dependency install, strict typecheck, confirmation/cancellation, duplicate-write suppression, dispatch-time permission revocation, polling cleanup and browser AX/keyboard checks are verified. The NOT RUN rows are conditional spoken screen-reader output (no suitable audio input) and real-provider lifecycle (explicit no-power-change boundary). The new bug-specific UI refresh is tracked separately as BLOCKED, not treated as PASS or an automated code failure.

## Delivered functionality

- VMware and VirtualBox typed adapters, bounded shell-free command runner, configurable discovery, conservative state mapping, authenticated discovery and protected/audited lifecycle API.
- PostgreSQL persistence for provider observations, VMs, assets, explicit VM–asset links, sync runs and durable single-attempt lifecycle jobs.
- Inventory synchronization, asset CRUD/archive, VM link/unlink, job processing and bounded recovery through repository/service/API layers.
- React VM/provider, asset, job and audit pages connected to the real API client, while retaining M03 authentication, RBAC and dashboard.
- Regression coverage for BUG-M03-001 and M03 baseline security/database behavior. M03 remains accepted.

## Verification results

- Backend full suite: 92 passed, 0 failed, 0 skipped; 13 subtests passed; one Starlette/httpx TestClient deprecation warning. Five isolated SQLite importer tests are included.
- Targeted M04/M05 suite after BUG-M04-002 and the dispatch authorization correction: 59 passed, including PostgreSQL coverage for asset-independent VMware start availability and permission revocation during blocked discovery.
- BUG-M03-001 regression suite: 9 passed.
- Frontend: latest clean isolated `npm ci` using the current lockfile added 180 packages, audited 181 and found 0 vulnerabilities; 24 Node tests passed. Full-source ESLint, strict typecheck across all production JS/JSX source, declarations and Vite config, and Vite build passed (1602 modules). The first scratch-copy attempt omitted `eslint.config.js`; adding that config fixed the test harness and the clean run passed without changing dependency versions. Removed unused imports from two unreferenced legacy pages without behavior changes.
- Ruff passed. Mypy passed for 64 source files. compileall passed with bytecode outside the source tree.
- Isolated Alembic test migration reached 20261217_03. After explicit approval, the app migration advanced cyberlab from 20261217_02 to 20261217_03; repeated upgrade was idempotent. Existing user/role/session/audit and legacy counts were checked; the migration added three permission rows and five role-permission rows. Runtime table/sequence grants matched the allowlist; PUBLIC grants, memberships, ownership and runtime DDL were absent.
- Pre-migration local custom-format backup passed archive-list and SHA-256 verification. It remains Git-ignored; no restore rehearsal was performed and no dump was added to Git.
- Historical pre-fix authenticated refresh stored three VMware records as `unknown`. Latest post-fix read-only smoke on 2026-12-18: VMware available with 3 complete records (2 `stopped` from clean validated VMX evidence, 1 `unknown` due to a lock marker); VirtualBox available with version 7.2.20 and 1 `stopped` record. Absolute `vmrun -T ws list` reports zero running VMs. Chrome activation failed twice, so the live UI refresh was not submitted; the application DB retains the prior snapshot. No VM names, UUIDs or paths were retained and no lifecycle command ran.
- Isolated browser tests passed for login/session/protected routes, dashboard, viewer RBAC, provider status refresh, asset CRUD/archive/duplicate rejection/link/unlink, fake job cancel/success/failure/uncertain, audit events, unknown-route resolution and 390 px keyboard behavior. The raw-state-after-success defect was fixed and verified.
- An earlier isolated authenticated browser session (before the operator's later host refresh) covered dashboard, roles, asset form, VM inventory and jobs accessibility trees. At that earlier snapshot the dashboard showed one persisted VM; this is historical browser evidence, not the latest provider state. The latest read-only application-database snapshot still contains the pre-fix 3 VMware `unknown` observations, one stopped VirtualBox observation and eight sync runs. Post-fix host smoke reports 2 VMware stopped and 1 lock-marked unknown; Chrome activation failed twice, so the authenticated app refresh and current visual state were not observed. Assets, links and jobs remain empty. No VM name/identifier/path or lifecycle operation was recorded.
- PASS: isolated copied-source SQLite importer; native `window.confirm` dispatch/cancel contract; duplicate-write prevention; session-expiry handling; polling, abort, timer and JobsPage effect cleanup; current browser AX names/roles and Username→Password→Sign in focus; prior 390 px keyboard/focus checks; strict typecheck; clean npm ci; real-host read-only CLI inventory.
- NOT RUN: spoken screen-reader/native-dialog output (conditional user requirement; no audio-input capability), real VM lifecycle (explicit no-power-change boundary), import of real SQLite data (no import approval), latest live dashboard reread, and owner acceptance. The post-fix authenticated VM page refresh is BLOCKED by two failed Chrome activation attempts; exact reason and manual procedure are in BUG-M04-002.md and TEST-RESULTS.md. Other remaining procedures are in M06-ACCEPTANCE.md and BLOCKERS.md.

See M04-ACCEPTANCE.md, M05-ACCEPTANCE.md, M06-ACCEPTANCE.md and TEST-RESULTS.md for exact evidence and test scope.

## Database and rollback status

PostgreSQL remains local. `cyberlab` is at revision `20261217_03`; a post-regression read-only snapshot found users 3, roles 4, sessions 3, audit logs 19, legacy tables 0, two providers, four VM observations, eight sync runs, and zero assets/links/jobs. `cyberlab_test` has no remaining temporary milestone schemas. A local ignored pre-migration backup was verified by archive listing and checksum but not restore-rehearsed. Existing M03 data counts were preserved during the owner-approved migration; expected RBAC rows were added. The persisted provider refresh is pre-BUG-M04-002: 3 VMware VMs are `unknown` and one VirtualBox VM is `stopped`; latest read-only host smoke finds 2 VMware VMs `stopped` and 1 `unknown` with a lock marker. An authenticated refresh is needed to persist those updated observations. No downgrade or SQLite import occurred.

Future application migrations still require explicit approval and a verified backup. Prefer a reviewed forward migration to an unreviewed downgrade; restore a verified backup only if a reviewed forward fix is insufficient.

## Security findings and recovery

- The local runtime credential was accidentally echoed as part of a diagnostic error in tool output. The owner approved rotation. The credential was replaced only in ignored backend/.env, both API backends were restarted, and health returned status ok. The value is not repeated here and is absent from repository files. The prior diagnostic remains in this conversation history. A generated fake-provider harness remains in user TEMP; it was scanned with no credential markers, and no service/listener is active for it. The environment rejected deleting this single file outside the workspace; operator cleanup is still pending.
- Runtime/migration roles remain separate and least-privilege validation passed. No credential, database dump, live inventory or machine-specific executable path was staged or committed.
- Final targeted secret/machine-path scan covered 140 staged candidate files. It found no private-key markers, common token patterns, live database credentials, or explicit VMware/VirtualBox executable paths. `backend/.env` and the ignored database backup are not Git candidates. Synthetic credentials in security validation fixtures are not live credentials. `git diff --check` and `git diff --cached --check` passed before commit. Git emits CRLF-normalization warnings for two existing JSX files. The gitleaks executable is unavailable, so no gitleaks result is claimed.
- No critical in-scope code vulnerability was found in the reviewed command execution, provider path, RBAC, audit, database and API client changes. Real provider behavior is not established by fake-adapter tests.

## Runtime URLs and startup

Current loopback services are running against the owner-approved M05 schema:

- UI: http://127.0.0.1:5173
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/v1/health

The UI and health endpoints returned HTTP 200. Unauthenticated hypervisor, asset and job routes returned expected HTTP 401. The runtime role can read the newly migrated tables. The earlier authenticated provider refresh persisted both provider records, 3 pre-fix VMware observations, one real stopped VirtualBox VM and 8 inventory sync records; no mock records were used. After a read-only check confirmed the job queue was empty, the local VM job worker was enabled and the backend was restarted; health returned 200 and no lifecycle command ran. Post-fix browser refresh remains blocked by Chrome activation failure. Temporary isolated test services on 8011/5181 have been stopped and their schema removed.

The application migration has already been applied and verified. The existing services are running; do not launch duplicate listeners on ports 8000/5173. Follow the manual checklist in M06-ACCEPTANCE.md. Do not perform a real lifecycle operation without separate explicit approval.

## Git state and publication

- Branch: [feature/m04-hypervisors](https://github.com/HHyter/CyberLab/tree/feature/m04-hypervisors), commit `63ba87a2957ef58f524929ec691829786ae7772d`.
- A fresh pre-commit check confirmed the feature base `51e59999735433fbba93f259f84350bdc30968c9` was an ancestor of `origin/main` (`7c633fe11bd07ed6ba2905de2bbddff595b9e9e5`) and the target feature ref did not exist. The new branch was pushed without force; post-push `git ls-remote` returned the exact local commit hash above. The local feature base was already two main-only commits behind `main`; `main` was not merged, changed or rewritten.
- The commit contains 140 reviewed source/configuration/test/documentation files. The working tree is clean. No merge, tag, force-push or history rewrite was performed.
- Changed areas include M04 provider adapters/discovery/APIs, M05 migration/models/repositories/services/jobs/tests, M06 React routes/client/styles/tests, and milestone/ticket/acceptance documentation. backend/.env is ignored.

## Remaining actions and recommendation

1. Owner reviews the M04–M06 handover and records accept/reject. The milestones have not been accepted on the owner's behalf.
2. Keep real VM lifecycle and real-data SQLite import NOT RUN unless separately approved.
3. Owner reviews the published feature branch and performs the authenticated post-fix VM inventory refresh described in BUG-M04-002; do not invoke lifecycle actions during that review.
4. Do not begin M07 until M04–M06 are accepted.

Spoken screen-reader/native-dialog output is NOT RUN because the user made it conditional on suitable tools and this session has no audio input. No human intervention is required to complete the software gate; the optional review procedure is documented in M06-ACCEPTANCE.md.

**Historical recommendation before owner decision: READY FOR OWNER ACCEPTANCE / NOT READY FOR M07. The project owner subsequently accepted M04–M06 on 2026-12-18; no M07 work was performed.

## Earlier continuation update — 2026-12-18 (historical checkpoint; superseded by owner-approved migration below)

- Latest final verification: backend 100 passed, 0 failed/skipped, 13 subtests; frontend 26 passed; full-source ESLint, strict typecheck, 1607-module build, Ruff, Mypy (63 files), compileall and clean isolated npm install passed. One backend deprecation warning remains.
- Latest read-only provider smoke and isolated browser refresh show VMware 3/3 stopped and VirtualBox 1/1 stopped, both providers available. Neither `vmrun` nor VBox reports a running VM. No real lifecycle operation ran.
- The isolated browser verified create-from-VM, Asset detail/list, dashboard counts, audit and unlink cancellation in `cyberlab_test`; it did not write to `cyberlab`. The test schema and temporary 8011/5181 listeners were removed.
- The live DB remains at `20261217_03`, has 4 persisted stopped VM observations and 1 historical uncertain job, and lacks `assets.registration_source`; the new migration `20261218_01` remains unapplied pending separate owner approval. The existing uncertain job was preserved and not replayed.
- Migration-role credential was rotated locally after diagnostic output exposed its URL; only ignored `backend/.env` changed for migration URLs, and connections to both DBs passed. No runtime privilege or database content/schema change occurred.
- The earlier browser activation block is superseded for isolated software evidence; actual spoken screen-reader output, real VM lifecycle, real SQLite import and owner acceptance remain NOT RUN for the reasons documented in TEST-RESULTS.md/BLOCKERS.md. No commit/push, merge, tag or M07 work occurred.

## Owner acceptance and post-migration update — 2026-12-18

The project owner accepted M04–M06. M03 remains the accepted baseline. Migration `20261218_01` was separately approved, passed the isolated test migration and 33 focused PostgreSQL regressions, and was applied to `cyberlab` after a fresh custom-format backup passed archive listing (149 items; SHA-256 recorded in M05-ACCEPTANCE.md). The app database advanced from `20261217_03` to `20261218_01`; repeated upgrade and head verification passed. All 16 application-table row counts stayed unchanged, the new column/constraints were present, and the `cyberlab_app` runtime grant check passed. No SQLite import or VM power-state change occurred.

Current nonblocking NOT RUN cases: actual spoken screen-reader output (no audio-input support), real VM lifecycle (no exact real operation approved), and real SQLite import (no separate import approval). Live Host Resources visual inspection is supplemental and remains NOT RUN because the disposable browser session redirected to login. See the current BLOCKERS.md for exact reasons, prerequisites and procedures.

The implementation is published on [feature/m04-hypervisors](https://github.com/HHyter/CyberLab/tree/feature/m04-hypervisors) at commit `9f5748601d6a1ca98c9ce15de5bffd21316d55a8`; remote hash verification matched. No merge, force-push, tag or M07 work is included.
