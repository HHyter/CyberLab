# M11 — Real-time Notifications acceptance record

**Overall:** software implemented and regression verified with live delivery still BLOCKED. **Owner:** PENDING. This is not M11 owner acceptance.

| Requirement | Test case | Expected | Actual / evidence | Status |
|---|---|---|---|---|
| M11-001 | M11-001-T01..T03 | Reuse M10 durable per-user intent; no invented recipient rule or Git mutation | Existing intent path mapped; no all-user fallback; no Git action. `backend/tests/test_m07_security_postgres.py`; `pytest -q` | PASS |
| M11-002 | M11-002-T01..T04 | PostgreSQL persistence, idempotency, preferences and transaction rollback | Fresh/upgrade disposable schemas, repeat event uniqueness, preferences persistence, rollback path covered in PostgreSQL suite | PASS |
| M11-003 | M11-003-T01..T03 | 401 unauthenticated, owner-scoped reads/counts and stable pagination | API integration checks passed; payload is redacted and role scoped | PASS |
| M11-004 | M11-004-T01..T03 | Owner-only read/read-all, high-water boundary, CSRF and preference validation | Cross-user access, idempotent reads, high-water cutoff and invalid preference checks pass | PASS |
| M11-005 | M11-005-T01..T03 | Session/Origin validation, revocation, bounded connections and cleanup | WebSocket integration verifies invalid Origin/session, valid session, revocation and cleanup; bounded hub tests pass | PASS |
| M11-006 | M11-006-T01..T03 | Commit-before-dispatch; durable REST recovery after dispatch failure | Rollback emits no event; committed notification remains recoverable and deduplicated | PASS |
| M11-007 | M11-007-T01..T03 | Frontend dedupe, bounded reconnect, REST reconciliation, account cleanup | `frontend/src/features/notifications/notificationConnection.test.js`; timer/abort cleanup tests pass | PASS |
| M11-008 | M11-008-T01..T03 | Notification center, own read controls, accessible toast and preferences | API and client connection logic implemented; component source/API contract checks exist. Browser keyboard, focus and accessibility-tree acceptance is unavailable in this session | IMPLEMENTED; T03 BLOCKED |
| M11-009 | M11-009-T01..T03 | Isolated end-to-end workflow and fixture timing labeled correctly | Full suite plus 10 fixture commits delivered to authenticated WebSocket TestClient: p50 13.25 ms, p95/max 54.35 ms. Output explicitly says `not-live-Wazuh` | PASS |
| M11-010 | M11-010-T01..T03 | Genuine owner-approved alert reaches the intended recipient/toast and measured SLA | No Windows Wazuh service, no verified guest/source, no genuine alert, and recipient-role approval/UAT pending. No synthetic live record was written | BLOCKED |

## Test evidence

- `backend\.venv\Scripts\python.exe -m pytest -q` — 153 passed plus 13 subtests; one Starlette/httpx deprecation warning; exit 0 after the fixture timing regression was added.
- `backend\.venv\Scripts\python.exe -m pytest tests\test_m07_security_postgres.py::test_notification_fixture_commit_to_websocket_latency_sample -s -q` — 1 passed; 10 isolated `cyberlab_test` fixture events; p50 13.25 ms, p95/max 54.35 ms. This does not measure Wazuh source-to-browser latency.
- `frontend` typecheck, lint, and all 48 workspace tests pass; notification tests cover duplicate IDs, reconnect reconciliation and timer cleanup.

## Remaining procedure

After the owner provides a verified live source and selects the notification recipient roles, ingest one genuine benign event, observe one persisted notification and browser toast, and measure the client receipt time with the clock basis recorded. Then manually verify keyboard focus, accessible names/live region and actual screen-reader output. Keep fixture and live timing reports separate.
