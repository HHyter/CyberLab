# Decisions

## M04

1. Preserve the M03 layered backend and create typed integration contracts in `backend/app/integrations`; keep CLI calls out of API routes and services.
2. Resolve provider binaries from explicit absolute configuration, known local install paths, then `PATH`. Reject relative/invalid explicit overrides.
3. Keep VMware VMs absent from `vmrun list` in `unknown`: the list proves only active membership, not stopped state. This resolves the apparent M04 ticket wording conflict in favor of the existing TD-002 security requirement.
4. Expose provider discovery through `GET /api/v1/hypervisors` with `inventory:read`; keep lifecycle operations on a distinct `vm:operate` + Origin/CSRF route. Only inventory identities can be targeted.
5. Do not run actual VM lifecycle commands during automated checks. Use fakes and leave operator initiated real host acceptance pending.
6. User approved a standalone `assets` table and canonical schema documentation update for M05 assets and VM-to-asset relationships. Application database migrations are still prohibited without explicit approval; use test database schemas only.

## Evidence

- M04 tests, PostgreSQL API/RBAC/audit test, full backend gate, and local host smoke are recorded in `TEST-RESULTS.md`.

## M05

1. Keep `20261217_03` additive to M03 head and test it only in temporary schemas inside `cyberlab_test`; do not migrate `cyberlab` or import legacy SQLite data without explicit approval.
2. Add `assets` as a first-class table and update canonical `docs/03-database.md`, per user decision. VM–asset association is explicit and one-to-one; link/unlink never deletes either entity.
3. Retain ownership separation: migration role owns schema objects; runtime role receives narrowly scoped DML and cannot create schema objects, change audit history or update Alembic revision.
4. Lifecycle jobs are durable and single-attempt. Reauthorize and compare current provider observation at dispatch; an ambiguous outcome becomes `uncertain` and is never automatically replayed.
5. Reconciler and recovery use bounded intervals/leases. Incomplete provider scans do not mark inventory absent; a complete empty scan marks persisted VMs stale but does not delete them.

## M06

1. Reuse the existing React/Vite JavaScript/JSX application and integrate actual /api/v1 routes through the shared client. Do not claim full TypeScript conversion; configured `tsc` checks production JavaScript/JSX source, declarations and Vite config, while test modules are exercised separately by Node tests.
2. Keep browser and PostgreSQL test records in isolated cyberlab_test schemas. Clearly label fake-adapter scenarios; do not represent them as live provider outcomes.
3. The browser now has evidence for login/reload/logout, protected routes, dashboard, viewer RBAC, read-only provider refresh, asset CRUD/duplicate rejection/link/unlink, fake job cancel/success/failure/uncertain, audit and 390 px keyboard navigation. Screen-reader and selected interaction cleanup cases remain NOT RUN.
4. A successful VM job must persist the latest verified raw observation with its normalized state. Regression test verifies this after the browser exposed stale raw_state.
5. Accept IPv4 and bracketed IPv6 loopback proxy targets; reject non-loopback API targets. Keep table widths and mobile navigation focus behavior accessible.

## Handover gates

- The owner separately approved migration `20261217_03`; it is now applied to cyberlab after local backup verification. No downgrade or SQLite import was performed.
- Both configured hypervisor executables passed read-only detection/inventory. Real VM lifecycle remains NOT RUN.
- M03 and M04–M06 are accepted by the project owner. Migrations `20261217_03` and `20261218_01` were separately approved and applied with verified backups. No M07, SQLite import, real VM lifecycle action or Git history rewrite was performed.
