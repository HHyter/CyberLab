# Changelog

Project changes are recorded by milestone. Entries describe committed or locally prepared work only; they do not imply a milestone has been accepted.

## Unreleased

### Milestone 03 — PostgreSQL and Authentication (in progress)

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
