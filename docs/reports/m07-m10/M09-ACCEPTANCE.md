# M09 — Security Alert Management: kết quả kỹ thuật

**Software gate:** VERIFIED trong PostgreSQL test database / disposable schemas và fake read-only source.
**Live gate:** BLOCKED — chưa đọc/ingest alert thật.
**Owner:** PENDING.

## Implemented and verified

- Migration `20261218_02` thêm security agents, alerts, source checkpoints và quarantine metadata; `20261218_03` thêm policies/incidents/notifications. Cả hai đã chạy trong disposable schemas của `cyberlab_test` và được áp dụng vào `cyberlab` ngày 2026-12-19 sau backup đã xác minh. Database hiện ở `20261218_03`; 16 bảng cũ giữ nguyên row counts, 10 bảng mới rỗng. Chưa có source/alert thật.
- Parser JSONL xử lý Unicode, invalid JSON/UTF-8, partial/oversized records, quarantine digest/offset, and resume after malformed input. Raw payload is immutable, never included in log labels/errors/UI summaries.
- Read-only Manager API verifies CA, compatible version and credentials; SFTP requires pinned host key, stable file identity, regular-file checks, strict path and bounded read. Tests assert no remote write, rename, delete or command execution.
- Worker starts disabled, uses bounded polling/backoff and a PostgreSQL advisory lock; initial historical backlog is skipped, records/cursor/policy effects persist transactionally, duplicate replay is idempotent, and degraded source state is distinct from zero alerts.
- Agent/alert API, RBAC, pagination, triage and connected UI are covered by PostgreSQL integration and frontend API/source tests. Alert filters now match the API contract (`severity`, `agent_id`, `rule_id`, `source_ip`, `triage_status`, UTC `from`/`to`); local-time UI inputs are converted to UTC and invalid values return 422.

## Verified results

- Migration idempotence, predecessor-row preservation, indexes and runtime least privilege: PostgreSQL isolated tests.
- Deduplication, manager namespaces, malformed input, quarantine, partial records, rollback, source failure/recovery, checkpoint advancement, immutable raw evidence and RBAC: full backend suite.
- Alert view includes explicit loading/empty/error/permission states; viewer cannot access raw alert endpoints. Browser-local fixtures verified loading, empty, HTTP error/retry, pagination, viewer action suppression, escaped XSS-shaped text, and cancellation without contacting the API or database. A double-click reproduced duplicate triage requests; per-alert in-flight protection fixed it and was rechecked at one mutation. Frontend uses React text rendering rather than unsafe raw HTML.
- PostgreSQL filter regression verifies each alert filter, combined filtering, backward-compatible status alias, invalid IP/agent/time inputs and inclusive event time boundaries. Browser-local fixture confirms the UI sends all filters with explicit UTC timestamps. The page displays the manager key, source event time, ingest time and distinct stale-source text.
- Isolated PostgreSQL-backed alert-list API sample: 30 `TestClient` requests, p50 21.11 ms, p95 35.18 ms, max 149.20 ms; below the roadmap's <2 s API goal. This does not measure Manager/SFTP latency or real-source ingest lag.
- Current final suite commands and counts are in [TEST-RESULTS.md](TEST-RESULTS.md).

## Live gate

**BLOCKED:** no verified Wazuh Manager, API CA/credentials, SSH host key/reader, alerts file or approved database-write scope. No alert record was written to `cyberlab`; no fake alert was used to claim real detection. Live replay/restart/rotation evidence, Manager/SFTP latency and real-source ingest-lag sample are unavailable until approved source/data exists.

**Recommendation:** software acceptance is ready for review; M09 is not ready for live or owner acceptance.

## Current live source status — 2026-12-23 10:35 UTC

- **PASS:** API CA verification and pinned SSH/SFTP source access are established; Manager 4.14.11-1 and the separately enrolled Windows Agent 4.14.11-1 are active. Manager API independently reports `<registered-windows-agent>=active`.
- **PASS — production source safety:** production `cyberlab` is at `20261221_03`, has zero `local-manager` checkpoints, and the Collector remains disabled. Current production UI/API are available on loopback with job, inventory, metrics and Collector workers disabled. No application row or event was written.
- **BLOCKED:** M09-011's real production ingestion is still pending the one-event owner gate; the existing genuine event evidence was isolated in `cyberlab_test` and came from built-in Manager agent `000`, not the newly connected Windows Agent. Do not count it as production evidence.
- No source payload or credentials were emitted. M09 remains not ready for live/owner acceptance.
