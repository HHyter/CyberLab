# M08 — Security Agent and Lab: kết quả kỹ thuật

**Software gate:** VERIFIED cho PostgreSQL agent inventory/API/RBAC/UI và fake-provider regression.
**Live gate:** BLOCKED.
**Owner:** PENDING.

## Scope and evidence

- Agent identity có namespace `manager_key + external_id`; repeated sync cập nhật cùng agent, manager outage/empty response không xóa agent; missing/unknown fields giữ `unknown`/`None`.
- Mapping/unmapping asset không xóa agent hoặc alert history. Agent/alert entities không được tự suy ra từ hostname/IP.
- Admin/analyst/summary viewer/operator authorization được kiểm tra ở server; viewer chỉ nhận summary, operator không triage/security-write.
- Isolated PostgreSQL tests kiểm tra sync, manager namespace, mapping/unmapping retention, RBAC và migration privilege.
- `Metasploitable2` không được chọn làm Wazuh target. Topology còn xung đột giữa tài liệu; không thay đổi network/VM.

## Status

- **PASS:** Software-side agent persistence, status normalization, repeat sync, namespacing, mapping retention and role enforcement.
- **PASS:** No VM, guest, network, firewall, Kali attack or benign event action was performed.
- **BLOCKED:** Guest isolation and agent enrollment; no running/approved guest target and no topology decision.
- **BLOCKED:** Real alert proof; no owner-approved benign event, agent heartbeat, source/rule identity or timestamp evidence exists. No fixture is represented as a real alert.
- **BLOCKED:** direct owner UI review because new M07–M10 schema is not applied to live `cyberlab` and authenticated owner browser workflow was not used.

## Exact remaining procedure

Owner selects a supported guest and target, resolves the network topology conflict, verifies no physical bridge/forwarding from the guest, approves installation/enrollment, and approves one dedicated benign monitored-file change. Capture agent ID/status and resulting real alert source/rule/UTC timestamp; do not run attack automation. Record the exact decision and redacted evidence before marking live PASS.

**Recommendation:** M08 is not ready for owner acceptance.
