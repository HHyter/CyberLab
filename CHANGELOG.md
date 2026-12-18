# Changelog

Project changes are recorded by milestone. Entries describe committed or locally prepared work only; they do not imply a milestone has been accepted.

## Unreleased

### M00–M06 post-acceptance audit — 2026-12-18

- Rechecked the accepted M00–M06 code and project state. Backend suite (100 passed, 13 subtests), Ruff, Mypy, compileall, migration-head verification, frontend suite (26 passed), ESLint, strict JS/JSX typecheck, and production build passed; PostgreSQL/host checks found no data-integrity or loopback-security anomaly.
- Corrected stale status/runbook statements: `cyberlab` is at `20261218_01`, M04–M06 are accepted, and frontend JavaScript/JSX is checked by strict TypeScript `checkJs`.
- Resolved the repo-local frontend install failure: the cache file was not locked; descendant ACLs under ignored `frontend/node_modules` gave the normal operator write but not delete access. After an elevated, scoped Modify grant over that dependency tree, `npm ci` added 180 packages without changing the lockfile. Frontend tests (26), lint, strict JS/JSX typecheck and build (1607 modules) passed. `scripts/start.ps1` started backend/frontend; health, Swagger and UI returned HTTP 200 on loopback. Authenticated live Dashboard and Host Resources pages rendered PostgreSQL-backed data read-only; missing VM capacity metadata remained Unknown. No database data or VM power state was changed.

### M04–M06 owner acceptance and application migration — 2026-12-18

- The project owner accepted M04, M05 and M06. M03 remains the accepted baseline; M07 has not started.
- After explicit approval, verified test migration and PostgreSQL regression tests, Alembic revision `20261218_01` was applied to `cyberlab` from `20261217_03`. A fresh ignored custom-format backup was verified (`pg_restore --list`: 149 archive items; SHA-256 is recorded in the M05 acceptance report). A repeated upgrade was a no-op at head.
- Post-migration checks confirmed revision `20261218_01`, the new `assets.registration_source` column/check constraints, least-privilege `cyberlab_app` grants, and unchanged row counts in all 16 application tables. No SQLite data was imported.
- The migration test command and focused PostgreSQL regression run passed (33 tests). Previously recorded full backend/frontend, lint, typecheck, accessibility, read-only host and isolated browser results remain in the acceptance reports. Spoken screen-reader output, real VM lifecycle and real SQLite import remain NOT RUN under their stated capability/approval boundaries.
- Published the accepted M04–M06 implementation to [feature/m04-hypervisors](https://github.com/HHyter/CyberLab/tree/feature/m04-hypervisors) at commit `9f5748601d6a1ca98c9ce15de5bffd21316d55a8`; `git ls-remote` matched the remote hash. No merge, force-push, tag or M07 work is included.

### Milestones 04–06 — Hypervisors, Inventory and Product UI (pre-acceptance verification record)

- Added typed VMware and VirtualBox adapters, a bounded shell-free command runner, conservative state normalization, and discovery through explicit configuration, PATH, Windows Registry and standard installation directories. The ignored local config points to the operator-supplied VMware executable and three inventory roots. Post-fix read-only smoke found 3 VMware entries (2 stopped from validated VMX evidence, 1 unknown due to a lock marker) and one VirtualBox observation `stopped`. No lifecycle command was issued.
- Fixed **BUG-M04-002**: VMware stopped/suspended detection now requires validated inventory, VMX identity, checkpoint and lock evidence; absence from `vmrun list` alone never means stopped. Start/Resume now request GUI mode for VMware and VirtualBox, and the VM page explains why actions remain unavailable in Vietnamese. Actions are withheld when the provider itself is unavailable, even if a previously persisted VM observation is fresh. An authorized VMware VM can queue lifecycle work without an Asset link; RBAC, freshness, state, idempotency, concurrency and audit checks remain in place. One lock-marked real VMware VM intentionally remains unknown pending owner review.
- Added the PostgreSQL assets, VM links, inventory sync and durable jobs schema as additive migration 20261217_03, with repositories/services/APIs, RBAC, audit, validation, concurrency and recovery tests. After separate owner approval and a verified local backup, applied it to cyberlab and repeated the migration as a no-op.
- Added API-connected React pages for provider/VM inventory, assets, jobs and audit using the current authentication shell and shared same-origin client.
- Fixed a VM-job authorization time-of-check/time-of-use gap: after the service's final provider discovery and adapter executable resolution, the worker rechecks actor activity and `vm:operate`, claim token/lease, and persisted VM freshness/state immediately before the CLI runner. No database session remains open during provider I/O. A PostgreSQL regression changes the actor to a read-only role while provider discovery is blocked and verifies an audited denial with no adapter command.
- Final backend suite after BUG-M04-002: 92 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Targeted M04/M05 suite: 59 passed; BUG-M03-001 regression suite: 9 passed; five isolated SQLite importer regressions passed.
- Frontend: clean isolated `npm ci` using the existing lockfile passed; 24 tests, configured lint, full-source ESLint, strict TypeScript checking across all production JS/JSX source, declarations and Vite config, and 1602-module production build passed.
- Isolated browser workflows verified session persistence/logout/protected routes, dashboard, viewer RBAC, provider status refresh, asset CRUD/archive/duplicate rejection/link/unlink, fake job cancel/success/failure/uncertain, audit, unknown-route handling and 390 px keyboard navigation. A stale raw-state display was fixed and reverified.
- Fixed narrow-screen overflow in Audit, Users and Roles and gave the icon-only mobile Sign out control an accessible name; tested pages fit at 390 px and mobile menu keyboard focus/tab order passed.
- Marked decorative sign-in, shell and dashboard SVGs aria-hidden/non-focusable and added screen-reader text for role-matrix Allowed/Denied states after browser AX inspection found an unnamed login image. This continuation asserted login AX names and the Username → Password → Sign in keyboard order. Actual spoken screen-reader/native-dialog output is NOT RUN because the current request makes it conditional and audio input is unavailable.
- The application DB now runs 20261217_03. Existing users/roles/sessions/audit and legacy row counts were preserved; migration-added permissions were expected. Runtime grants match the least-privilege allowlist. No SQLite import occurred.
- Authenticated provider discovery through the UI previously persisted both local providers, three VMware inventory entries (then `unknown`), one stopped VirtualBox record and eight sync-run records. Post-fix host smoke confirms two VMware stopped and one unknown due to a lock marker; an app refresh is needed to persist the corrected observations. No VM lifecycle commands ran; no VM names, IDs or paths were recorded. Assets, links and jobs contain no records.
- Post-fix authenticated UI refresh is not yet verified: Chrome activation failed twice in desktop automation. UI and health endpoints return HTTP 200; the owner can refresh Virtual machines to persist the new observations. M04 remains pending owner review.
- Automated confirmation/cancellation, duplicate submission, session-expiry, request abort, timer cleanup and JobsPage effect-cleanup checks PASS. Spoken screen-reader/native-dialog announcements are NOT RUN because no suitable audio-input tool is available; this is conditional under the current instruction. Real VM lifecycle and import of real SQLite data remain NOT RUN under the current safety boundaries.
- A local credential was exposed in diagnostic tool output and rotated with owner approval. Both API backends were restarted; the value is not present in repository files.
- The authenticated post-fix provider refresh and owner review remain outstanding. M04–M06 are not marked accepted; no real VM lifecycle action ran.
- Published `feature/m04-hypervisors` at commit `63ba87a2957ef58f524929ec691829786ae7772d` after staged diff, secret-pattern and history checks; the remote ref was verified at the same hash. No merge to `main` was performed.

### Supplemental M04–M06 enhancements — pre-acceptance verification record (2026-12-18)

- Completed ENH-M05-M06-001 VM–Asset integration: create Asset from a discovered VM, search/select and link an existing Asset, explicit link/unlink, Asset/VM detail navigation and authorized lifecycle controls through the existing job path. Guest hostname/IP/OS remain unknown unless verified; atomicity, one-to-one constraints, concurrency, RBAC and audit remain covered by PostgreSQL tests. Migration `20261218_01` is verified in isolated `cyberlab_test` schemas only and has not been applied to `cyberlab`.
- Completed ENH-M04-M06-002 consistency and UX changes: Overview, VM inventory and Host Resources share canonical PostgreSQL data; missing configured CPU/RAM/disk remain null/Unknown; uncertain VM jobs support safe read-only observation refresh and are never replayed. Alert timestamps now communicate freshness without implying live source health; network data remains declared/unverified.
- Expanded the frontend ESLint scope to all `src/**/*.js` and `src/**/*.jsx` after review found the old script omitted legacy pages. Removed a render-time `Date.now()` check from Alerts and made the stored timestamp/source-health explanation explicit.
- Latest backend suite: 100 passed, 0 failed/skipped, 13 subtests passed; Ruff, Mypy (63 source files) and compileall using an external bytecode cache passed. One Starlette/httpx deprecation warning remains.
- In an isolated frontend copy, `npm ci` used the unchanged lockfile and added 180 packages; full-source ESLint, strict JS/JSX typecheck, 26 frontend tests and 1607-module production build passed.
- Isolated browser verification used a temporary schema in `cyberlab_test`: provider refresh displayed four read-only discovered VMs stopped; create-from-VM, Asset details/list, unlink cancellation, Overview counts and audit worked. The temporary schema and listeners were removed. No live DB write, SQLite import or VM power change occurred.
- Read-only checks confirmed `cyberlab` remains at `20261217_03`, lacks the new `registration_source` column, and has one historical uncertain VM job. M04–M06 remain unaccepted; no commit/push, merge, tag or M07 work occurred.
- A local migration-role credential was rotated after a diagnostic error echoed its connection URL. Updated URLs remain only in ignored `backend/.env`; both databases authenticate with the non-superuser migration role. Database data/schema and runtime-role privileges were not changed.

### Milestone 03 — PostgreSQL and Authentication (accepted 2026-12-17)

- Project owner confirmed M03 acceptance on 2026-12-17. The later M05 migration received separate approval and was applied after a verified backup; M03 acceptance remains unchanged.

- Replaced application SQLite runtime access with PostgreSQL through SQLAlchemy 2.0.59, Psycopg 3, and Alembic; added a read-only SQLite migration tool restricted to `*_test` databases.
- Added Argon2id login, hashed server sessions, logout/profile, CSRF/Origin checks, login throttling, RBAC, user/role management, and audit APIs.
- Added React login, protected shell, live database overview, users/roles/profile/audit pages, and real API integration.
- Disabled legacy VM action simulation in M03; VM status is displayed as a stored record and can be stale.
- Added backend security/unit, PostgreSQL integration, and frontend API-client tests. PostgreSQL-backed checks pass on the dedicated test database; browser authentication and management workflows were verified against the local application database.
- Added an interactive local PostgreSQL provisioner that preserves existing databases, creates only missing targets and stores a generated app credential in ignored `backend/.env` without printing it. Verified the PostgreSQL 18.7 service is already bound to loopback; no restart was needed.
- Isolated both PostgreSQL migration verification and integration tests in temporary schemas so pre-existing schemas and rows in `cyberlab_test` are preserved. The app migration refuses an unknown existing schema/revision.
- Hardened `scripts/start.ps1` with a least-privilege database check, loopback readiness checks, and rollback of processes it started on failure; it works with the existing `scripts/stop.ps1`. Added ESLint for the M03 JavaScript/JSX slice. TypeScript checking does not apply to the current JS/JSX source.
- Added Ruff and Mypy checks scoped to M03 backend modules; corrected import ordering and type issues found by the checks.
- Corrected the legacy Alerts page hint so PostgreSQL event records are not mislabeled as demo data.
- Provisioned local `cyberlab`/`cyberlab_test` with a dedicated non-superuser application role, migrated both databases without replacing existing contents, and ran the PostgreSQL suite (17 passed, 13 subtests). A copied SQLite source was imported only to `cyberlab_test`; all 8 legacy rows matched and the original file hash remained unchanged.
- Started backend/frontend locally; Health API returned HTTP 200. The first Admin was created interactively and logged in on Chrome; session persistence, dashboard, users, roles, profile, audit, user create/update/disable, role permission save/restore, logout and protected-route redirect all worked against PostgreSQL. Audit records confirmed the writes without recording passwords or session tokens. One temporary UI test account remains disabled in local `cyberlab`.
- Lowered the one-time local first-admin bootstrap minimum to 6 characters for testing; API user creation and password change still require 12 characters. Added boundary tests and documented the scope.
- Updated agent workflow and roadmap to require vertical slices from M03 onward.
- Final acceptance review added a dedicated non-superuser migration role, PostgreSQL table-scoped runtime grants, an append-only audit privilege boundary, and a guarded local hardening script. Ownership/grants were applied to `cyberlab` after regression tests passed; row counts were preserved.
- Fixed **BUG-M03-001**: migration validation now follows Alembic's linear revision graph instead of rejecting all revisions except a hardcoded head. Added PostgreSQL tests for empty initialization, revision `20261217_01` upgrade/data preservation, head idempotence, unknown revisions/schemas, missing runtime roles, unsupported branches and effective grants. The actual `cyberlab` upgrade and a repeated no-op run both passed.
- Separated test migration and runtime connections with `TEST_MIGRATION_DATABASE_URL`; integration requests run as the application role against their disposable PostgreSQL schema. Latest backend suite: 27 passed, 13 subtests passed, zero failures/skips. Full-repository Ruff still reports seven baseline lint findings in unchanged bootstrap/legacy files; the M03-scoped checks pass.

### Milestone 02 — Project Bootstrap

- Tách hướng dẫn setup Windows và environment samples backend/frontend; thêm settings validation, runner backend và kiểm tra cấu hình trước khi listen.
- Thêm health route tối giản `/api/v1/health`, giới hạn backend/Vite ở loopback, cố định Vite proxy vào backend local.
- Sửa thiếu import `useState` trong trang alerts; thêm automated tests cho settings và health.
- Ghi nhận compileall mặc định bị Windows chặn và workaround bytecode cache đã kiểm chứng; thêm kết quả nghiên cứu tương thích Wazuh chính thức.
- Không cài dependency, sửa schema/database hoặc thay đổi VM/mạng/firewall.

### Milestone 01 — Infrastructure

- Rà soát báo cáo hạ tầng chỉ đọc hiện có và ghi giới hạn xác minh cùng xung đột topology chưa giải quyết vào tiến độ.
- Thêm ignore rule cho inventory host/VM chi tiết để dữ liệu local không bị stage mặc định.
- Không thay đổi VM, mạng, firewall hoặc cấu hình guest.

### Milestone 00 — Architecture Standardization

- Added the canonical v2.0 project tree and layer responsibilities.
- Synchronized agent instructions, prompts, README, system architecture, UI architecture, roadmap, and legacy integration/network references.
- Added Git ignore, line-ending, editor, branch, review, and Conventional Commit guidance.
- Added automatic per-milestone identity, authentication, staged-file review, commit, and feature-branch push steps; merges to `main` still require user acceptance.
- Sanitized host-specific executable/VM paths from shared samples and ignored local hypervisor configuration, disks, and VM state files.
- Normalized Markdown metadata and trailing blank lines in the existing JSX snapshot so `git diff --cached --check` passes; no runtime behavior changed.
- Published M00 on `feature/m00-architecture` as commit `5a58d48`, preserving the `origin/main` parent and leaving M01 assessment local.
- Added `docs/development/technical-debt.md` with TD-001–TD-004, verification states, and follow-up milestones M02/M04.
- Preserved the existing product requirements, API contract, database schema, and observed infrastructure values.
- No application behavior, dependency, database schema, VM, or network configuration was changed.
