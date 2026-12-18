# CyberLab M04–M06 overnight handover

Date: 2026-12-18 (Asia/Saigon)

## Final status

M03 was accepted by the project owner and remains the approved baseline. M04, M05 and M06 software gates are verified. The owner separately approved the M05 application migration; `cyberlab` remains at `20261217_03`. Clean install, strict full-source typecheck, browser AX/keyboard checks and backend/frontend regressions passed. BUG-M04-002 now detects two VMware VMs as stopped from validated evidence and leaves one lock-marked VM unknown. The authenticated application snapshot has not been refreshed after the fix because Chrome activation failed twice; the owner can refresh providers in the running UI. Spoken screen-reader output is NOT RUN because the current request makes it conditional on suitable tools and audio input is unavailable. Real VM lifecycle remains NOT RUN under the explicit no-power-change instruction. M04–M06 have not been human-accepted. **M07 readiness: NOT READY.**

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
- Final targeted secret/machine-path scan covered 139 changed candidate files (including recursively listed untracked files). It found only synthetic PostgreSQL URLs in `backend/tests/test_m03_security.py`, whose credentials exercise URL validation; it found no private-key markers, common token patterns, live database credentials, or explicit VMware/VirtualBox executable paths. `backend/.env` and the ignored database backup are not Git candidates. `git diff --check` and staged diff check passed at that checkpoint. Git emits CRLF-normalization warnings for two existing JSX files. The gitleaks executable is unavailable, so no gitleaks result is claimed.
- No critical in-scope code vulnerability was found in the reviewed command execution, provider path, RBAC, audit, database and API client changes. Real provider behavior is not established by fake-adapter tests.

## Runtime URLs and startup

Current loopback services are running against the owner-approved M05 schema:

- UI: http://127.0.0.1:5173
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/v1/health

The UI and health endpoints returned HTTP 200. Unauthenticated hypervisor, asset and job routes returned expected HTTP 401. The runtime role can read the newly migrated tables. The earlier authenticated provider refresh persisted both provider records, 3 pre-fix VMware observations, one real stopped VirtualBox VM and 8 inventory sync records; no mock records were used. After a read-only check confirmed the job queue was empty, the local VM job worker was enabled and the backend was restarted; health returned 200 and no lifecycle command ran. Post-fix browser refresh remains blocked by Chrome activation failure. Temporary isolated test services on 8011/5181 have been stopped and their schema removed.

The application migration has already been applied and verified. The existing services are running; do not launch duplicate listeners on ports 8000/5173. Follow the manual checklist in M06-ACCEPTANCE.md. Do not perform a real lifecycle operation without separate explicit approval.

## Git state and publication

- Branch: feature/m04-hypervisors; HEAD 51e59999735433fbba93f259f84350bdc30968c9.
- Read-only `git ls-remote` confirmed `origin/feature/m03-authentication` at HEAD `51e59999735433fbba93f259f84350bdc30968c9`, `origin/main` at `7c633fe11bd07ed6ba2905de2bbddff595b9e9e5`, and no remote `feature/m04-hypervisors`. `git merge-base HEAD origin/main` equals HEAD; `git rev-list --left-right --count origin/main...HEAD` reports two main-only commits and zero HEAD-only commits. The current feature HEAD is an ancestor of main, not a divergent history.
- The working tree has 139 candidate files in expanded status output and zero staged files. No commit, push, merge, tag, rebase, fast-forward or force-push was performed; publication remains withheld under the current approval boundary and pending M04–M06 owner acceptance. Do not rewrite history.
- Changed areas include M04 provider adapters/discovery/APIs, M05 migration/models/repositories/services/jobs/tests, M06 React routes/client/styles/tests, and milestone/ticket/acceptance documentation. backend/.env is ignored.

## Remaining actions and recommendation

1. Owner reviews the M04–M06 handover and records accept/reject. The milestones have not been accepted on the owner's behalf.
2. Keep real VM lifecycle and real-data SQLite import NOT RUN unless separately approved.
3. Publish the branch only after explicit approval and a fresh history/diff review. No commit or push was made.
4. Do not begin M07 until M04–M06 are accepted.

Spoken screen-reader/native-dialog output is NOT RUN because the user made it conditional on suitable tools and this session has no audio input. No human intervention is required to complete the software gate; the optional review procedure is documented in M06-ACCEPTANCE.md.

**Final recommendation: READY FOR OWNER ACCEPTANCE / NOT READY FOR M07.** M04–M06 software gates, the approved local database deployment and tested workflows are verified. Owner acceptance is pending; no M07 work was performed.
