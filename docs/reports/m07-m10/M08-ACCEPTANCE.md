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
- **BLOCKED:** Guest storage/routes/listeners and Manager service are not verified. The separate Agent endpoint is now selected as the Windows 11 Pro host; its signed MSI is verified but not installed or enrolled.
- **BLOCKED:** Real alert proof; no owner-approved benign event, agent heartbeat, source/rule identity or timestamp evidence exists. No fixture is represented as a real alert.
- **BLOCKED:** live Agent inventory/heartbeat and alert-driven UI evidence; production schema/source parity is recorded separately as PASS in [MVP-GAP-REGISTER.md](../final-integration/MVP-GAP-REGISTER.md), but no real Agent or Wazuh event exists yet.

## Exact remaining procedure

Read the exact guest disk/RAM/interfaces/routes/listeners from the owner-opened `dedicated Wazuh VM` shell. Verify at least 20 GiB free on the volume containing `/var/ossec`; configure Manager with Indexer/vulnerability functions disabled and bind API/agent listeners only to VMnet1. Enroll the Windows 11 Pro host Agent over that host-only path, with its FIM scope limited to one dedicated test folder. Then create one benign file there and capture Agent ID/status plus the genuine alert source/rule/UTC timestamp and the downstream CyberLab records. Do not run attack automation or infer an alert from an installed package.

**Recommendation:** M08 is not ready for owner acceptance.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Current live Agent status — 2026-12-22 04:42 UTC

- Wazuh API now reports the built-in 4.14 manager self-monitor as agent ID `000`, status `active`. This proves the Manager's local self-monitor, not Windows endpoint installation/enrollment.
- The Windows 11 Pro x64 host remains the selected external endpoint. Its official 4.14.11 MSI has valid Wazuh Authenticode signature and matching official SHA-512, but installation is **BLOCKED** because this process is not elevated. No UAC/admin prompt was completed.
- Manager agent/enrollment ports 1514/1515 are not exposed. Opening them, enrolling the endpoint, and generating a FIM alert were not attempted. Exact approval/elevation and downstream real-event acceptance remain necessary.
- Automated Wazuh/PostgreSQL regressions 58/58 and helper suite 28/28 PASS. M08 remains **NOT READY** for owner acceptance.

### Current guest/network evidence — 2026-12-22 04:49 UTC

- Pinned admin key-only SSH passed; Wazuh Manager and gateway services are active. Listener 1514 is host-only and enrollment 1515 is absent. No external Agent or enrollment has occurred.
- UFW status was not readable without sudo authentication. Prior privileged evidence did not permit 1514; no current policy change was attempted.

### Host-side endpoint reachability — 2026-12-22 04:54 UTC

- From Windows over VMnet1, SSH/22 and API gateway/55000 are reachable. Agent port/1514, enrollment/1515, and loopback-only raw API/55001 do not respond. No agent connection or payload was attempted.
- This confirms that the Windows endpoint cannot currently enroll/connect. No firewall or listener change was made.

## Updated live status — 2026-12-23 10:35 UTC

- **PASS — deployed Manager:** Ubuntu Server 24.04.5 guest runs Wazuh Manager/API gateway 4.14.11-1; `/var/ossec` has about 46.5 GB free. Host-only and NAT interfaces/routes are known. Exact UFW status is **NOT VERIFIED** because `sudo -n ufw status verbose` failed with “a password is required”; no firewall change was made.
- **PASS — separately enrolled endpoint:** Windows Wazuh Agent 4.14.11-1 is Running/connected, and a fresh CA-verified Manager API query confirms `<registered-windows-agent>=active`. FIM is restricted to the approved test folder; other listed collection/security modules remain disabled.
- **BLOCKED — genuine live alert:** no FIM event exists. Production Collector remains disabled and `cyberlab` has zero policy/checkpoint rows. A min-level-5 policy would apply to every alert at level 5 or greater; await the exact owner approval before production writes.
- **NOT RUN:** original Kali scenario, production event-to-dashboard chain, actual Narrator speech and real CyberLab VM lifecycle. No M08 acceptance is claimed.

## Agent connection and regression refresh — 2026-12-23 10:44 UTC

- **PASS — live Agent:** owner wrapper reports Agent `4.14.11-1`, WazuhSvc Running/connected, certificate pin validated, MSI not rerun, and FIM remains limited to the approved test folder. No test file or alert was created.
- **PASS — independent Manager API:** CA-verified, read-only API call reports Manager `Wazuh v4.14.11`, two agents, and `<registered-windows-agent>=active`.
- **PASS — targeted regression:** parser 32/32; Wazuh deployment/helper tests 40 passed + 23 subtests; Windows Agent configuration and diagnostic PowerShell scripts PASS.
- **BLOCKED:** genuine production event and downstream Collector/UI chain still require explicit owner approval for the production policy and event. Exact guest UFW output remains unverified.
- **NOT RUN:** Kali scenario, owner-heard Narrator output and real CyberLab VM lifecycle. This is not M08 owner acceptance.
