# M13 — Testing and optimization acceptance record

**Overall:** software verification completed on isolated tests plus local read-only probes; genuine Wazuh/live acceptance remains BLOCKED. **Owner:** PENDING.

| Requirement | Test case | Expected | Actual / evidence | Status |
|---|---|---|---|---|
| M13-001 | M13-001-T01..T03 | Reconcile ticket evidence and distinguish fixture from live | M07–M10 inherited status retained; all 37 M11–M14 tickets mapped in `PROGRESS.md`; fixture measurements labeled as fixtures | PASS |
| M13-002 | M13-002-T01..T03 | Clean full-stack regression, no production target or lockfile drift | Full backend/frontend/static checks passed; npm lock unchanged; no source tests target `cyberlab` | PASS |
| M13-003 | M13-003-T01..T03 | Test migration/restore, preserve sample data and role separation | Isolated M14 backup/restore round-trip and application read passed; `cyberlab` migration was separately backed up, authorized and verified | PASS |
| M13-004 | M13-004-T01..T03 | Security negatives, permissions, audit and secret hygiene | Auth/RBAC/CSRF, PostgreSQL least-privilege, formula escaping, error redaction, dependency audit and secret-pattern scan passed; no unresolved P0 software issue found | PASS |
| M13-005 | M13-005-T01..T03 | Bounded measurements with environment and truthful attribution | 30 isolated PostgreSQL alert API calls: p50 11.33 ms, p95 12.00 ms, max 83.23 ms. 10 isolated notification fixture commits to WebSocket: p50 13.25 ms, p95/max 54.35 ms. RAM before/after 6.16/6.14 GiB; CPU averages 1.7%/4.0% around 30 local Health calls. Fixture is not live Wazuh evidence | PASS |
| M13-006 | M13-006-T01..T03 | Exact owner actions/prerequisites and rollback sequence are documented | `BLOCKERS.md`, `OWNER-UAT.md`, `OWNER-APPROVAL.md` and operations runbook separate live/network/DB/Git gates with specific next steps | PASS |
| M13-007 | M13-007-T01..T03 | One genuine approved alert through DB/notification/incident and verified isolation | No Wazuh Windows service, guest/source/host trust or genuine event exists; no live record was fabricated. Rollback of a live deployment is therefore NOT RUN | BLOCKED |
| M13-008 | M13-008-T01..T03 | Evidence counts reconcile; no false final acceptance | 29 VERIFIED / 4 IMPLEMENTED / 4 BLOCKED; 112 assertions are 97 PASS / 15 BLOCKED; owner status remains PENDING; no final acceptance is inferred | PASS |

## Regression commands/results

- Workspace and refreshed extracted candidate r2: `python -m pytest -q` — 153 passed + 13 subtests each, one Starlette/httpx deprecation warning, exit 0; both used isolated schemas in `cyberlab_test`.
- Backend static: Ruff, full Mypy across app/tests/migrations (103 files), `compileall` with an external `PYTHONPYCACHEPREFIX`, and `pip check` — PASS.
- Workspace and refreshed extracted candidate r2 frontend: clean lockfile install, 48 tests, full JS/JSX typecheck, lint, 1,616-module Vite build and `npm audit` — PASS (0 vulnerabilities).
- Final secret-pattern scan found 0 high-confidence matches across 383 non-ignored project files; no files were staged.
- Runtime read-only checks: API/Health/UI 200, OpenAPI exposes required M11/M12 routes, PostgreSQL 18 loopback-only. No Wazuh service and no running VMware/VirtualBox VM.

## Limits

Latency numbers come from the local 16 GiB host and isolated `cyberlab_test`/loopback paths, with small bounded samples. They are not production load tests, an SLA, or proof of alert-to-toast performance from Wazuh. A headless Chrome/CDP launch was blocked by platform policy before process creation; browser accessibility, actual screen-reader audio and live L01–L04 remain unverified.
