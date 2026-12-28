# Blockers — M07–M10

Current operational status is recorded in the most recent **Current P0 target blocker — 2026-12-28** section below. The older dated records following it are historical; earlier sections marked “current” are superseded where they conflict with the 2026-12-28 status.

## Historical live blocker snapshot — 2026-12-23 16:00 UTC

The current state supersedes the 2026-12-22 matrix for live Wazuh availability. Historical PASS evidence remains valid for its recorded time and scope.

| Gate | Current status | Evidence and exact remaining step |
|---|---|---|
| M07 guest and Manager | **PASS — live guest/API verified** | Exact Wazuh VM is running; pinned SSH succeeds; Ubuntu 24.04 amd64 and Manager service active. CA-verified API reports Wazuh 4.14.11 and two agents. |
| M08 Windows Agent | **PASS — current heartbeat verified** | Current API reports `<registered-windows-agent>=active`; owner wrapper reports Agent `4.14.11-1` Running/connected, FIM-only. No event was created. |
| M09/M10 production event chain | **BLOCKED — approval gate remains** | Production Collector is disabled and no event/policy/checkpoint was written. The previously requested approval covers one genuine FIM event and a global level-5 policy; wait for explicit approval before production writes. |
| M12 spoken screen reader | **NOT RUN** | Owner must listen to Narrator and report the actual announcement/focus result. Do not infer speech from DOM or accessibility tree. |
| M14 VM lifecycle and owner acceptance | **NOT RUN / PENDING** | App-mediated real VM transition not exercised. Do not use the Wazuh Manager guest for lifecycle validation. M07–M14 remain unaccepted. |

Host-only probes for 22/1514/1515/55000 pass; NAT-address probes fail. Guest default route remains NAT and effective UFW rules are unverified without interactive sudo. Production and isolated UAT app/API health return HTTP 200 on loopback (`5173/8000`, `5175/8012`). Owner directed skipping RAM measurement. No database, network, firewall, VM configuration or Git mutation occurred.

## Historical verified blocker matrix — 2026-12-22 06:18 UTC

This matrix supersedes older rows below that say the guest, Manager or source has not been authenticated or installed. Historical entries remain below for traceability.

| Gate | Current status | Evidence and exact remaining step |
|---|---|---|
| M07 guest and Manager | **PASS for isolated live Manager smoke; owner acceptance pending** | Pinned SSH confirms Ubuntu Server 24.04.5, Manager 4.14.11-1 active, host-only gateway and read-only SFTP. One genuine local FIM event passed only into isolated `cyberlab_test`. No production ingest. |
| M08 external Agent | **BLOCKED** | Windows MSI is signature/hash verified but no Wazuh service is installed because the current token is not Administrator. Guest UFW allows only host-only 22/55000; 1514 is filtered and 1515 is not listening. Owner must use elevated PowerShell for the endpoint install; only then apply a specifically scoped host-only transport/enrollment plan and verify heartbeat. |
| M09/M10 production event chain | **BLOCKED** | Isolated genuine event chain passed, but production Collector is disabled and no production event was written. Needs explicit scoped approval for one genuine event and its database/UI effects; never copy test records. |
| M11 live toast/recipient | **BLOCKED** | Browser role/UAT and isolated API notification are verified, but no production notification was sent and recipient policy needs owner selection. Run one approved live event after M09/M10 gate. |
| M12 spoken screen reader | **NOT RUN** | Keyboard, focus, dialog and 390px Browser UAT passed; actual speech needs compatible audio-input or an owner/listener. Do not infer speech from AX data. |
| M13 live performance | **PARTIAL** | Existing fixture benchmarks and one isolated event are evidence only; no production source-to-toast latency set exists. Measure after live event gate. |
| M14 lifecycle, release and owner acceptance | **NOT RUN / PENDING** | No exact real VM/action was authorized; M07–M14 are unaccepted. Current diff remains local/uncommitted. Owner review is required; do not publish without exact reviewed set. |
| Old UAT process cleanup | **BLOCKED by host policy** | Ports 5174/8011 are still HTTP 200. The exact guarded stop was rejected before execution. No alternate termination path was used; owner can stop those exact UAT processes in an authorized session. |

## Historical blocker table (superseded by current matrix)

Không có blocker nào cản trở thêm isolated software work. Các mục dưới đây chỉ chặn thao tác live hoặc owner acceptance; không được tự động vượt qua.

| Ticket/gate | Exact blocker | Attempted diagnostics | Required approval/prerequisite | Human intervention? | Exact remaining acceptance procedure |
|---|---|---|---|---|---|
| M07-002/003/006/007 | Candidate target is VMware Ubuntu 64-bit, but its prior console start reached GNOME login. No guest credential or SSH key is configured; guest OS release, free RAM/disk, routes/listeners and egress remain unknown. Host VMX showed NAT + VMnet1 and no bridge; NAT can permit outbound. Manager-only sizing floor and maintenance duration remain unpublished. | Read-only VMX/NIC and VMware Tools checks, one previously authorized start/soft-stop, current running list 0. Also checked the ignored `.env` variable names and user SSH directory: no Wazuh/guest credential variables or `.ssh` directory. No package/network/database change on the guest. | Owner's 2026-12-19 direction authorizes necessary in-scope remediation; the remaining prerequisite is local guest authentication/read-only facts. No credential should be sent in chat. | Yes — guest credential/access is genuinely missing | Sign into the VMware Ubuntu console locally and run the read-only commands in `OWNER-UAT.md`; verify supported OS, architecture, actual resources and no unauthorized route/egress. Then verify repository key/package signature and current support. Install only the pinned Manager candidate if capacity supports it; no Indexer/Dashboard/Filebeat. Do not brute-force or reset the guest password. |
| M08-001/002/006 | Guest isolation/forwarding is unverified. VMware host configuration NAT + VMnet1 is not guest route evidence; Metasploitable2 topology differs across old documents. No Wazuh Agent/event exists. | Read-only VMX/provider checks and previous guest console observation; no scan, agent installation, network modification or synthetic event. | Local guest authentication and sanitized route output. Broad owner instruction authorizes safe in-scope changes after these facts; no approval question remains. | Yes — guest authentication/facts are missing | Verify interfaces/routes and no physical bridge or out-of-scope egress. Prefer one local benign FIM path on the supported Manager/Agent guest for the first real event; keep Kali/Metasploitable2 optional until isolation is proven. Enroll the least-privilege agent and capture genuine source/rule/UTC evidence. No exploit/brute force. |
| M09-011 | No Wazuh Manager, Agent, source file, CA/host key, reader credential or live ingestion exists. | Adapter/parser/worker and PostgreSQL path passed in fake-source/disposable-schema tests; `cyberlab` migration is now at `20261218_03` with empty alert tables. | Guest access is required to create the Manager/source; reader credentials and host trust must be generated locally, never in chat. | Yes — guest access and source credentials are missing | Install/configure the authorized Manager candidate after guest preflight; create one read-only source identity and verify CA/host key. Poll one genuine benign alert once; compare source ID/hash/times/checkpoint/API/DB, dedupe and restart resume. Do not synthesize records. |
| M10-009/010 | `cyberlab` schema migration is complete, but it contains no real alerts or incidents. No Admin/analyst browser session was available to this run; no genuine source exists. | Full backend/frontend software suite passed; app started, UI/Swagger/health return 200, unauthenticated security APIs return 401; post-migration row counts/roles verified. No policy, alert or incident row was written. | Owner's broad instruction authorizes the live workflow once genuine source evidence exists. Missing guest/source access is the current blocker; Git publish follows final diff review. | Yes — guest/source access and an authenticated local user session are missing | After M07–M09 source is live, ingest one genuine alert, then as an authorized analyst run assignment/comment/transitions and verify audit/history/notification intent, idempotency and persistence. Owner signs off; do not use fixtures or create a synthetic incident. |
| M07–M10 Git | No commit/push has occurred; the current local diff has not yet completed final staged review after the latest database/docs changes. | Branch/history were previously checked; the current file list and new documentation changes still need a complete staged diff/secret scan. | Owner's 2026-12-19 direction authorizes publish after all required checks. No merge/force-push. | No — agent can finish final review autonomously | Complete full diff and secret scan, stage only intended files, inspect staged diff, confirm remote ancestry/ref, commit/push `feature/m07-wazuh` only if branch still has no conflicting remote history. |

## Resource-gate update — 2026-12-18 15:52 UTC

The sequential frontend unit rerun passed 38/38 after a 2.43 GiB preflight. The next resource-only sample (15:43:02 UTC) showed 1.68 GiB free, below the 2 GiB floor. On resuming, a read-only sample at 15:52:33 UTC showed 2.18 GiB free and 88.1% average CPU over three one-second samples; that small margin after a low-memory event is not stable headroom. These samples did not refresh provider/service/disk state. Defer a guest start, build, or full suite until a fresh sample shows stable available RAM. Stop only temporary resources started by the validation agent.

Follow-up at 22:16:56 UTC: preflight RAM 4.90 GiB, CPU samples 100%; the backend suite then passed 144 tests + 13 subtests in 74.99 seconds using sequential pytest. At 22:18:34 UTC RAM was 5.42 GiB and CPU samples remained 100%. No provider/service/disk state was refreshed. The suite is complete; defer additional CPU-heavy builds/checks until utilization eases.

At 22:23:58 UTC RAM was 6.29 GiB free. Read-only process counters at 22:24:39 UTC showed total CPU still at 100%, led by `MsMpEng`; Python/pytest was no longer running. No process was stopped or security setting changed. The CPU saturation is an operational constraint to recheck before the next build; do not interrupt Defender or user workloads.

Resource-only follow-up at 22:27:36 UTC measured 6.32 GiB free RAM and 100% mean total CPU over three one-second samples. This did not refresh provider/service/disk state or attribute CPU load. Do not start CPU-heavy work while saturation persists; no process, service, VM, or security setting was changed.

At 22:29:48 UTC a further resource-only sample measured 6.53 GiB free RAM and 99.0% mean total CPU (97.7%, 99.6%, 99.7%). CPU remains near saturation; defer CPU-heavy work. No process, service, VM, or security setting was changed.

At 22:34:21 UTC the read-only host refresh found VMware and VirtualBox running lists empty, VirtualBox 7.2.20r175154 with one registered VM, PostgreSQL 18 Running, no Wazuh Windows service, and C:/D: free space of 25.97/129.72 GiB. This did not identify a guest OS or route and did not change host/VM state.

The high-CPU condition later eased: Processor(_Total) samples at 22:35:58–22:36:00 UTC were 10.9%, 10.9%, and 11.4%; at 22:40:04 UTC RAM was 6.96 GiB free and CPU mean was 2.0%. Clean frontend install/typecheck/lint/tests/build and backend full suite were then rerun and passed sequentially (see TEST-RESULTS.md). The live Wazuh/guest gate remains blocked by unselected target and pending exact VM/package/network approvals, not by the earlier transient CPU sample.

## Live guest follow-up — 2026-12-21 12:51 UTC

- `vmrun getGuestIPAddress` succeeded for the owner-opened VMware VM, but the address was withheld. Host TCP probes to guest SSH/22 and Wazuh API/55000 both returned closed. No credentials were attempted, and no guest package/configuration or network setting was changed.
- The current official 4.14 Manager-only requirement is 2 GiB/2 CPU minimum, 4 GiB/8 CPU recommended, plus 20 GB free at `/var/ossec` before first start. VMX metadata meets only the minimum. Actual OS, free capacity, routes and isolation remain unknown; package checksum/signature is NOT RUN.
- Next action still requires owner-provided read-only guest command output, followed by an exact installation/rollback plan and scoped approval before installing Manager/Agent or opening SSH/API access.

## Package / host follow-up — 2026-12-21 13:14 UTC

- Manager and Agent 4.14.11 Ubuntu amd64 packages now have a PASS SHA-512 comparison against the official HTTPS sidecars. This does not satisfy package GPG verification: `gpg`/`gpgv` are absent, and no system tool was installed. Public artifacts remain in `%TEMP%` only.
- The package-signature portion remains a prerequisite before installation. The main live blocker is still missing guest-side OS/resource/route/listener/package evidence; owner has opened the VM but has not provided terminal output. SSH/55000 remain closed from the host, so no authenticated automation or collector connection exists.
- No Wazuh/SSH install, configuration, firewall/network change, guest operation, production DB write, or event occurred.

## Wazuh guest installer handoff — 2026-12-21 16:04 UTC

- **Resolved:** `dedicated Wazuh VM` PCIe startup dialog. Added PCIe root ports/valid device slots only in that new VMX; boot reached official Ubuntu Server 24.04.5 live installer.
- **Owner action required:** Profile configuration needs a local sudo username/password; credential entry is handoff-only. Confirm Ubuntu target is the newly created 60 GB virtual disk and select OpenSSH. Installer is currently waiting; OS disk install not yet confirmed.
- **Verification:** stable pre-start RAM 4.07/4.06/4.05 GiB, post-start 4.84/4.82/4.67 GiB; 2 vCPU/4096 MiB, NAT+VMnet1; no other VMs started. Wazuh Agent DEB embedded GPG signature and all signed member hashes/sizes PASS.
- **Remaining gates:** guest facts/SSH host key, >=20 GiB `/var/ossec` free before Manager start, scoped install and live no-Indexer smoke, Collector/auth/read-only SFTP, genuine benign FIM approval and evidence. No Wazuh install, DB write/migration, network change, existing VM operation, or Git write.
## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Current blockers — 2026-12-22 04:42 UTC

| Item | Status | Exact remaining prerequisite |
|---|---|---|
| External Windows Agent | BLOCKED | Run installation in an elevated Administrator session. Then obtain scoped approval before opening only the required VMnet1 agent/enrollment ports and enrolling the host. Signed MSI is already verified. |
| Genuine FIM event to production | BLOCKED | Approve one specific benign file creation in an agreed isolated FIM folder, enabling the Collector worker for one controlled verification, and writing that real alert to `cyberlab`; verify Dashboard, Notification, Incident, Audit and CSV. Collector remains disabled and current history is skipped. |
| Screen-reader speech | NOT RUN | No compatible audio input is available for the current browser automation. Only owner listening in Narrator/a suitable screen reader can verify spoken output. Existing AX-tree/keyboard evidence is not speech evidence. |
| Live VM lifecycle | NOT RUN | Requires choosing the exact test VM and approving the exact power transition; no real VM operation was issued. |

Independent checks are complete for this checkpoint. No production writes or unapproved network/service changes were made.

### Guest access refinement — 2026-12-22 04:49 UTC

- Key-only pinned SSH is available for non-privileged guest reads, so OS/resource/service checks no longer need an owner login prompt.
- Guest sudo remains a separate gate: `sudo -n ufw status verbose` requires authentication. Listener 1514 is host-only; 1515 is absent. Keep external Agent installation and any UFW change blocked until Windows elevation and the approved endpoint/network scope are available.

### Host-side TCP reachability — 2026-12-22 04:54 UTC

- **PASS:** 22/55000 reachable on VMnet1. **No response:** 1514/1515/55001; the latter is loopback-only, while agent/enrollment are unavailable from the host.
- **NOT RUN:** FIM configuration inspection because `<guest-account>` cannot read `/var/ossec/etc/ossec.conf` without sudo. No guest config/file or firewall rule changed.

## Current blockers — 2026-12-22 05:44 UTC

| Item | Status | Exact prerequisite and acceptance procedure |
|---|---|---|
| Manager-local Collector vertical slice | PASS — isolated UAT | Genuine event 562/rule 554 passed through Manager → read-only Collector → `cyberlab_test` schema → Dashboard/alert/incident/notification/audit/CSV APIs. The temporary FIM path/file were removed and the original Manager config was restored. No production rows were written. |
| Separate Windows Agent | BLOCKED | Requires elevated Windows Administrator session to install the already signature/hash-verified MSI. Then approve the exact VMnet1 source/ports for enrollment and agent transport, enable only those guest rules, install/enroll with a dedicated test name, verify heartbeat and safe FIM, and remove the test event. Current Manager 1514 binding is host-only but filtered; 1515 does not listen. |
| Production Wazuh ingestion | BLOCKED | Requires explicit approval naming one benign production FIM event and permission for the Collector to write its resulting alert/incident/notification/audit rows to `cyberlab`. Then enable Collector only for that bounded window, verify one record end-to-end, and disable it. No UAT data is to be copied. |
| Live VM lifecycle | NOT RUN | Requires exact VM name/provider and exact power transition. Next procedure is app confirmation → one job → job/audit verification → provider read-only state; do not test Metasploitable2. |
| Spoken screen reader | NOT RUN | Requires an owner listening session or a compatible audio-input tool. AX-tree and keyboard tests do not verify speech. |

The year-9999 Wazuh timestamp regression is fixed and covered by 59 targeted tests. Temporary current-source UAT services are stopped. Production database and established app services were not changed.

## Current P0 target blocker — 2026-12-28

| Item | Status | Exact remaining procedure |
|---|---|---|
| Ubuntu target guest access | BLOCKED | The target host-only address exists but TCP/22 is closed. The last Computer Use observation found the Windows desktop locked. Owner must unlock Windows and sign into the already running Ubuntu target VM console; do not send a password in chat. Then provide sanitized output for `/etc/os-release`, architecture, `ip -brief address`, `ip route`, `ss -lnt`, and `df -h`. |
| Ubuntu target Agent | BLOCKED | Package `wazuh-agent 4.14.11-1 amd64` passed official checksum/metadata verification and remains staged outside Git. It is not installed. After guest login and supported-OS verification, install the pinned package, configure FIM only for one dedicated benign-test directory, enroll under a unique name, and verify a live Manager heartbeat. Add Manager TCP/1514 and 1515 allowlist rules only for the exact target host-only `/32` if required; rollback by removing those exact rules. |
| Kali-to-target path | BLOCKED | Kali uses VirtualBox host-only; the target uses VMware VMnet1. A scoped attempt to attach Kali's secondary NIC to VMnet1 failed because VirtualBox does not expose VMnet1 as a bridge interface. The NIC was rolled back to NAT with its cable disconnected, and the original host-only NIC remained unchanged. No shared isolated segment or connectivity is established. A supported host-only-only interconnect and guest-side route/listener verification are still required; no attack tooling is in scope. |
| Live Simulation target correlation | NOT RUN | Requires a genuine target Agent alert and a verified target-asset link. Then create a short session with exact source/target/time, inspect the bounded candidates, and manually confirm only if the target Agent identity and event timestamp support the association. Keep source attribution unknown if evidence does not identify Kali. |
| M10 incident notification recipient contract | PASS — documented and tested | Persist `incident.created` only for active Admin/Analyst users, with each user's minimum-severity preference; Viewer/Operator do not receive incident-triage notifications. Production alert `9039` has durable notification evidence. This does not assert production WebSocket toast receipt. |

Windows Agent 001 and Manager 000 remain live and mapped to assets. Production Alert `9039` already proves a Windows FIM→Collector→Incident/Notification/Audit chain; `9053` proves ingestion/display only, with policies disabled. Those records do not substitute for the Ubuntu/Kali scenario.

### Cross-hypervisor probe and rollback — 2026-12-28

VirtualBox's bridge-interface inventory omitted VMware VMnet1, and its bridge filter was not available on that VMware adapter. The attempted secondary-NIC attachment therefore did not create a usable link and was rolled back. Final Kali NIC state was verified as its original VirtualBox host-only NIC plus NAT with cable disconnected. No route, firewall, guest configuration, production database, or other VM state was changed. The Windows desktop was locked during the latest access attempt, so target guest console checks and Agent setup remain blocked.

### Windows Agent privilege recheck — 2026-12-22 06:06 UTC

Current Windows token is not Administrator and no Wazuh/OSSEC service is installed. The signed MSI remains unused. This confirms the precise manual prerequisite is an owner-opened elevated PowerShell session; no credential or UAC bypass was attempted. The evidence is recorded in ticket `M08-002`.

### Updated Windows Agent blocker — 2026-12-23 04:54 UTC

`WazuhSvc` is installed but Stopped; `wazuh-agent.state` is absent and `client.keys` is empty. The current process cannot read protected `ossec.log`/`ossec.conf`, and no matching recent service event was found. Root cause remains undetermined. The recovery script now accepts only a validated approved-scope config or the original MSI baseline and provides redacted log context on failure. Regression PASS. The owner has since supplied an elevated log/config summary and confirmed SYSTEM Full Control on `ossec.conf`; the remaining step is to isolate the Wazuh 4.14 parser rejection without reinstalling or retrying the service.

### Windows Agent ACL follow-up — 2026-12-23 05:03 UTC

The owner supplied the Agent log/config summary: the service is stopped, the config parses as XML through PowerShell, approved endpoint/enrollment/FIM values are present, and Wazuh reports error 1226 while loading `ossec.conf`. Elevated `icacls.exe` now confirms `NT AUTHORITY\SYSTEM` has Full Control, ruling out that file ACL as the cause. The remaining work is to identify the Wazuh 4.14 Windows parser rejection before any service retry. Current VMware state is zero running VMs and guest SSH timed out; the registered guest configuration is 2 vCPU/4096 MB with NAT and VMnet1. Targeted PowerShell regression is PASS; no live heartbeat or FIM event is claimed.

## Current M07–M10 live gate — 2026-12-23 10:35 UTC

- **PASS:** Windows Agent `4.14.11-1` is connected; CA-verified Manager API reports `<registered-windows-agent>=active` on Wazuh 4.14.11. FIM scope is restricted to the approved test folder; other listed telemetry/response modules remain disabled.
- **PASS:** production source UI/API are available on loopback `5173/8000`, health and OpenAPI 78 paths pass; production revision remains `20261221_03`. VM-job, inventory, metrics and Wazuh Collector workers were started disabled for safety. No production data write or migration occurred.
- **BLOCKED:** genuine production FIM event and Collector → PostgreSQL → Dashboard → Notification → Incident → Audit → CSV verification await owner approval of the level-5 global policy and one event. Existing isolated event from Manager agent `000` does not substitute.
- **NOT VERIFIED:** exact current guest UFW rules, because pinned SSH `sudo -n ufw status verbose` requires an interactive Ubuntu password. No firewall change occurred.
- **NOT RUN:** real VM lifecycle and Narrator speech. Host available RAM is 2.77 GiB. Owner acceptance remains pending.
