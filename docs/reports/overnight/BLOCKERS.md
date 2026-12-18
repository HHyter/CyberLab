# Remaining verification boundaries — M04–M06

## Current status

- M03 remains ACCEPTED. The project owner accepted M04–M06 on 2026-12-18.
- Migration `20261218_01` was separately approved, tested in `cyberlab_test`, backed up and applied to `cyberlab`. It is at Alembic head. All 16 application table row counts remained unchanged; runtime-role grants and new schema constraints passed verification.
- No unresolved implementation blocker prevents the accepted M04–M06 delivery or feature-branch publication. M07 has not started.

## Latest live checks — PASS

- **Host Resources visual check — PASS (read-only, 2026-12-18).** Authenticated Chrome rendered host utilization, project volume and the four PostgreSQL-backed VM records. All four lack known configured vCPU/RAM/storage values; the page correctly displays Unknown and excludes unknown values from totals. The point-in-time host reading was CPU 88.5% and memory 87% used (about 1.9 GB available). No refresh/write or VM operation was issued.
- **Local app readiness — PASS.** PostgreSQL, backend and frontend are available on loopback; UI, Swagger and Health returned HTTP 200 after the dependency ACL recovery below.

## Remaining NOT RUN checks

- **Real VM lifecycle — NOT RUN.** Reason: no real VM power-state change was authorized. Missing prerequisite: separate approval naming an isolated disposable VM and one exact action. Human approval is required only if live lifecycle evidence is desired. Procedure: verify isolation and starting state; approve one start/shutdown/suspend/resume operation; execute only that action; independently verify provider state and job/audit result; never replay an uncertain operation.
- **Import of real SQLite data — NOT RUN.** Reason: only copied fixture data was imported into disposable `cyberlab_test` schemas; no real-data import approval exists. The current importer intentionally rejects `cyberlab`. Human approval and a reviewed production-target import procedure are required only if real import is desired. Procedure: hash and inspect a copy read-only; compare schema, counts, keys, timestamps and relationships in an isolated test schema; verify rollback/idempotency; take and verify a fresh backup; review the exact import plan and obtain separate approval before implementing/running a production-target import.
- **Spoken screen-reader/native-dialog output — NOT RUN.** Reason: the available audio capture returned that this session does not support audio input before any page action. AX names/roles and keyboard checks passed. No intervention is needed for the accepted software scope. Optional procedure: use Narrator or another audio-capable tool on the login and signed-in pages, then test the confirmation dialog in an isolated workflow and verify Cancel causes no mutation.
- **Full WCAG conformance scan — NOT RUN.** Reason: no Axe/Pa11y dependency or browser audit integration exists in the installed project setup; keyboard/focus and accessible-name checks passed. This is not a blocker to the owner-accepted milestone.

## Resolved local app startup issue — dependency ACL

- **Status: RESOLVED.** The ACL on generated files under ignored `frontend/node_modules` allowed writes but not deletion for the operator; no process held the Vite cache file.
- **Recovery:** after the owner ran the narrowly scoped ACL grant in elevated PowerShell, 676 entries were processed with zero failures. Repo-local `npm ci --prefix frontend --no-audit --no-fund` then completed from the existing lockfile and added 180 packages.
- **Verification:** frontend 26 tests, lint, strict JS/JSX typecheck and 1607-module production build passed. `scripts/start.ps1` started both services; UI, Swagger and Health returned HTTP 200 and listened only on 127.0.0.1. Chrome displayed the authenticated live dashboard using PostgreSQL-backed data.
- No database content/schema or real VM state was changed. The app is available at the URLs below while its tracked processes remain running.

## Operational facts

The backup is local and Git-ignored; it was archive-list and SHA-256 verified but not restore-rehearsed. Database credentials remain in ignored `backend/.env`. No downgrade, SQLite import, VM lifecycle action, merge or M07 work was performed.
