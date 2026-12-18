# Remaining verification boundaries — M04–M06

## Current status

- M03 remains ACCEPTED. The project owner accepted M04–M06 on 2026-12-18.
- Migration `20261218_01` was separately approved, tested in `cyberlab_test`, backed up and applied to `cyberlab`. It is at Alembic head. All 16 application table row counts remained unchanged; runtime-role grants and new schema constraints passed verification.
- No unresolved implementation blocker prevents the accepted M04–M06 delivery or feature-branch publication. M07 has not started.

## Remaining NOT RUN checks

- **Real VM lifecycle — NOT RUN.** Reason: no real VM power-state change was authorized. Missing prerequisite: separate approval naming an isolated disposable VM and one exact action. Human approval is required only if live lifecycle evidence is desired. Procedure: verify isolation and starting state; approve one start/shutdown/suspend/resume operation; execute only that action; independently verify provider state and job/audit result; never replay an uncertain operation.
- **Import of real SQLite data — NOT RUN.** Reason: only copied fixture data was imported into disposable `cyberlab_test` schemas; no real-data import approval exists. The current importer intentionally rejects `cyberlab`. Human approval and a reviewed production-target import procedure are required only if real import is desired. Procedure: hash and inspect a copy read-only; compare schema, counts, keys, timestamps and relationships in an isolated test schema; verify rollback/idempotency; take and verify a fresh backup; review the exact import plan and obtain separate approval before implementing/running a production-target import.
- **Spoken screen-reader/native-dialog output — NOT RUN.** Reason: the available audio capture returned that this session does not support audio input before any page action. AX names/roles and keyboard checks passed. No intervention is needed for the accepted software scope. Optional procedure: use Narrator or another audio-capable tool on the login and signed-in pages, then test the confirmation dialog in an isolated workflow and verify Cancel causes no mutation.
- **Live Host Resources visual check — NOT RUN (supplemental).** Reason: navigation from the disposable browser session redirected to login because its session is not valid against the live database. No credentials were entered. The PostgreSQL aggregation contract and null-versus-unknown behavior passed automated integration tests. Optional procedure: sign in at the live UI, open Host Resources, compare its VM count with Overview, and confirm unavailable resource facts render Unknown.
- **Full WCAG conformance scan — NOT RUN.** Reason: no Axe/Pa11y dependency or browser audit integration exists in the installed project setup; keyboard/focus and accessible-name checks passed. This is not a blocker to the owner-accepted milestone.

## Local app startup blocker — dependency filesystem operation

- **Status: BLOCKED (local runtime only).** PostgreSQL is running correctly on loopback and the accepted M00–M06 code/tests pass. Backend and frontend were stopped using the repository script; ports 8000/8011/5173 are free. The repository's ignored frontend/node_modules/vite package is missing.
- **Attempt:** npm ci --no-audit --no-fund from frontend failed with EPERM unlink on generated Vite cache metadata. The file has Modify ACL, no Vite process held it, and a read/write exclusive-open check succeeded. A direct rename/delete diagnostic was rejected by execution policy, so no alternate file API was used.
- **Independent evidence:** all 51 non-Markdown frontend source/config/package files match an isolated clean copy; npm ci, 26 tests, lint, strict typecheck, and 1607-module build pass there.
- **Required recovery:** run npm.cmd ci --prefix frontend --no-audit --no-fund from ordinary host PowerShell outside the restricted process. If it completes, run powershell -ExecutionPolicy Bypass -File .\\scripts\\start.ps1 and confirm /api/v1/health plus the UI root. Human intervention is needed only for this host-side filesystem operation; no credential, database migration, or VM approval is needed.

## Operational facts

The backup is local and Git-ignored; it was archive-list and SHA-256 verified but not restore-rehearsed. Database credentials remain in ignored `backend/.env`. No downgrade, SQLite import, VM lifecycle action, merge or M07 work was performed.
