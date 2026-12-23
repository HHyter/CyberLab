# M10 — Incident and Policy Management: kết quả kỹ thuật

**Software gate:** VERIFIED trong schema PostgreSQL cô lập và API tests.
**Live gate:** BLOCKED — chưa có genuine alert / live incident approval.
**Owner:** PENDING.

## Implemented and verified

- PostgreSQL policy, incident, alert association, assignment, comment, append-only history and notification-intent tables are added through forward-only additive migrations.
- Incident state transitions require resolution before `resolved`, only `resolved` can be closed, and reopening needs a reason. Concurrent link/transition requests, duplicate alert links and idempotent auto-incident behavior are exercised.
- Admin/analyst writes and assignment are server-authorized; inactive/non-analyst assignees are rejected. Operator cannot create incidents or triage. Viewer can read only the allowlisted summary `id,title,priority,status,created_at,updated_at`; viewer detail/comments/evidence/mutations remain 403.
- Analyst incident metadata PATCH is limited to title/description/priority; status/assignee/evidence cannot be changed through it. Timeline/audit reflect metadata, link, comment, assignment and transitions.
- Persistence across app recreation is verified on the disposable PostgreSQL test schema: a newly created FastAPI app/client reauthenticates the analyst and reads saved incident metadata, status, assignment, alert link and comment. Separately, `cyberlab` now has migration head `20261218_03`; its incident/policy tables are empty and verified least-privilege. No live alert or incident row has been written, and production data workflow is not certified.
- Auto-policy effect and durable per-recipient notification intent are in the same PostgreSQL transaction as alert/cursor; delivery transport remains outside M10 (M11 not started).
- Recipient selection currently limits intent to active admin/analyst users and excludes viewer/operator. The product spec does not explicitly name recipient roles, so this is provisional: owner confirmation remains required by M10-007-T03 before live reliance.
- UI pages use the real API client, show no mock incident/policy/alert records, and hide analyst details/assignee queries for summary-only viewers.

## Tests

Full PostgreSQL/backend and frontend results: [TEST-RESULTS.md](TEST-RESULTS.md). The isolated API suite includes unauthorized 401, role 403, missing 404, conflict 409 and validation 422 outcomes; migration tests assert retained predecessor rows and runtime grants. Frontend includes the new viewer-safe page source contract and existing confirmation, duplicate-write and timer-cleanup cases.

## Live gate

**BLOCKED:** no genuine Wazuh alert exists in an approved source. `cyberlab` is at revision `20261218_03`, and its new alert/incident/policy tables remain empty. No alert, incident or related audit record was written. A real workflow requires guest/source access and a genuine source event; do not use test fixtures as live evidence.

## Recommendation

M10 software workflow is ready for source review. M10 and combined M07–M10 are **NOT READY for owner acceptance** until real-source and owner UAT gates are completed. No M11 delivery or service is included.

## Current live policy/event status — 2026-12-23 10:35 UTC

- **PASS — production baseline only:** read-only checks confirm `cyberlab`/`public` at Alembic `20261221_03`, no security policies and no Collector checkpoint. The production UI/API are running from current source with all background workers disabled. No production policy, incident, notification, alert, audit row or migration was written.
- **BLOCKED — live incident/notification path:** the Windows Agent is active, but no genuine production FIM event exists and Collector remains disabled. The current minimum-rule-level policy applies to every Wazuh alert at or above its threshold; the owner has not approved the level-5 policy and one event yet.
- Isolated `cyberlab_test` workflow evidence is not production evidence. M10 is not ready for live or owner acceptance.
