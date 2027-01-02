# Unified M07–M14 owner UAT checklist

## Classification correction — 2027-01-02

Earlier entries below called Wazuh rules `5501/5502/5715` “Manager status”. That wording was incorrect. Their rule metadata identifies PAM/SSH authentication or session events; they are not Wazuh service status and are not FIM evidence. Rule `554` with `syscheck` groups is a FIM event. The current API/UI implements explicit `security_event` / `system_status` / `unclassified` output and filtering; PostgreSQL/frontend regressions and local production runtime verification passed. Authenticated production browser assertions remain pending.

## Latest operational update — 2026-12-27 18:43 UTC

- **PASS — Kali lifecycle:** VirtualBox saved-state resume was corrected to start a saved VM with `startvm`; the paused-state command remains `controlvm resume`. M04 hypervisor regressions passed 46/46 and Ruff passed. Production UI job `ef40994a` resumed Kali from Suspended to Running in 25.9s; provider observation and a successful audit event match. Kali remains running for owner use.
- **BLOCKED — Kali to target lab:** Kali is configured with VirtualBox host-only plus NAT; Metasploitable2 uses VMware NAT plus a private LAN Segment. No shared isolated network is confirmed. No target VM, networking, route or firewall was changed and no attack was run.
- **Still open:** safe shared lab network/egress verification, genuine target detection and live Simulation correlation, exact Narrator spoken strings, and owner acceptance. No fake evidence was created; M15 remains unopened.

## Final provider sync and notification review — 2026-12-27 18:30 UTC

- Admin `Refresh providers` completed successfully and wrote a successful `inventory.sync` audit event. All five real VM records have linked assets.
- The UI then reported the running Wazuh Manager VM as `Running` and exposed Restart, Shut down and Suspend. Ubuntu/CentOS/Metasploitable2 were stopped and Kali was suspended at that observation.
- The Notifications panel contained two older unread incident notices; they were not marked read. New benign Alert `9053` had no incident link or direct notification while both policies were disabled.

## Latest operational update — 2026-12-27 18:26 UTC

- **PASS — VMware lifecycle:** owner-selected Ubuntu VM completed Start `aac74526` (13.9s), graceful Restart `31f2dc49` (47.6s), and graceful Shut down `677a451f` (41.8s) through CyberLab; final provider state and audit records were verified.
- **PASS — Wazuh recovery and genuine event:** the previously approved `CyberLab-Wazuh` guest is running. Manager 4.14.11 and Windows Agent 001 are active; Collector source is healthy at EOF. One benign FIM marker produced production alert `9053` from `cyberlab-windows-host`, rule 554, level 5, and the production Alerts page displayed it.
- **Scope:** two policies remain disabled; no auto-incident or notification policy was enabled. Existing verified event `8521` remains the evidence for the prior incident/notification/audit/CSV chain. No migration, production DB import, network change, Wazuh upgrade, or action on another VM occurred.
- **Still open:** exact Narrator spoken strings and M07–M14 owner acceptance. Simulation evidence was not fabricated from the benign marker.

## Latest operational update — 2026-12-27 18:20 UTC

- **PASS — real VMware lifecycle via CyberLab:** on the owner-selected Ubuntu 64-bit VM, Start job `aac74526` passed in 13.9s, graceful Restart job `31f2dc49` passed in 47.6s, and graceful Shut down job `677a451f` passed in 41.8s. Provider refresh verified the final stopped state; the corresponding jobs and audit records were visible. No other VM was power-changed.
- **PASS — timeout recovery:** lifecycle command bound is 90s (runner ceiling 120s), and the VM job lease is 300s. M04 44, focused PostgreSQL M05 4, full backend 194 plus 13 subtests, Ruff and MyPy passed; controlled runtime restart and health passed.
- **BLOCKED — new Wazuh ingest:** the Manager VM is off, so read-only SFTP preflight timed out. The exact approved VM start helper requires an elevated Windows PowerShell session. No new event, Manager change, network change, or production DB mutation occurred.
- **Still open:** exact Narrator spoken strings and owner acceptance. The genuine Wazuh production event chain previously recorded as PASS remains valid historical evidence; it does not prove a new post-resume event in this run.

## UFW and runtime follow-up — 2026-12-25 11:01 UTC

- **PASS — owner guest-console evidence:** owner-provided output shows `wazuh-manager` active after restart and TCP/1514 listening on the guest host-only address with `Recv-Q=0`, `Send-Q=128`. UFW is active with default deny incoming, allow outgoing, routed disabled. The only listed inbound rules are host-only source to guest on `ens193` for TCP/22, 55000, 1514 and 1515.
- **PASS — read-only application state:** production API/UI and isolated UAT API/UI returned HTTP 200. The production runtime guard is `cyberlab/public` / `cyberlab_app` / loopback; Agent 001 is active; source cursor is healthy/no-gap at EOF with no pending bytes. Current aggregate: 8,958 alerts, 1 incident, 1 notification, 0 enabled policies. Nine alerts arrived after the 10:52 quiet-window sample, so the newer interval is not called quiet.
- **GAP — egress:** outbound remains allowed and VMware NAT remains the guest default route. Inbound host-only scope is confirmed; full egress isolation is not. No firewall or route edit was made.
- **Still open:** owner must select one exact VM and lifecycle action for app-mediated verification; no job has been submitted. The owner explicitly directed that RAM measurement not be used as a gate. Narrator speech and M07–M14 owner acceptance remain open.

## Owner screenshot and current UAT dashboard — 2026-12-25 17:34 UTC

- **PASS — owner-provided screenshot:** confirms Manager active after restart, host-only TCP/1514 listener (`0/128` queue), active UFW with default-deny inbound, outbound allow, routed forwarding disabled, and inbound TCP/22, 55000, 1514, 1515 restricted to the host-only source on `ens193`. This is screenshot evidence; no additional shell command or configuration change was performed in this refresh.
- **PASS — current UAT view:** the authenticated Dashboard at `127.0.0.1:5177` shows five VMs (one running, three stopped, one suspended) and five assets, all linked. These are isolated `cyberlab_test` records, not production evidence.
- **Still open:** actual Narrator spoken output, exact owner-selected safe VM/action for an app-mediated lifecycle operation, and explicit M07–M14 acceptance. The Dashboard view did not trigger a lifecycle job or data mutation.

## Pinned guest and Agent refresh — 2026-12-25 17:38 UTC

- **PASS — guest read:** strict SSH host-key pin succeeded; Ubuntu Server 24.04.5 amd64, 2 vCPU, 3.8 GiB RAM, 43 GiB free on `/var/ossec`; alerts bind mount is `ro`.
- **PASS — service/Agent:** Manager active with zero restarts; Windows Agent 001 active via the CA-configured read-only API at 17:38:10 UTC. 1514 and 55000 are host-only listeners; 1515 and 22 are wildcard listeners, constrained inbound by the UFW rules shown in the owner screenshot.
- **GAP:** NAT remains the default route with outbound allowed; full egress isolation is not proven. No guest start/stop, service or network change was made in this refresh.
- Under the current goal, starting any guest requires an exact owner-selected VM and three consecutive host samples at ≥4 GiB available. The UAT Dashboard's single ~2.6 GB reading does not meet that condition; no repeated sampling or start action was issued.

## Production FIM browser evidence and remaining owner assertions — 2026-12-25 10:32 UTC

- **PASS — production browser evidence:** authenticated Admin session at `http://127.0.0.1:5173` showed Alert `8521`, its detail, Incident `1` linked to the alert, the matching unread notification, and a successful `security.incident.auto_create` audit with `alert_id=8521`.
- **PASS — production export:** Medium CSV downloaded and checked as 39 data rows / 5,763 bytes, with alert `8521` exactly once; SHA-256 `816513DDAF302D4ABC10BA0D37630037B0EE1C7132129031E15CA48C7C84BCA8`. The export audit succeeded. The notification was left unread.
- Owner reports being in the Dashboard on isolated UAT port `5177`. Keep test and production sessions/data distinct; UAT data is not production evidence. These browser checks do not mean the owner has accepted M07–M14.
- **OPEN — app-mediated VM lifecycle:** no exact VM/action has been selected and no lifecycle job was queued. The owner must select one non-vulnerable VM and exact action before that live operation. RAM is not a gate per the owner's later instruction.
- **PASS — current UFW rule list:** owner-provided guest-console output at 11:01 UTC verifies active UFW, default deny inbound/allow outbound/forwarding disabled, and only host-only inbound rules for TCP/22, 55000, 1514 and 1515. Full egress isolation is still unverified because outbound is allowed and the guest uses VMware NAT.
- **NOT RUN — Narrator speech:** an actual spoken result was not captured. On UAT `5177`, the owner can listen to the page heading, Notifications button and panel after opening it, then report which names/states are spoken and whether focus is managed correctly. The accessibility tree is not speech evidence.
- M07–M14 is not owner-accepted; M15 stays unopened.

## VM inventory correction — 2026-12-25 08:31 UTC

- Read-only hypervisor discovery currently returns five VMs: VMware `CyberLab-Wazuh` running plus three stopped VMware VMs, and suspended Kali in VirtualBox.
- Production `cyberlab` has four VM rows and four asset links. `CyberLab-Wazuh` is missing from that table, so the fifth production link is not complete.
- No synchronization/write was attempted. To finish this owner-requested inventory update, sign in to the production Admin UI and leave the session open; then the provider sync and asset association can be performed through audited application routes. No password should be sent in chat.

## Latest live evidence — 2026-12-25 08:23 UTC

- **PASS — upstream Wazuh FIM:** two genuine production syscheck alerts (145/146) from the Windows Agent match the approved benign marker. The underlying alert persistence is verified in a guarded read-only transaction.
- **BLOCKED — cursor integrity:** saved checkpoint has `gap=true` and `initial_history_skipped=true`; the one-time initializer correctly refuses the now-nonempty production checkpoint. No cursor mutation or history import was attempted.
- **NOT RUN — downstream and owner assertions:** verify this event’s Dashboard details, notification, incident, audit detail, CSV export and locally saved file; actual Narrator speech; one app-mediated lifecycle operation for the owner-selected VM/action; owner sign-off. Current production counts are 0 incidents, 0 notifications and 0 enabled policies.
- Do not interpret UAT fixtures or the existing alert rows as proof of downstream production workflow. M07–M14 remains **NOT READY** until the open assertions are completed and the owner accepts it.

## Production asset links — 2026-12-25 08:10 UTC

- **PASS — guarded target:** before writing, verified `cyberlab/public`, runtime `cyberlab_app`, loopback, 4 active VM records, 0 active assets and 0 VM-asset links.
- **PASS — authenticated application workflow:** Admin used `POST /api/v1/inventory/vms/{vm_id}/asset`, which enforces `inventory:manage` and CSRF. Created one asset for each existing production inventory record: CentOS 8 64-bit, Metasploitable2-Linux, Ubuntu 64-bit and Kali VirtualBox.
- Asset names use the observed VM names; registration source is `virtual_machine`, type `other`, criticality `unknown`. Hostname and IP remain empty because they were not verified.
- **PASS — post-write verification:** API read and read-only PostgreSQL verification found 4 assets and 4 one-to-one links. Audit shows four successful `assets.create_from_vm` and four `inventory.vm_asset.link` events by Admin. The Admin session was logged out after the operation.
- CyberLab-Wazuh was not present in the production VM inventory and was not added or provider-synced. The five previously linked UAT assets remain isolated in `cyberlab_test`.
- This completes the current production asset association only. Wazuh event-backed downstream acceptance, local CSV save, actual Narrator speech, owner-selected app-mediated lifecycle and owner acceptance remain open; M07–M14 is **NOT READY**.

## Production cursor and Narrator recheck — 2026-12-25 08:01 UTC

- **PASS — production DB guard/read-only:** `cyberlab/public`, runtime `cyberlab_app`, loopback; counts 5,411 alerts / 0 incidents / 0 notifications / 0 enabled policies.
- **BLOCKED — source cursor:** generation matches, but checkpoint remains gap-marked with history-skipped; bounded read returned 3 valid complete records and no partial tail. No cursor, Collector or DB write was made. These are not proof of a fresh Windows FIM event.
- **NOT RUN — Narrator speech:** Computer Use app/window discovery did not expose Narrator. Owner must verify actual spoken output on the UAT browser with a screen reader available on the desktop; record what is heard, not just the accessibility tree.
- M07–M14 remains **NOT READY**; event-specific incident/notification/CSV, local production CSV, real lifecycle and owner acceptance remain open.

## Xác minh asset link và focus — 2026-12-25 07:51 UTC

- **PASS — asset links:** trên `http://127.0.0.1:5177/vms`, cả 5 record (Metasploitable2-Linux, CentOS 8 64-bit, Ubuntu 64-bit, CyberLab-Wazuh, Kali VirtualBox) hiện tên asset liên kết cùng nút `Unlink asset`. Các link nằm trong guarded UAT schema đã nêu bên dưới; không tạo thêm link trong lần xác minh này.
- **PASS — dialog keyboard:** trên VM test `Metasploitable2-Linux`, mở hộp thoại Start rồi hủy riêng bằng Escape và Cancel. Sau mỗi lần, hộp thoại đóng và accessibility state báo focus ở nút Start. Không bấm `Queue Start`; không có thao tác power hoặc job lifecycle được yêu cầu.
- **PASS — automated frontend checks:** 62/62 tests, ESLint, TypeScript check và Vite production build.
- **Still open:** production event-backed chain, local CSV save, xác nhận lời đọc Narrator, job lifecycle thật qua ứng dụng cho VM/action được owner chọn, và owner acceptance. M07–M14 vẫn **NOT READY**; M15 chưa mở.

## UAT asset association — 2026-12-25 07:32 UTC

- **PASS — explicit VM-to-asset links:** owner requested association from the current isolated VM page. The guarded UAT target is `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; runtime and migration roles are distinct non-superusers and the server is loopback.
- Created and visibly verified assets linked to Metasploitable2-Linux, CentOS 8 64-bit, Ubuntu 64-bit, CyberLab-Wazuh and Kali VirtualBox. Each uses the observed VM name, `other` type and `unknown` criticality; unverified hostname/IP fields remain empty. Read-only DB check confirms 5 assets/5 links and 5 successful create/link audit rows each.
- **SCOPE:** these records exist only in the isolated UAT schema; no asset was created in production `cyberlab`. No VM lifecycle action was triggered.

## Current inventory observation — 2026-12-25 07:22 UTC

- **PASS — read-only view:** the existing UAT tab at `http://127.0.0.1:5177/vms` shows five records: three VMware VMs stopped with Start, `CyberLab-Wazuh` running, and Kali VirtualBox suspended with Resume. Each record is unlinked from assets; corresponding provider actions remain visible without an asset link.
- **NOT RUN — lifecycle:** no Start, Resume, Restart, Shutdown, Suspend, or Unregister action was selected. A live operation still needs an exact VM and action selected by the owner and must be run through the approved app flow.
- **NOT RUN — spoken accessibility:** the Windows app inventory shows Narrator running but no browser desktop window. The in-app browser tree can expose control names; it does not prove that Narrator spoke them. Owner needs to listen and confirm speech/focus behavior.

## Latest isolated VM UAT — 2026-12-25 07:10 UTC

- **PASS — real host inventory, read-only:** configured VMware inventory is complete with 1 running and 3 stopped; VirtualBox inventory is complete with Kali suspended. No real VM power action was executed.
- **PASS — UI action availability:** after refreshing providers in the guarded `cyberlab_test` schema, the UAT `/vms` page showed Start for the three stopped VMware records, Resume for suspended Kali, and running-state controls for `CyberLab-Wazuh`. All records were unlinked from assets; action visibility remained correct without a link. No lifecycle control was clicked.
- **PASS — environment guard:** UAT backend is `127.0.0.1:8014`, UI `127.0.0.1:5177`, database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`. Collector and VM job worker were disabled for this UAT restart.
- **FIX verified:** WebSocket authorization revalidation ends its read transaction. Targeted PostgreSQL WebSocket tests 2/2 and hypervisor tests 43/43 passed; post-restart UAT DB connections showed no `idle in transaction` socket.
- **Remaining:** app-mediated lifecycle job is **NOT RUN** until owner names the exact VM and action; no power mutation is implied by the UAT action buttons. Production FIM event-chain, local CSV file save, actual Narrator speech and final owner acceptance remain open.

## Latest live revalidation — 2026-12-25 06:52 UTC

- **PASS — transport:** CA-verified Manager API reports Windows Agent 001 active at `2026-12-25T06:52:29Z`; owner-provided read-only guest output shows Manager active, zero restarts and one established host-only TCP/1514 connection with accept queue `0/128`.
- **PASS with integrity warning — production source:** target is `cyberlab/public`, runtime `cyberlab_app`, loopback, Alembic head `20261221_03`. There are 2,450 alerts, no incidents/notifications/enabled policies. Cursor and source generation match, but persisted `gap=true` and skipped-history state are retained. Bounded tail parse found five complete records, zero malformed/partial records, and no Windows Agent/FIM event.
- **PASS — isolated UAT read:** current UAT Audit page at `127.0.0.1:5177/audit` rendered 85 rows. It remains isolated UAT evidence; no form/write was submitted.
- **NOT RUN:** no fresh FIM marker or event-specific production Dashboard/Notification/Incident/Audit/CSV chain; production CSV local-save, Narrator speech and app-mediated lifecycle on a selected exact VM/action remain open. Do not reuse a prior single-event policy authorization for another live write.
- **Status:** PARTIAL; M07–M14 is NOT READY and not owner-accepted. M03–M06 remain accepted; M15 remains unopened. No live state was changed in this revalidation.

## Browser recheck and live status — 2026-12-25 06:34 UTC

- **PASS — isolated UAT Audit read:** the existing UAT Admin session on `127.0.0.1:5177` loaded `/audit` after reload and rendered 85 records. The Dashboard also rendered persisted UAT values. No credentials were entered and no form/write control was submitted in this recheck.
- **Evidence boundary:** the current UAT Dashboard snapshot showed 2,408 alerts, 1 incident and 0 unread notifications. These values belong only to `cyberlab_test` and are not Wazuh production evidence.
- **NOT RUN — actual Narrator speech:** CUA launched a Narrator request but did not expose a targetable Narrator window; system-audio capture returned “requires a model that supports audio input.” No speech result can be claimed from the accessibility tree.
- **Current live transport:** the pinned Manager API reports Agent 001 active at `2026-12-25T06:33:47Z`; a guest snapshot reports an established host-only TCP/1514 connection and empty `0/128` accept queue. This supersedes the earlier disconnected state for the current snapshot only.
- **Still NOT RUN:** new genuine Windows FIM event and its production Dashboard/Notification/Incident/Audit/CSV chain; local production CSV save; app-mediated lifecycle using an exact owner-approved VM. No policy/event or VM power operation was performed. M07–M14 remains NOT READY and not owner-accepted.

**Trạng thái:** PARTIAL, lần cập nhật xác minh gần nhất 2026-12-25 06:34 UTC. `CyberLab-Wazuh` đã chạy sẵn; không gửi lệnh start/stop. Ubuntu 24.04.5 và Manager 4.14.11-1 active; Agent 001 hiện active với listener queue 1514 `0/128` và một kết nối host-only. Production cursor đang theo generation hiện tại nhưng vẫn giữ `gap=true`; snapshot có 1,613 alerts, không có incident/notification/policy bật. Production/UAT API và UI đều trả 200; UAT dùng `cyberlab_test`. UAT Dashboard/Audit đã được kiểm tra theo evidence riêng. Event FIM mới, event-specific production chain, Narrator speech, VM lifecycle qua ứng dụng và owner acceptance còn mở.

**UAT runtime refresh:** isolated API/UI on loopback `8014/5177` were restored after read-only port checks found them stopped. Startup verified `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, non-superuser runtime and read-only DB guard; Collector was explicitly disabled. Health, login page and API proxy returned 200. No production DB or prior UAT acceptance data was changed.

## Latest continuation — 2026-12-23 19:22 UTC

- **PASS — Manager source evidence:** owner-provided output confirms Wazuh daemons are running, `jsonout_output=yes`, `log_alert_level=3`, and both alert files exist. A privileged read-only metadata check found 6,743 valid JSON lines in `alerts.json`; a filtered query found five records referencing the approved Windows FIM directory. Four filtered records reported rule `5402`; no raw alert payload was printed. This confirms Manager-side source evidence, not application ingestion.
- **PASS — guarded mount repair:** strict host-key-pinned SSH was used to repair only the known SFTP bind-mount unit ordering. Unit verification passed. A read-only follow-up confirms the corrected unit is `disabled` and `inactive`, with explicit local-filesystem/Manager ordering and `bind,ro`. The target remains an ordinary unmounted directory, so the SFTP user still cannot see `alerts.json`. No mount was started.
- **PASS — production target and no ingestion:** a transaction marked `READ ONLY` confirmed `cyberlab/public`, runtime `cyberlab_app`, loopback connection, and zero `security_alerts`, `incidents`, or `notifications`. Its one checkpoint remains `sftp-v3:source-not-created`, offset/file-size 0, `healthy`, with no history-skip flag. No production database write occurred during this continuation.
- **PASS — isolated Browser UAT smoke:** the verified UAT process targets `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, on loopback `8014/5177`. Admin login and Dashboard rendering succeeded; keyboard focus traversed navigation to Roles, and the permission matrix rendered. No permission was changed. Any Dashboard records shown belong to UAT and are not Wazuh live evidence.
- **Safety boundary:** the source file has thousands of existing alert rows. Because the production checkpoint is still the missing-file sentinel, starting the mount while the Collector is enabled would begin at byte zero and could import broad history. The mount remains disabled until an owner-approved bounded cursor plan is implemented and verified. No second marker was created.
- **Still open:** bounded production source start and one-event end-to-end ingestion, owner Narrator listening, selected safe VM plus exact lifecycle action approval, and final owner acceptance.

## Cursor baseline helper and regression — 2026-12-23 19:35 UTC

- Added `python -m app.tools.wazuh_cursor --skip-existing-history` as a read-only preflight; only explicit `--apply` can change the checkpoint. It requires the exact production target/runtime role, the original zero-offset sentinel, no existing alert/quarantine, source identity/EOF from pinned read-only SFTP, and an uncontended Collector advisory lock.
- PostgreSQL regression: `backend/tests/test_m07_security_postgres.py` passed 32/32; Ruff and Mypy passed. No migration was added.
- The read-only preflight returned `BLOCKED` while the SFTP view was unmounted. `--apply` was not run; the production cursor and records remain unchanged.

## Latest continuation — 2026-12-23 16:15 UTC

- **PASS — inbound firewall and path:** owner output from `sudo /usr/sbin/ufw status verbose` shows UFW active, default deny incoming, allow outgoing, routed disabled. The only listed inbound rules use source `<WINDOWS_HOST_ONLY_IP>`, interface `ens193`, destination `<WAZUH_MANAGER_HOST_ONLY_IP>`, and ports 22, 55000, 1514, 1515. Host VMnet1 is confirmed at `<WINDOWS_HOST_ONLY_IP>/24`.
- **PASS — independent reachability:** Windows TCP probes pass to all four ports at host-only `<WAZUH_MANAGER_HOST_ONLY_IP>` and fail for all four at NAT `<WAZUH_GUEST_NAT_IP>`. The guest's IPv4 default route still uses NAT, and outbound is allowed; full egress isolation is not claimed.
- **PASS — live Manager/Agent and storage:** strict pinned SSH reports Ubuntu Server 24.04.5 x86_64, 2 vCPU, Manager active, root/`/var/ossec` free space ~46.5 GB. CA-verified Manager API reports `Wazuh v4.14.11`, two agents and `<registered-windows-agent>=active`. Metadata-only pinned SFTP reports no `alerts.json` and zero payload bytes.
- **PASS — app health only:** production UI/API and UAT UI/API health GETs return 200 on loopback. No UAT login or browser mutation occurred in this refresh; prior Browser UAT assertions remain dated evidence. No RAM measurement, Collector enablement, event, database write, VM operation, or Git action occurred.
- **Still open:** production event/policy/Collector approval; owner Narrator listening; selected safe VM plus exact lifecycle action approval; final owner acceptance.

## Latest continuation — 2026-12-23 16:00 UTC

- **PASS — live Manager and Agent:** strict host-key-pinned SSH succeeds; Wazuh Manager service is active. The current API check reports Wazuh `4.14.11`, two agents and `<registered-windows-agent>=active`. Owner wrapper reports the Windows Agent `4.14.11-1` Running/connected with approved FIM-only scope; no event was made.
- **PASS — infrastructure facts:** Ubuntu 24.04 amd64; 60 GiB virtual disk, 55 GiB root LV and ~46.5 GB free. NAT `<WAZUH_GUEST_NAT_IP>/24` remains the default route; host-only address is `<WAZUH_MANAGER_HOST_ONLY_IP>/24`. Manager data/registration ports 1514/55000 bind host-only; 22/1515 bind all interfaces. Host-only probes pass, NAT-address probes fail.
- **NOT VERIFIED — UFW:** the noninteractive `sudo -n ufw status verbose` check says a password is required. No firewall command changed state. Owner must run `sudo ufw status verbose` interactively and share only its output to establish the effective rules; do not claim full egress isolation meanwhile.
- **PASS — Collector preflight:** CA-verified API returns both agents; strict pinned SFTP metadata read finds no `alerts.json` and transfers zero payload bytes. Collector remains disabled and no production data was written.
- Owner directed skipping RAM measurement; none was made in this refresh.

- Historical 15:45 checkpoint recorded the guest stopped and the non-elevated start attempt failing. At 16:00 the guest was observed running and all manager/Agent checks above passed. No VMX/suspend/network/database change was made by the agent.
- Production and UAT app health checks return HTTP 200 on loopback. Production target was last read-only verified at `cyberlab` / revision `20261221_03`; no migration or data write occurred.

## Latest live gate refresh — 2026-12-23 06:34 UTC

- **PASS — isolated UAT health only:** loopback UI/API `5176/8013` returned HTTP 200. This does not count as a fresh Browser UAT run; Chrome activation failed twice and no UI action was sent.
- **BLOCKED — Windows Agent:** owner `icacls` output shows SYSTEM Full Control and inherited Administrators Full Control on `ossec.conf`. The ACL is adequate; no permission edit is indicated. Error `(1226)` still needs XML parse, expected/current hash and sanitized log evidence from `scripts/diagnose-wazuh-windows-agent.ps1` in elevated PowerShell. Do not start or reinstall the Agent before reviewing that output.
- **BLOCKED — Wazuh guest:** the exact `dedicated Wazuh VM` guest is stopped. `VMAuthdService` is Stopped/exit 1067; event evidence records crashes. The exact-VM helper's earlier no-action RAM preflight passed, but no start/repair was attempted. Use the already approved guarded start helper from elevated PowerShell; do not manually repair/reinstall VMware.
- Production event chain, real VM lifecycle, Narrator speech, Git publication and owner acceptance remain open. No production database or live VM state changed in this refresh.

## UAT target/browser refresh — 2026-12-23 06:43 UTC

- Read-only process ancestry and SQL confirm current backend target: loopback `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, runtime `cyberlab_app`, workers disabled; UI/API return HTTP 200. No UAT database write occurred.
- Chrome remains at its profile chooser. Guest Mode click and one retry after re-observation both failed with `failed to activate captured window`; the chooser remained unchanged. No login or UAT form action occurred. Stop browser input after this failure and leave prior pass evidence unchanged.

## Exact guest preflight refresh — 2026-12-23 06:45 UTC

- **PASS — no action:** `logs/uat/start-wazuh-manager-vm.ps1 -PreflightOnly` matched the registered `dedicated Wazuh VM` VMX, sampled host RAM at 6.85/6.85/6.87 GiB, confirmed `VMAuthdService` Stopped and zero running VMs. It reported `ServiceOrVMChanged=False`. No guest start or service action occurred.
- **BLOCKED — VM start:** the already approved guarded helper still requires an elevated PowerShell token; the current Codex process is not elevated. The VMAuthd crash must be observed through that helper; do not run repair/reinstall commands outside its scope.

## Environment refresh — 2026-12-21 13:45 UTC

- PostgreSQL service is Running; read-only `db_migrate --verify-head` PASS at production revision `20261221_03`. GET returned HTTP 200 for UI 5173 and API health 8000; production OpenAPI exposes 78 paths. Production listeners bind only to `127.0.0.1`.
- Existing UAT UI/API on 5174/8011 also return HTTP 200 and bind only to loopback, but API 8011 exposes 66 paths. Its guarded database observation is an older `cyberlab_test` schema at `20261219_02`, using separate non-superuser runtime and migration roles. Do not use this pair for current-source UAT. The processes were left running; no DB writes were made.
- Host free RAM is 3.78 GiB. The owner-opened Ubuntu VM is already running; no VM start/stop action was issued. This sample does not authorize adding guest/service load.
- Guest-side OS, architecture, free RAM/disk, interfaces, routes, listeners, installed packages and isolation output have not been received. Host TCP/22 and 55000 were previously closed. No SSH authentication, package installation, firewall/network or service change occurred; SSH host-key pinning remains blocked.
- Manager/Agent 4.14.11 SHA-512 comparisons PASS; embedded GPG signature verification is NOT RUN. Wazuh is not installed and no genuine event was created. M07–M14 remain pending owner acceptance.

## VMware console observation — 2026-12-21 13:53 UTC

- Read-only desktop capture confirms the VMware window for the owner-opened `Ubuntu 64-bit` VM is present and displaying a desktop background. No terminal, release details or guest resources were visible. No VM input or authentication was sent; the label alone does not prove Ubuntu is installed.
- No `gpg`/`gpgv` executable was found in PATH or checked standard GnuPG locations; Python modules `pgpy`/`openpgp` are also absent. No verifier was installed. SHA-512 checks remain PASS and package signature remains NOT RUN.
- To advance the guest gate, run the existing “Guest read-only facts to collect” block below in the VM terminal. Do not share PINs, passwords or private keys; redact public addresses and usernames while retaining interface names and route devices.

| Order | Gate | Expected observation | Status / exact remaining procedure |
|---|---|---|---|
| 1 | M07 guest facts | OS release, RAM/disk, routes, listeners and host/network identity come from the chosen guest console | PARTIAL: owner-visible console confirms logged-in Ubuntu Server 24.04.5 LTS x86_64. VMX shows NAT + VMnet1 and no bridged NIC; host TCP/22 responds over NAT. Exact guest RAM/disk, partition layout, interfaces/routes/listeners and egress isolation remain BLOCKED. Host key is matched against the console and pinned locally; no SSH login was made. A desktop capture mismatch prevented safe console automation, so owner should run the read-only block in the current prompt; no password/private key is needed. |
| 2 | M07 capacity/version | Exact supported OS, package version/signature, disk and RAM margin for the chosen light Wazuh Manager plan | PARTIAL/BLOCKED: Ubuntu 24.04.5 x86_64 and official Manager/Agent 4.14.11 package signature checks PASS. Wazuh requires at least 20 GiB free on `/var/ossec`; login banner reports `/` 27.86 GB but exact free bytes/partition layout are missing. Latest host free RAM is ~2.71 GiB. No Wazuh package is installed; Manager-only runtime and first-start feasibility remain unverified. |
| 3 | M08 isolation | Vulnerable lab VM has no bridge/external route; one benign approved FIM event can be generated in scope | BLOCKED: VMX has no bridge, but guest routes/egress and actual host-only path are unverified. The Manager and Agent packages conflict, so M08 needs a separate supported agent endpoint. No endpoint is selected and no event scope is approved. Keep Metasploitable2 excluded. |
| 4 | M09 source/ingestion | Verified manager identity, CA/host key, read-only reader, bounded file path; genuine event persists once and cursor resumes after restart | BLOCKED: no Manager, source, trust anchor or reader credential. Configure secrets locally only after the exact target and read scope are established; compare source identifier/hash/timestamp, cursor, API/database row and deduplication without copying credentials into evidence. |
| 5 | M10 incident | One genuine source alert follows approved policy into incident history/audit; negative transitions remain denied | BLOCKED: no real source event or live write review. Use the genuine benign event from step 3; do not insert fixture rows or hand-create a live alert. |
| 6 | M11 notifications | Owner-approved recipient receives one durable notification and one toast; read/reconnect is scoped to that user | BLOCKED: recipient role decision and genuine event pending. Record source time, commit time, browser receipt time, clock basis and sample count separately; compare against 15-second target only after genuine source delivery. Fixture timings in `TEST-RESULTS.md` are not live proof. |
| 7 | M12 browser integration | Admin/analyst/operator/viewer visibility, file download, simulations metadata-only workflow and responsive pages match server permissions | PARTIAL: current-source UAT in a disposable `cyberlab_test` schema at `20261221_03` verified all four roles and the workflows in [BROWSER-UAT](BROWSER-UAT.md); Admin login race was fixed and retested. Frontend 61/61 tests, lint, typecheck and build PASS. Earlier responsive 390 CSS px and keyboard traversal evidence covers 16 routes and 282 visible/enabled focus stops. Actual spoken screen-reader output remains NOT RUN. No UAT records were written to `cyberlab`. |
| 8 | M12 assistive technology | Notification live region, dialogs, names and status are actually announced | NOT RUN: Narrator was turned on, but its window exposed no accessibility state and audio recording was rejected before capture because the active model does not support audio input. No spoken output was heard or inferred from the accessibility tree. Exact remaining procedure: owner listens with Narrator or another suitable screen reader on the UAT Users page, opens Notifications, confirms the trigger name, live connection and empty state are announced, then tabs and presses Escape to verify focus return; record only what is actually heard. |
| 9 | M13 regression | Full test/static checks and bounded performance sample pass without production writes | PASS for isolated software; after the M12 route fix, workspace frontend test suite 51/51, lint, typecheck and production build all passed. See [TEST-RESULTS](TEST-RESULTS.md). |
| 10 | M14 release/Git | Exact candidate/files/hash reviewed, backup/rollback understood, owner accepts milestones | BLOCKED/PENDING: local source changes are unstaged and uncommitted. Review the exact `git diff`, secret scan, branch ancestry and candidate hash; approve stage/commit/push separately. Do not merge `main` or create a milestone tag in this packet. |

## Latest gate refresh — 2026-12-20 23:12 UTC (historical; superseded by 16:20 update)

- Host read-only checks: 5.87/15.19 GiB RAM free (below the 6 GiB guest-start gate), CPU mean 2.6% over three one-second samples, PostgreSQL 18 Running, no Wazuh Windows service, and VMware/VirtualBox running lists empty. Ports 5173/5174/8000/8011 remain loopback-only and UI/API liveness checks return 200. No guest was started in this refresh. The earlier one-time guest read-only approval was already consumed; do not reuse it for another start.
- Wazuh gate: current Wazuh 5.0 Manager minimum is 8 GiB/4 CPU cores, so the 4 GiB guest candidate does not meet its published minimum. Wazuh 4.14.11 remains a candidate only; Manager-only sizing and the no-Indexer/no-Filebeat topology are not verified. Do not install until guest facts, package provenance, support and a scoped plan are verified.
- Current-source Browser evidence: the isolated Admin network CRUD/interface/IP/audit slice and Analyst route sample passed. Operator/Viewer current-source UI, User CRUD and actual screen-reader speech remain NOT RUN. Temporary `5175/8012` services/schema are no longer present; the historical UAT schema did not write to `cyberlab`.
- Production parity: `cyberlab` remains at `20261219_02`, local Alembic head is `20261221_03`, and the running API process still lacks the newer current-source routes. No migration or runtime deployment was performed.
- Git: the owner-approved 17-file/two-commit scope is already present on `origin/feature/m07-wazuh` (`5e837f3`, `406a802`). Current working-tree diffs do not match that patch; they are unstaged and have not been committed or pushed. M03–M06 remain ACCEPTED; M07–M14 remain PENDING owner acceptance.
- RC r17 is a local integrity-checked snapshot, not a deployed or published release. Final-integration report edits after packaging are documented separately; repackage if the owner needs an archive with the exact latest report text.

## Guest/Wazuh update — 2026-12-21 16:20 UTC

- Ubuntu Server 24.04.5 LTS is installed and booted to a logged-in console. The VM is headless by design; CyberLab remains the GUI. Host VMX evidence shows NAT + VMnet1 and no bridge. Host TCP/22 is reachable over NAT.
- ED25519 server key from WSL `ssh-keyscan` matches the public key in the owner console screenshot and is pinned under a local alias outside Git. No client private key, authenticated SSH connection, package install or firewall change exists.
- The visible login summary gives 27.86 GB total for `/` with 23.2% used; exact guest `df`, `lsblk`, `free`, routes/listeners and SSH service output are still required. Host free RAM is ~2.71 GiB, so Manager installation has not started.
- UI automation re-selection returned a screenshot of ChatGPT while accessibility metadata named VMware; no keystrokes were sent. The remaining read-only guest command block was presented to the owner. Manager installation remains approval-gated; M07–M14 remain pending acceptance.

## Latest gate refresh — 2026-12-21 07:37 UTC

- Read-only verification confirms production `cyberlab` is still at `20261219_02`; the supported source head is `20261221_03`. `--verify-head` failed as expected for this mismatch; no schema/data was written. Runtime OpenAPI on 8000/8011 is still 66 paths and is not at current source parity.
- Host free RAM is 5.70 GiB, below the 6 GiB guest-start gate. No Wazuh service or running VMware/VirtualBox VM is present. Do not reuse the already-consumed one-time guest approval.
- RC r17 integrity is verified locally at `logs/releases/cyberlab-m00-m14-final-integration-rc-20261221-r17-final.zip`; it is neither deployed nor published. Final report metadata was updated after packaging.

## Safety and evidence rules

- No current Wazuh live source exists, so do not create a synthetic “real” alert or report fixture data as production.
- Do not use `cyberlab` for test writes, simulation sessions, policy experiments or exports during owner acceptance. Use a disposable `cyberlab_test` schema or explicit review before any production write.
- The latest read-only host check found zero running VMware/VirtualBox VMs. This is a point-in-time observation; do not assume a VM remains stopped later.
- Read-only host refresh at 2026-12-20 16:33 UTC: 15.19 GiB visible RAM, 3.63 GiB free; PostgreSQL 18 Windows service running; no `Wazuh*` service; no running VMware or VirtualBox VMs. Direct HTTP checks returned 200 for UAT health and UI login; `netstat` confirmed the UAT listeners are loopback-only on 8011 and 5174. No guest was started because the free-memory sample is below the conservative 6 GiB pre-boot target for the 4 GiB Ubuntu guest while retaining a 2 GiB host floor. This was an observation only; no VM, service, guest, network, or database was changed.
- M03–M06 stay accepted. M07–M10 and M11–M14 remain pending owner acceptance until their own live gates are evidenced.
## Theo dõi live hiện tại — 2026-12-21 11:39 UTC

Phần đầu và bảng phía trên là bằng chứng lịch sử. Database production hiện là `cyberlab`, revision `20261221_03` (đã xác minh chỉ đọc), có 39 bảng cơ sở trong `public` và đủ bảy relation M04–M14. API/UI production hiện trả HTTP 200; OpenAPI production có 78 path. Đây chỉ xác nhận source/schema đồng bộ, không phải owner acceptance.

Service riêng cổng 8011 chưa phải UAT source hiện tại: OpenAPI chỉ có 66 path và không có network inventory/resource history. Cổng 5174 vẫn truy cập được, nhưng không dùng cặp này để tuyên bố M12 current-source acceptance hoặc ghi dòng UAT cho đến khi xác lập lại database target và source chính xác.

Guest VMware owner đã mở là `Ubuntu 64-bit`, đang chạy; VMX khai báo 4096 MiB RAM, 2 vCPU, NAT và VMnet1. Console hiện yêu cầu PIN. VMware Tools trả về một guest address (đã ẩn), nhưng phép thử TCP/22 chỉ đọc không kết nối được. Không thay đổi Wazuh service, SSH service, package, VM config hay cài đặt mạng. Snapshot host: RAM trống 3,76/15,19 GiB; ổ C: trống 22,3 GiB; ổ D: trống 123,6 GiB.

| Gate | Trạng thái | Bằng chứng / bước còn lại |
|---|---|---|
| M07 guest facts | BLOCKED | Guest đang chạy nhưng console bị khóa. Owner cần đăng nhập và chạy các lệnh OS/tài nguyên/interface/route/listener/package chỉ đọc, không sudo đã yêu cầu; thay mọi IP/gateway bằng `<redacted>`. Không gửi PIN/mật khẩu vào chat. |
| SSH identity và access | BLOCKED | TCP/22 của guest đóng. Chưa pin host key. Không cài/bật OpenSSH Server hoặc đổi firewall trước khi được phê duyệt đúng thay đổi guest đó. |
| Wazuh candidate | PARTIAL | 4.14.11 là bản 4.x mới nhất được liệt kê và khớp API/alerts.json 4.x hiện có; tài liệu 4.14 cho phép tắt Indexer connector. Wazuh 5.0 yêu cầu tối thiểu 8 GiB RAM/4 CPU và Indexer trust; guest khai báo 4 GiB/2 vCPU nên không phù hợp. Cần xác minh sizing, OS support, package signature và topology Manager-only trên guest. API tương lai phải bind vào IP host-only VMnet1 và kiểm CA/SAN; chưa thay đổi cấu hình. |
| Đồng bộ production | PASS | Kiểm tra DB target/revision/table, health/OpenAPI API loopback và UI chỉ đọc đều PASS. Không import production hoặc chép fixture. |
| Browser UAT source hiện tại | NOT RUN | Cặp 5174/8011 cũ hơn production source hiện tại. Cần tạo/xác minh target UAT cô lập `cyberlab_test` theo source hiện tại trước login test hoặc mutation. Bằng chứng all-role lịch sử vẫn chỉ áp dụng cho source đã ghi nhận. |
| Pipeline Wazuh thật | NOT RUN | Chưa có Wazuh Manager/Agent hoặc collector source được trust. Cần phê duyệt cài/source theo phạm vi và một approval riêng sau này cho benign FIM event thật. |
| Owner acceptance | PENDING | Agent chưa đánh dấu milestone nào được owner nghiệm thu. |

## Latest gate refresh — 2026-12-21 12:27 UTC

- Current-source Browser UAT was run on isolated `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, with backend/frontend bound to `127.0.0.1:8012/5175`; workers and collectors were disabled. Admin, Analyst, Operator and Viewer checks, role/API denial, CSV, metadata-only simulation, and the login regression retest are recorded in [BROWSER-UAT.md](BROWSER-UAT.md). No production test data was created.
- The current-source Admin login regression was fixed. Post-fix browser login navigated directly to Dashboard; frontend tests 61/61, lint, JSX/JavaScript typecheck, and Vite build all PASS. Task-owned UAT services were stopped after the check; production service processes were left alone.
- Host read-only refresh after stopping UAT: 3.34/15.19 GiB RAM free, CPU 6%, C: 22.30 GiB and D: 123.60 GiB free. VMware currently lists one running VM opened by the owner. VMX metadata declares 4 GiB RAM, 2 vCPU, NAT plus VMnet1. The console shows a Windows-style lock screen despite the `Ubuntu 64-bit` inventory label; no OS shell/release or guest resource/network output was obtained. Do not infer installed OS from the label.
- Wazuh 5.0 is the latest overall release, but it is not the selected low-resource candidate: its Manager minimum is 8 GiB/4 CPU and it requires Indexer credentials/certificates. Wazuh 4.14.11's archived server guide gives Manager-only minimum 2 GiB/2 CPU, recommends 4 GiB/8 CPU, and requires 20 GB free on the `/var/ossec` volume before first start. The VM's configured 4 GiB/2 vCPU meets only the Manager minimum, not its CPU recommendation; actual guest OS, free resources and storage remain unknown. The 4.14 all-in-one recommendation is 8 GiB/4 vCPU/50 GB for 1–25 agents. No package hash/signature was checked and no guest/service/network/VM change was made.
- **BLOCKED exact procedure:** owner unlocks the guest locally (do not send PIN/password) and runs `cat /etc/os-release; nproc; free -h; df -h; ip -brief address; ip route; ss -lntup`. Redact usernames and all addresses before sharing. This supplies the OS/capacity/route/listener facts needed to select a supported Wazuh candidate. SSH remains blocked because TCP/22 was previously closed and no host key is pinned; enabling SSH or changing firewall is a separate scoped approval.
- Wazuh candidate correction is based on archived 4.14 vendor documentation, not a guest install: Ubuntu 16.04–24.04 are listed for Wazuh server; the 4.14.11 package list offers amd64/arm64 DEBs. The guide allows skipping Indexer connection configuration when vulnerability detection is not used, while default `alerts.json` remains available to the local-file Collector. The exact Manager + Agent, no-Indexer/no-Filebeat deployment still needs an approved guest smoke test. Package provenance remains NOT RUN.
- The production DB/source parity PASS from 11:39 UTC remains the latest verified production state; migration is not repeated. Genuine Wazuh alert chain, live VM lifecycle, screen-reader speech, and owner acceptance remain NOT RUN/BLOCKED/PENDING as applicable. M03 and M04–M06 remain ACCEPTED; M07–M14 remain pending owner acceptance.

## Guest/Wazuh gate refresh — 2026-12-21 12:41 UTC

- Host read-only refresh: 4.01/15.19 GiB RAM free; VMware one running guest opened by owner, VirtualBox zero. No guest power action was issued. Computer Use failed to activate the VMware window on two fresh selections; no keyboard/input was sent. Previously collected guest facts remain unavailable.
- Wazuh 4.14.11 Manager-only requirements are now verified from the archived official guide: 2 GiB/2 CPU minimum, 4 GiB/8 CPU recommended, and 20 GB free on the `/var/ossec` volume before first start. The 4.14 Quickstart all-in-one recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB. Current VM metadata meets only the Manager-only minimum; actual guest OS/free resources are still unknown.
- **Exact next owner step:** in the guest, open a terminal and run the read-only command block in the latest chat. Redact usernames/IPs/gateways before sharing. Do not send any PIN/password. This is needed to verify distro, architecture, free RAM/disk, routes, listeners, existing SSH/Wazuh packages and isolation. Do not install or enable SSH before its separate scoped approval.

## Guest service reachability — 2026-12-21 12:51 UTC

- `vmrun getGuestIPAddress` returned an address for the already-running VMware guest; the address was kept out of output and evidence. Host-initiated TCP checks to guest ports 22 and 55000 both returned closed. No authentication was attempted. This confirms SSH/API are not reachable on those guest interfaces now; it does not prove packages are absent or rule out guest loopback-only listeners.
- No firewall, SSH, Wazuh, VM or network configuration changed. Host key pinning remains impossible until a guest SSH service is explicitly approved and enabled, then its key is verified through a trusted console path.
- **13:06 UTC follow-up:** official Wazuh 4.14.11 Manager/Agent Ubuntu amd64 DEB names and SHA-512 sidecars were confirmed. No artifact was fetched and no digest/signature was checked. Current frontend regression is 61/61 tests, typecheck, lint and build PASS. The next owner-provided evidence remains the guest read-only OS/resource/network/listener/package output; no secrets or guest PIN are needed.

### Host-side reachability recheck — 2026-12-21 13:05 UTC

- After owner reported Ubuntu open, VMware still showed one running guest and VMware Tools returned an address (withheld). Host TCP probes to guest ports 22 and 55000 both failed; no authentication or guest command was attempted. Host free RAM was 3.95/15.19 GiB.
- SSH automation is unavailable at present. Run the read-only guest console block below before choosing a Wazuh package or requesting approval for SSH/Manager/API configuration.

### Wazuh artifact integrity — 2026-12-21 13:14 UTC

- Downloaded only for verification: Manager 4.14.11-1 Ubuntu amd64 (642,427,378 bytes) and Agent 4.14.11-1 (13,673,850 bytes). Both SHA-512 hashes match the official HTTPS sidecars (**PASS**); no package was installed or executed.
- The host has no `gpg`/`gpgv`, so GPG signature verification remains **NOT RUN**. The public package files remain in `%TEMP%` outside the repository. This does not remove the guest facts, deployment topology or approval gates.

### Guest read-only facts to collect

From the VM console, open a terminal and run this block without `sudo`. Replace usernames, IPs and gateway addresses with `[redacted]` before sharing. Do not share a PIN or password.

```bash
printf '\n--- OS / CPU ---\n'; cat /etc/os-release; uname -m; nproc
printf '\n--- Memory ---\n'; free -h
printf '\n--- Disk ---\n'; df -h / /var/ossec 2>&1
printf '\n--- Interfaces / routes ---\n'; ip -brief address; ip route
printf '\n--- Listeners ---\n'; ss -lntup
printf '\n--- Relevant services ---\n'; systemctl is-active ssh wazuh-manager wazuh-agent 2>/dev/null || true
printf '\n--- SSH host-key fingerprints (if present) ---\n'; if command -v ssh-keygen >/dev/null 2>&1; then for key in /etc/ssh/ssh_host_ed25519_key.pub /etc/ssh/ssh_host_ecdsa_key.pub /etc/ssh/ssh_host_rsa_key.pub; do if [ -r "$key" ]; then ssh-keygen -lf "$key"; fi; done; fi
printf '\n--- Relevant packages ---\n'; for p in openssh-server wazuh-manager wazuh-agent filebeat wazuh-indexer wazuh-dashboard; do dpkg-query -W -f='${binary:Package} ${Version}\n' "$p" 2>/dev/null || true; done
printf '\n--- GPG verifier ---\n'; if command -v gpgv >/dev/null 2>&1; then gpgv --version 2>/dev/null | head -1; else printf 'gpgv unavailable\n'; fi
```

## Dedicated Wazuh VM installer handoff — 2026-12-21 16:04 UTC

- Wazuh VM selected in Workstation is `dedicated Wazuh VM`; the PCIe error is resolved and Ubuntu Server 24.04.5 installer is open at Profile configuration. It has not installed the OS or received credentials.
- Owner must complete the profile credentials directly in VMware, confirm only the new 60 GB virtual disk for Ubuntu installation, preserve NAT + VMnet1 (no bridged networking), and select OpenSSH Server. Do not send the password in chat.
- After install/reboot, provide only sanitized output of OS, architecture, `free -h`, `df -hT /`, `df -hT /var/ossec`, `ip -brief address`, `ip route`, `ss -lntup`, `systemctl is-active ssh`, and `ssh-keygen -lf` for public host-key files. Redact all private/NAT addresses, usernames as desired, and credentials; retain the VMnet1 address locally for later pinning.
- Current host samples after boot were 4.84/4.82/4.67 GiB. Wazuh 4.14.11 signature checks are PASS; no Wazuh component, Collector, network/security rule, DB or lifecycle action has been applied.
## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Guest facts collected — 2026-12-21 16:59 UTC

The owner supplied the output of a read-only SSH command over the pinned key identity. Guest OS/architecture and CPU/RAM are verified. Root is the future `/var/ossec` volume and has 21.432 GB free; `/var/ossec` does not yet exist. The 60 GiB virtual disk has room in its LVM-backed partition, but `vgs`/`lvs` free extents still need a privileged read. Manager package installed-size is 1,215,163 KiB, so the post-install free-space check is mandatory before first start.

NAT and VMnet1 host-only routes are verified with no bridged adapter; NAT remains the default outbound route. The pinned SSH host-key fingerprint matched the guest. UFW unit state is active, but effective policy is **NOT RUN** because the owner command used noninteractive sudo and produced no policy. The host can reach guest VMnet1 TCP/22; Manager ports remain closed. No Wazuh package or service is present.

Next exact prerequisite: read effective UFW rules and LVM free extents with interactive `sudo` over the existing host-only SSH path; no network or filesystem mutation has yet been applied. Wazuh install/start and genuine event acceptance remain pending.

### Privileged read-only follow-up — 2026-12-21 17:03 UTC

The owner provided the requested privileged diagnostic output: UFW is inactive; `ubuntu-vg` has 28.47 GiB free and the 28.47 GiB root LV can be grown within the existing virtual disk. No guest state was changed. Manager installation and UFW host-only policy are still pending; next verify root free space after any installation and before first Manager start.

The owner then ran the narrowly scoped online root-LV expansion to 55 GiB. It completed successfully and left 48.32 GB available on `/`. This is inside the existing 60 GiB VMDK; Manager remains uninstalled and UFW remains inactive until the host-only allowlist is configured.

### Current Wazuh bootstrap check — 2026-12-22 02:48 UTC

- The local deployment preflight, package digest, pinned host identity and 17 isolated tests passed. A read-only SSH attempt using the host-key pin and existing local management key returned `Permission denied (publickey,password)`; the password was not tried, and no guest command or mutation occurred.
- Exact next step: run `scripts/provision-wazuh-manager.ps1` with `-Apply` in an interactive PowerShell window. OpenSSH will prompt for the Ubuntu login password once to install the public key; the script will then prompt for Ubuntu sudo authentication. Do not put either password in command arguments or chat. After bootstrap, the script continues automatically through package preflight/install, guest configuration, host-only TLS verification and cleanup.
- If the previously shared guest password is still active, change it before using the interactive prompt because it appeared in chat. No Wazuh package, firewall rule, service, database row, VM power state, or network configuration was changed in this check.

## Current UAT and live integration status — 2026-12-22 04:42 UTC

- Existing current-source Browser UAT is retained: the prior run covers Admin/Analyst/Operator/Viewer, route and API authorization, CRUD safeguards, CSV, notifications, metadata-only simulation, keyboard/focus and 390px responsive checks. No regression was found that requires repeating those PASS workflows. Spoken screen-reader output remains **NOT RUN**; there is no compatible audio-input channel to capture it.
- Production `cyberlab` is still at Alembic head `20261221_03`, verified read-only. Wazuh 4.14.11 API and pinned SFTP reads now PASS; only metadata was returned and existing history skipped. No production event was ingested.
- Windows Agent installation remains blocked on Windows Administrator elevation. Wazuh's built-in `000:active` local self-monitor is not evidence of a Windows endpoint heartbeat.
- Do not use the older loopback UAT process on 5174/8011 as current-source evidence: its OpenAPI still exposes 66 paths versus 78 on 8000. Existing current-source isolated Browser UAT evidence was collected on 5175/8012 and is already recorded above.
- The Ubuntu password supplied in chat was not replayed or written to repository files. Treat any credential shared in chat as exposed and rotate it before using it outside this isolated lab.

### Guest SSH key-only verification — 2026-12-22 04:49 UTC

- Routine guest reads no longer need an owner login prompt: strict key-only SSH succeeded. Guest is Ubuntu 24.04.5 x86_64 with 3.20 GB RAM available and 46.48 GB root/`/var/ossec` free.
- Manager and gateway are active. Port 1514 is VMnet1, gateway 55000 is VMnet1, raw API 55001 is loopback, and enrollment 1515 is absent. UFW was not re-read because the SSH account has no noninteractive sudo authentication; no firewall change occurred.

### Wazuh and Collector live UAT — 2026-12-22 05:44 UTC

| Assertion | Status | Evidence / remaining step |
|---|---|---|
| Manager release, OS, resources and listeners | PASS | Wazuh Manager 4.14.11-1 active on Ubuntu 24.04.5; 3.245 GB guest RAM available and 46.479 GB free on root/`/var/ossec`; one light-load cgroup sample 251,367,424 bytes. Ports 1514/55000 bind VMnet1; 55001 is loopback; 1515 absent. |
| Genuine benign FIM event | PASS — isolated UAT | Alert 562/rule 554/level 5 from manager agent `000`; source and ingestion times are in `LIVE-INTEGRATION-RESULTS.md`. Event persisted only in guarded `cyberlab_test` schema. |
| Dashboard/API event chain | PASS — API-backed UAT | Dashboard, alert detail, linked incident 1, notification, auto-create audit, and both CSV exports passed. The temporary policy is disabled and no production alert was created. |
| Collector timestamp regression | PASS | Agent `000` year-9999 `lastKeepAlive` is treated as unknown. Targeted suite: 59 passed; Ruff passed. |
| Test cleanup | PASS | Original Manager config hash restored; marker removed; Manager active; temporary source UAT services 8012/5175 stopped. |
| External Agent | BLOCKED | Requires elevated Windows Admin installation and separately approved narrow guest port/enrollment change; no Agent identity is registered. |
| Production event chain | BLOCKED | Collector remains disabled for `cyberlab`; exact approval is required before enabling one real production ingest. |
| VM lifecycle / spoken screen reader | NOT RUN | No exact VM action approval or compatible speech-capture channel. |

No owner acceptance is implied by these results. Production DB stayed at `20261221_03`; no test rows were copied to it.

### Runtime sync follow-up — 2026-12-22 05:58 UTC

- **PASS:** controlled source restart through project-owned scripts. Production startup guard confirmed `cyberlab` and runtime least privilege; database remained at `20261221_03`.
- **PASS:** UI/API pairs `5173/8000` and `5174/8011` returned HTTP 200; all listeners bind to `127.0.0.1`. Production Collector is explicitly disabled. Temporary test pair `5175/8012` is stopped.
- This applies the parser fix to the running local backend. Source remains an uncommitted worktree, so release checkpoint parity and owner acceptance are still pending. No production event write occurred.

### Existing UAT process cleanup — 2026-12-22 06:01 UTC

The older UAT listeners on 5174/8011 map to repository-recorded processes. A guarded stop was rejected by the host policy before execution and both listeners remain active; production ports and `cyberlab_test` were untouched. Temporary current-source UAT on 5175/8012 remains stopped. Owner-authorized process control is still needed to release 5174/8011.

Guest SSH verification at 05:44 used owner-provided authentication in a hidden local prompt for read-only commands; no password was placed in command arguments or repository files. The credential was previously shared in chat; rotate before using it outside this isolated lab.

### Upstream Wazuh version status — 2026-12-22 06:06 UTC

- Official release pages list 4.14.12 from 2026-12-21 and 5.0.0 from 2026-12-15. The installed 4.14.11-1 is the owner-selected tested build and has verified package provenance, but it is one patch behind. No public community EOL date was found in the checked release documentation; commercial support cannot be inferred without its contract.
- Documentation caveat: the dedicated 4.14.12 release page and package list include 4.14.12, but the main 4.x release index still lists 4.14.11 as its newest entry. Treat this as an upstream documentation lag and do not infer a support entitlement; Wazuh support terms are subscription/contract based.
- 4.14.12 security and compatibility implications are recorded in the provisioning gate. Its package signature and live Collector compatibility are not verified, so it was not installed. Wazuh 5.0 is not compatible with the approved Manager-only topology/current guest capacity; it requires a separate architecture decision.
## Owner handoff mới nhất — 2026-12-22 15:27 UTC

- Current-source UAT vẫn mở ở `http://127.0.0.1:5175/dashboard`; API là `http://127.0.0.1:8012`. Chỉ dùng `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`; collector disabled.
- Bước còn lại cần tai người: bật Windows Narrator bằng `Ctrl+Win+Enter`; dùng Tab tới nút **Notifications**, nhấn Enter; nghe xác nhận tên/role nút, “Live updates connected” và “No notifications yet”. Tab qua minimum severity, sound và Close; nhấn Escape; xác nhận focus về lại Notifications. Gửi kết quả speech/focus, không gửi credentials. Không đánh dấu PASS nếu chưa nghe trực tiếp.
- VMware Workstation báo “exclusive lock” vì `vmrun -T ws start ... nogui` đã giữ VMX của `dedicated Wazuh VM`. VM đang chạy; đóng hộp thoại và không xóa file `.lck`, không bật thêm instance. Ubuntu Server không có desktop GUI. Muốn chuyển sang console Workstation sẽ cần dừng Manager có kiểm soát trước; hiện chưa dừng.

## Owner handoff cập nhật — 2026-12-22 15:44 UTC

- UAT hiện vẫn phản hồi trên `http://127.0.0.1:5175/dashboard`; health tại API `8012/api/v1/health` và OpenAPI đều trả HTTP 200. Đây là UAT dùng schema riêng `cyberlab_test`, không phải production `cyberlab`.
- Việc Workstation báo exclusive lock là do cùng VMX đang được phiên headless quản lý hiện tại sử dụng. Chọn **OK** để đóng cảnh báo; không xoá `.lck`, không mở bản sao VM và không tắt VM. Manager vẫn đang hoạt động. Ubuntu Server là bản không có desktop GUI.
- Bước UAT thủ công còn thiếu vẫn là nghe Narrator: `Ctrl+Win+Enter`, Tab đến **Notifications**, Enter; xác nhận tên nút, trạng thái live/no-notifications, điều hướng qua các tuỳ chọn, nhấn Escape và xác nhận focus về nút Notifications. Gửi kết quả đã nghe và hành vi focus; chưa đánh dấu PASS nếu chưa xác nhận.
- Windows Agent chưa cài; MSI đã xác minh chữ ký Wazuh Inc nhưng cần token PowerShell Administrator. Enrollment yêu cầu một thay đổi có phạm vi hẹp trên Manager/host-only firewall; production event và VM lifecycle vẫn cần duyệt riêng trước khi ghi dữ liệu hoặc thay đổi trạng thái thật.

### Bước thao tác owner tiếp theo — Agent enrollment

Scope Agent đã được owner duyệt. Sau hai lần rollback an toàn, script đã dùng đúng validator Wazuh 4.14 `wazuh-authd -t`. Bản staged operator/helper hiện khớp SHA-256 với repo (operator `1a17be3c…681c7c`, helper `38d14af6…e928410`). Từ PowerShell thường, chạy lệnh dưới đây; SSH sẽ hỏi mật khẩu sudo Ubuntu trong terminal. Không gửi mật khẩu vào chat. Script tạo backup, thêm đúng hai allow rule host-only nếu thiếu, cấu hình authd và restart Manager khi cần. Gửi lại phần output không có bí mật để xác minh rồi mới chuyển sang cài MSI trong PowerShell Administrator.

```powershell
ssh.exe -i "$env:USERPROFILE\.ssh\cyberlab-wazuh-admin-ed25519" -o IdentitiesOnly=yes -o "UserKnownHostsFile=$env:USERPROFILE\.ssh\known_hosts.cyberlab-wazuh" -o HostKeyAlias=cyberlab-wazuh -o StrictHostKeyChecking=yes -tt <guest-account>@<WAZUH_MANAGER_HOST_ONLY_IP> "sudo /bin/bash /home/<guest-account>/cyberlab-wazuh-agent-enrollment-20261222T155949Z/wazuh-manager-enable-hostonly-enrollment.sh <WAZUH_MANAGER_HOST_ONLY_IP> <WINDOWS_HOST_ONLY_IP> ens193"
```

Kết quả mong đợi: `WAZUH_HOST_ONLY_ENROLLMENT_READY ... ports=1514,1515 source_restricted=true service=active`. Nếu script dừng và báo rollback, gửi lỗi đã lược bỏ thông tin bí mật; không tự sửa UFW hay xoá backup.
## Owner action — install the approved Windows Agent

The Manager is active with enrollment configured. Host-only TCP/1514 and TCP/1515 pass, while the same ports are unreachable through the guest NAT address. The owner read-only certificate check confirms that the configured enrollment certificate is `/var/ossec/etc/sslmanager.cert` and is self-issued. The install helper now requires the matching SHA-256 pin and a valid CA certificate before it can invoke MSI.

From **PowerShell opened with Run as administrator**, run:

```powershell
Set-Location <WINDOWS_PROJECT_ROOT>; & .\scripts\stage-and-install-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP> -ManagerSshUser <GUEST_SSH_USER> -ManagerCertificateSha256 <previous-Manager-certificate-fingerprint>
```

The script uses the pinned SSH host key to copy only the public Manager certificate, asks for Ubuntu `sudo` in the terminal, checks the certificate fingerprint/CA constraints, then runs the reviewed MSI installer. It does not collect Windows Event Logs, Syscollector, SCA, Rootcheck or Active Response; FIM is restricted to the empty dedicated `logs\wazuh-fim-test` directory. It does not create a FIM event or write to production PostgreSQL. If the certificate check fails, MSI is not started. Send the non-secret output; do not send either password.

Expected success includes `Result: PASS`, `Service: Running`, `Connection: connected`, and `FimTestEventCreated: False`. This establishes Agent enrollment and heartbeat only. A genuine production event still requires its separately approved gate.

If an earlier attempt reported a `Get-NetIPAddress` CIM query error, the updated installer now handles the route diagnostic's CIM object and validates the actual VMnet1 source address. The failed attempt stopped before MSI (`WazuhSvc` was absent). Rerun the same command above from an elevated PowerShell; the already staged file is only the public Manager certificate and is revalidated against the pinned SHA-256 before MSI.

### Installer retry safety update — 2026-12-22 17:12 UTC

The [Wazuh 4.14 Windows installation guide](https://documentation.wazuh.com/4.14/installation-guide/wazuh-agent/wazuh-agent-package-windows.html) places the explicit `Start-Service WazuhSvc` step after MSI installation. The CyberLab installer now invokes MSI without `WAZUH_*` deployment variables, then writes and validates the CA-pinned, least-scope `ossec.conf` before it starts the service. This prevents enrollment/monitoring from starting before trust and collection scope are applied. The targeted PowerShell regression verifies this argument list and rejects embedded quotes in paths. The command above is unchanged and is ready to rerun from elevated PowerShell.

### Retry preflight — 2026-12-22 17:16 UTC

Read-only host checks confirm the public Manager CA is already staged in ProgramData and passes the reviewed SHA-256 pin, validity and CA constraints. The 4.14.11-1 MSI remains staged with valid Wazuh Authenticode signature and expected SHA-512. `WazuhSvc` and the Agent install directory are absent. The command above will reuse and revalidate the local public CA, so it should not ask for Ubuntu sudo again; only run it from **Administrator PowerShell**.

### Latest read-only checkpoint — 2026-12-22 17:12 UTC

- The direct production DB read returned `cyberlab.public`, role `cyberlab_migrator`, Alembic `20261221_03`; no DB write occurred. Production services on 5173/8000 are currently stopped; isolated current-source UAT on 5175/8012 responds HTTP 200.
- Wazuh Manager and API gateway remain active on the already-running Ubuntu Server 24.04.5 guest. Fresh host-only route selection resolves to VMnet1 at `<WINDOWS_HOST_ONLY_IP>`; TCP/1514 and 1515 probes pass. Windows Agent service is still absent; the installer route and MSI sequencing fixes pass local regression. Rerun the approved command from elevated PowerShell.
- Notification keyboard/focus assertions passed. Actual Narrator speech remains unverified because audio capture is unavailable in the current automation session; owner listening is required.
- No production Wazuh event or real VM lifecycle operation has been performed. No Git publication or owner acceptance is implied by this checkpoint.

### Route failure follow-up — 2026-12-22 17:22 UTC

The owner reported a CIM query failure before MSI. The current source no longer passes the route diagnostic object into a `Get-NetIPAddress -IPAddress` CIM filter: a read-only live run passed the actual `CimInstance` through the route helper, resolved `<WINDOWS_HOST_ONLY_IP>` on VMware Network Adapter VMnet1, and confirmed TCP/1514 and 1515. The targeted regression also passes. `WazuhSvc` remains absent, confirming the reported failed attempt had no install side effect. Retry the same command above from **Administrator PowerShell**. The already staged certificate means no Ubuntu sudo prompt is expected. Do not run the installer in a non-elevated terminal.

### Partial MSI recovery — 2026-12-22 17:30 UTC

The signed 4.14.11-1 MSI completed with status 0. The first post-install check then failed because this Windows package contains `wazuh-agent.exe`, not the separate `wazuh-agentd.exe`, `wazuh-modulesd.exe`, `wazuh-syscheckd.exe`, and `wazuh-execd.exe` binaries expected by the script. `WazuhSvc` is installed but **Stopped**, and `client.keys` is empty; no enrollment, heartbeat, FIM event or production write is claimed. Do not uninstall or rerun MSI. The current wrapper/installer has a guarded partial-install recovery path and will apply the reviewed CA-pinned/FIM-only config without reinstalling, but first verifies the service path, exact 4.14.11 version, empty client key, and that `ossec.conf` still matches the installer-created baseline. Run the same elevated command above again. If any guard rejects the state, stop and send the non-secret error.

### Wazuh 4.14 configuration contract check — 2026-12-22 17:34 UTC

The recovery configuration was cross-checked against the [Wazuh 4.14 `client` reference](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/client.html): `<enrollment><server_ca_path>` is a supported CA pin that verifies the Manager certificate, and absolute paths are allowed. The [Windows 4.14 enrollment guide](https://documentation.wazuh.com/4.14/user-manual/agent/agent-enrollment/enrollment-methods/via-agent-configuration/windows-endpoint.html) documents the Windows `ossec.conf` path. The [configuration verification reference](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/verifying-configuration.html) lists per-daemon `-t` checks under `/var/ossec/bin`; the installed Windows MSI inventory has no corresponding individual daemon executables. The corrected workflow therefore performs strict XML/settings validation while stopped, then verifies the actual service/state after start.


### Latest verification — 2026-12-22 17:38 UTC

The approved MSI is already installed; **do not reinstall it**. A source fix now uses guarded recovery for the stopped, unenrolled 4.14.11 service. Local regression and parser tests pass, but protected config verification and service start have not run because the assistant process is not elevated and the open Administrator terminal is not exposed to automation. Later owner checks confirmed SYSTEM and BUILTIN\Administrators have Full Control; the live XML hash/parse and filtered log summary are still needed to isolate `(1226)`.

Read-only Wazuh Manager API access passed through the configured CA and returned one active internal Manager agent. Host-key-pinned SFTP authentication passed, but `/var/ossec/logs/alerts` currently has zero entries; no alert data was available. Collector worker remains disabled and no production database write or synthetic event occurred.

### Read-only diagnosis after Agent service stop — 2026-12-23 04:54 UTC

The wrapper reported that the installed/configured Agent did not become connected within 90 seconds. A fresh non-elevated check confirms `WazuhSvc=Stopped`, no `wazuh-agent.state`, and empty `client.keys`; the protected `ossec.log` and `ossec.conf` cannot be read without elevation. Do not reinstall MSI, create a FIM event, or retry the service until the stop cause is reviewed.

In **PowerShell Administrator**, run this read-only diagnostic block. It prints selected non-secret config fields and filtered log lines; it does not change service/configuration or show `client.keys` contents:

```powershell
$root = Join-Path ${env:ProgramFiles(x86)} 'ossec-agent'
$svc = Get-CimInstance Win32_Service -Filter "Name='WazuhSvc'"
"Service=$($svc.State); StartMode=$($svc.StartMode); ExitCode=$($svc.ExitCode)"
$configPath = Join-Path $root 'ossec.conf'
try {
    [xml]$doc = Get-Content -LiteralPath $configPath -Raw -ErrorAction Stop
    foreach ($path in @(
        '/ossec_config/client/server/address', '/ossec_config/client/server/port',
        '/ossec_config/client/server/protocol', '/ossec_config/client/enrollment/enabled',
        '/ossec_config/client/enrollment/manager_address', '/ossec_config/client/enrollment/port',
        '/ossec_config/client/enrollment/agent_name', '/ossec_config/client/enrollment/server_ca_path',
        '/ossec_config/syscheck/directories'
    )) {
        $node = $doc.SelectSingleNode($path)
        if ($node) { "$path=$($node.InnerText)" }
    }
} catch { "ConfigReadOrParseError=$($_.Exception.GetType().Name)" }
$logPath = Join-Path $root 'ossec.log'
try {
    $matches = @(Get-Content -LiteralPath $logPath -Tail 100 -ErrorAction Stop |
        Where-Object { $_ -match '(?i)error|warning|critical|fatal|failed|invalid|connect|enroll|certificate|starting|stopping' })
    if ($matches.Count -eq 0) { 'No matching diagnostic lines in the last 100 log lines.' }
    foreach ($line in $matches) {
        $line = $line -replace '(?i)(authorization:\s*bearer\s+)[^\s,;]+', '$1[REDACTED]'
        $line = $line -replace '(?i)\b(password|token|secret|authorization)\b(\s*[:=]\s*)[^\s,;]+', '$1$2[REDACTED]'
        if ($line -match '(?i)private key|client\.keys|authorization_pass_path') {
            '[REDACTED sensitive log line]'
        } else {
            $line.Substring(0, [Math]::Min($line.Length, 500))
        }
    }
} catch { "AgentLogReadError=$($_.Exception.GetType().Name)" }
```

Send the non-secret output only. The recovery code has since been fixed and regression-tested; the already-installed Agent must now apply the corrected config and prove a Manager heartbeat. If native start still fails, do not create a FIM test file.

### Agent XML writer fix — 2026-12-23 08:37 UTC

- Official Wazuh 4.14.11 legacy XML parsing rejects the processing instruction emitted by the previous .NET `XmlWriter` defaults. The atomic writer now sets `OmitXmlDeclaration=$true` and preserves the approved config transformation/backup behavior.
- `scripts/tests/test_wazuh_windows_agent_config.ps1` and `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1` pass. The owner then ran the recovery command, but it stopped safely because `WazuhSvc` was Running. It did not rewrite configuration or create a FIM event.
- **Owner step required:** run the read-only Admin diagnostic below first. The Manager API currently sees only internal agent `000`, so Windows heartbeat is unverified. Do not rerun the installer wrapper while service is Running.

### Running-service recovery stop — 2026-12-23 08:42 UTC

- Read-only host checks report `WazuhSvc=Running/Automatic`, PID 25964, and a present state file. A pinned, TLS-verified read-only Manager API query returns one active agent (`000`, the Manager itself) and no `<registered-windows-agent>` row.
- The wrapper's stopped-service precondition is intentional; the error means it declined to overwrite a running Agent's configuration. Do not stop it or edit the protected file manually before reviewing the diagnostic.
- Run this read-only command in Administrator PowerShell and return its sanitized output (no passwords or tokens):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP>
```

- The diagnostic reports service state, state-file presence, `client.keys` byte count, package version, XML structure/hash, approved-scope match and bounded redacted log lines. It performs no service, file, firewall or enrollment mutation. A controlled repair can be prepared from that evidence if the exact installation state remains within the approved recovery boundary.

### Agent XML-load failure follow-up — 2026-12-23 05:03 UTC

Owner-provided elevated output confirms `WazuhSvc=Stopped`, `StartMode=Auto`, and exit code 0. The `.NET XmlDocument` read succeeded and printed the expected manager endpoint, TCP transport, enrollment name/port/CA path, and single approved FIM directory. The latest Wazuh log reports `(1226): Error reading XML file 'ossec.conf': (line 0)`, then an exit signal. The owner later confirmed SYSTEM has Full Control on the file, so the remaining concern is an Agent-specific configuration/parser rejection; do not reinstall MSI or start the service until it is isolated. The owner accidentally pasted the prior output and Markdown fence into PowerShell afterward; PowerShell reported parser errors, with no indication of any file or service mutation.

The current Codex process cannot read the protected config ACL. `WazuhSvc` runs as LocalSystem. The owner then verified with elevated `icacls.exe` that `NT AUTHORITY\SYSTEM` has Full Control on `ossec.conf`, so file ACL is not the cause. The pinned CA file exists, parses as a CA certificate, and also grants SYSTEM Full Control. The targeted config/recovery PowerShell regression passes. `vmrun list` currently reports zero running VMs and pinned SSH to the Wazuh guest times out. Read-only VMware inventory and `.vmx` checks confirm the registered dedicated guest is configured for 2 vCPU, 4096 MB, one NAT adapter and one VMnet1 adapter. Host free RAM stayed between 4.68 and 4.72 GiB over three samples spaced five seconds apart. No guest start, Agent retry, FIM event, production write, or VM operation was performed.

### Current-source browser and Windows Agent follow-up — 2026-12-23 05:22 UTC

- The isolated current-source UI/API were started with the existing guarded script: UI `127.0.0.1:5175`, API `127.0.0.1:8012`, database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, Collector disabled and worker off. The UAT target guard passed.
- In a temporary in-app browser tab, the previously supplied UAT Admin credential signed in successfully and rendered the dashboard. At a 390 CSS-pixel viewport, `window.innerWidth=390` and `document.documentElement.scrollWidth=375`; no horizontal overflow was detected. Sign out returned the UI to `/login`. This check did not open the notification center or perform CRUD. Dashboard alert/incident counts visible in this isolated schema remain historical UAT data and are not production or genuine live-event evidence.
- `scripts/tests/test_wazuh_windows_agent_config.ps1` passed. Read-only inspection by the non-elevated Codex process still receives Access Denied for the protected `ossec.conf`; the owner’s elevated `icacls.exe` output confirms SYSTEM Full Control. File ACL is ruled out, but the Wazuh parser cause is still unresolved. No Agent service start, guest start, FIM event, production ingestion, or Git operation occurred.
- Actual Narrator speech, a connected Windows Agent heartbeat, genuine production event flow, live VM lifecycle, and owner acceptance remain open.

### Config baseline hash calculation — 2026-12-23 05:23 UTC

- To make the next elevated comparison decisive, the current installer transformation was applied in memory to the verified MSI-created baseline backup and passed the project XML/settings validator. Expected output is 4,518 bytes, one `<ossec_config>` root, ten top-level sections, UTF-8 without BOM, SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB`.
- This hash describes the expected transformed config only; it is not a hash of the protected live file. Owner-side read-only hash/section output is still required to prove whether the live file matches. No installed file or service was changed.
- Wazuh 4.x enrollment documentation supports `<enrollment><server_ca_path>` for Manager identity verification; this does not prove that the complete live configuration passes the installed Agent parser. [Wazuh 4.14 client reference](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/client.html)

### One-command read-only diagnostic — 2026-12-23 05:30 UTC

- Added `scripts/diagnose-wazuh-windows-agent.ps1` to report the live config hash, byte prefix, XML structure and filtered/redacted recent Agent diagnostics. It requires an elevated token and contains no service, file-write, package or network mutation commands.
- `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1` passed; the diagnostic also parsed successfully and, under the current non-elevated token, returned `DIAGNOSTIC=BLOCKED reason=Administrator_required` with exit code 2. No protected config or log was read by this process.
- Owner command: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP>`. It reports whether live configuration matches expected SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB` without printing config values. Do not start/reinstall the Agent yet.

### Dedicated Manager VM start gate — 2026-12-23 05:37 UTC

- Host RAM samples were 6.57, 6.64 and 6.68 GiB at 05:31–05:32 UTC, then 6.63, 6.62 and 6.62 GiB during the guarded preflight at 05:33 UTC.
- VMware inventory maps `dedicated Wazuh VM` exactly to `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx`. Read-only VMX validation confirms 2 vCPU, 4096 MB, NAT on adapter 0 and VMnet1 on adapter 1. `vmrun.exe` and `vmware-authd.exe` have valid VMware/Broadcom Authenticode signatures. The VMX is not changed.
- `vmrun start ... nogui` from the Codex medium-integrity token returned `Unknown error`/exit `-1`; subsequent read-only `vmrun list` remained empty. `VMAuthdService` is stopped but configured Automatic. Current token reports Administrators as deny-only, so this process cannot start the service or guest. The existing VMware log records a completed suspend and a saved-state file; no resume/power operation succeeded.
- Added ignored local helper `logs\uat\start-wazuh-manager-vm.ps1`. Its `-PreflightOnly` run passed the exact inventory/VMX/signature and 3-sample 6 GiB checks, reporting `PREFLIGHT_PASS_NO_ACTION`; it does not act in that mode. The normal mode requires elevation, starts only `VMAuthdService` if needed, starts only this exact guest with `nogui`, and verifies `vmrun list`.
- Owner must execute the helper from Administrator PowerShell to cross the OS elevation gate. No VM, VMware service, Wazuh Agent, network, production database or Git state was changed in this check.

### Live state refresh — 2026-12-23 05:42 UTC

- A fresh `-PreflightOnly` run returned `PREFLIGHT_PASS_NO_ACTION` with host-available RAM samples 6.43/6.43/6.45 GiB. `VMAuthdService` remains Stopped and `vmrun list` reports zero guests. The exact guest and operation were already owner-approved; the normal helper needs an elevated token to start the required VMware service and this guest.
- Current-source UAT UI/API listeners remain `127.0.0.1:5175/8012`; `/api/v1/health` returned 200. Ports 8000 and 8011 refused connections. No production source parity is inferred from this check.
- Parser/API/route regressions passed (30 backend parser tests, 13 frontend API/route tests). No Agent or VM start, config mutation, production DB write, FIM event, or Git action occurred.
- Next owner step for the Agent is the read-only one-command diagnostic already listed above. It must report the current config hash/XML parse and redacted recent errors before any Agent start is attempted.

### Browser automation availability — 2026-12-23 05:43 UTC

- Computer Use enumerated one Chrome window, but `sky.activate_window` failed on the selected window. After refreshing the app/window selection once, activation failed again with the same `failed to activate captured window` result. No navigation, click, keystroke, form submission or other browser state change occurred.
- Existing browser assertions remain as previously recorded; this failed capture does not change their status. A fresh browser automation pass requires a targetable Chrome window. Narrator speech still requires owner listening.

### Wazuh 4.14.11 configuration contract review — 2026-12-23 05:52 UTC

- Reviewed the tagged [Wazuh 4.14.11 Windows Agent default configuration](https://raw.githubusercontent.com/wazuh/wazuh/v4.14.11/src/win32/ossec.conf): it uses one `<ossec_config>` root and a `<client><server>` structure. This is consistent with the installer transformation's intended root/client shape.
- The [Wazuh 4.14 `client` reference](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/client.html) explicitly documents `<client><enrollment><server_ca_path>` as a valid path to a CA certificate, including absolute paths. Therefore this field is not ruled out as unsupported merely by name, but the docs do not prove the installed Windows binary accepts the complete live file.
- `(1226)` remains unresolved. No config edit, service start, reinstall, or other host mutation was made. The elevated live hash/XML/log diagnostic remains necessary.

### Recovery wrapper guard recheck — 2026-12-23 08:51 UTC

- **PASS — read-only service check:** `WazuhSvc` remains Running/Automatic, PID 25964, with the expected Wazuh Agent executable. The owner’s latest recovery-wrapper output says `A partial-install recovery is allowed only while WazuhSvc is stopped.` The wrapper exited at its precondition; it did not rewrite `ossec.conf`, reinstall the MSI or create a FIM test file.
- **BLOCKED — diagnosis needed before repair:** latest Manager API evidence still lists only internal agent `000`; Windows heartbeat is unproven. Run only the read-only Admin diagnostic above. Do not stop the service or rerun the recovery wrapper until the current config hash, approved-scope match and redacted logs have been reviewed.
- The Codex process attempted the same diagnostic under its current token and received `DIAGNOSTIC=BLOCKED reason=Administrator_required` (exit 2). It did not read the protected config/log or change service/file state. This confirms the required owner step is an elevated PowerShell invocation.

### Sửa enrollment TLS — bước chạy bởi chủ dự án — 2026-12-23 09:11 UTC

Chẩn đoán Administrator mới nhất xác định lỗi danh tính chứng thư: fingerprint CA đã stage khớp cert Manager, nhưng Windows xác minh endpoint là IP <WAZUH_MANAGER_HOST_ONLY_IP> trong khi cert cũ là CN=Wazuh và không có SAN. Giữ nguyên xác minh danh tính TLS.

Chủ dự án đã duyệt xoay cert/key Manager trong phạm vi hẹp, có backup/rollback chỉ root truy cập, restart wazuh-manager một lần, chuyển cert công khai và recovery Agent có kiểm soát. Helper và regression local đã sẵn sàng. Bản sửa mới chưa thay cert hay service live.

Chạy đúng một lệnh này trong PowerShell (SSH sẽ hỏi sudo Ubuntu; nhập mật khẩu tại prompt đó, không gửi qua chat):

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\run-wazuh-manager-agent-certificate-rotation.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP> -ManagerSshUser <GUEST_SSH_USER> -ExpectedCurrentCertificateSha256 <previous-Manager-certificate-fingerprint>

Kết quả mong đợi có WAZUH_MANAGER_AGENT_CERTIFICATE_READY, tls_verify_ip=PASS, service=active, SHA-256 chứng thư công khai mới và đường dẫn backup chỉ root đọc. Nếu có lỗi/rollback, dừng và gửi output đã loại bỏ thông tin nhạy cảm. Nếu thành công, trong Administrator PowerShell chạy wrapper Agent hiện có bằng SHA-256 vừa in:

    Set-Location <WINDOWS_PROJECT_ROOT>
    $pin = Read-Host 'Nhập SHA-256 công khai vừa được in'
    & .\scripts\stage-and-install-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP> -ManagerSshUser <GUEST_SSH_USER> -ManagerCertificateSha256 $pin

Wrapper giờ luôn lấy cert công khai mới từ guest đã pin và chỉ thay cert local sau khi DER pin và CA constraints khớp. Nó chỉ được phép stop/rewrite/start Agent đã xác minh là cài đặt dở nhưng chưa enrollment; không cài lại MSI. PASS cần WazuhSvc=Running, state=connected và API Manager liệt kê Agent đúng tên/trạng thái active. Bước này không tạo FIM event.

### Cập nhật TLS và lệnh Agent mới nhất — 2026-12-23 09:25 UTC

Lượt chạy rotation helper vừa rồi **đã dừng an toàn** vì cert Manager hiện tại không còn trùng fingerprint cũ; nó không backup/thay cert hoặc restart Manager. Kiểm tra TLS chỉ đọc sau đó xác nhận Manager đang trình bày cert mới SHA-256:

    <current-Manager-certificate-fingerprint>

Cert đang phục vụ có CN và IP SAN <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint bật; handshake TLS 1.3 với xác minh hostname/IP thành công. Cert đang stage tại Windows vẫn cũ (<previous-Manager-certificate-fingerprint>, CN=Wazuh, không SAN). Vì vậy **không chạy lại cert rotation**. Chỉ chạy bước Agent trong Administrator PowerShell:

    Set-Location <WINDOWS_PROJECT_ROOT>
    & .\scripts\stage-and-install-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP> -ManagerSshUser <GUEST_SSH_USER> -ManagerCertificateSha256 <current-Manager-certificate-fingerprint>

Wrapper sẽ hỏi sudo Ubuntu để sao chép public cert hiện tại qua SSH đã pin. Nó kiểm SHA-256/CA trước khi thay cert Windows; sau đó chỉ recovery service Wazuh Agent đã cài dở nhưng chưa enrollment, không chạy lại MSI. Nếu pin/cert không khớp hoặc recovery guard fail, dừng và gửi output đã loại bí mật. PASS cần service Running, state connected và Manager API liệt kê <registered-windows-agent> active.

### Agent heartbeat đã được owner xác nhận — 2026-12-23 09:32 UTC

- Wrapper PASS: Agent 4.14.11-1, WazuhSvc Running, connected, tên `<registered-windows-agent>`; không chạy lại MSI. FIM vẫn giới hạn ở `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`, chưa tạo file.
- Đối chiếu độc lập bằng current-source Wazuh API/CA: Manager v4.14.11, đúng Agent active. Pinned SSH/SFTP auth PASS; alerts.json chưa tồn tại.
- Collector production vẫn disabled. Chỉ bật và tạo một benign file/event sau khi owner phê duyệt ghi một event vào database `cyberlab`; không tạo bản ghi giả.

### Collector source initialization regression — 2026-12-23 09:37 UTC

- Fixed the case where `alerts.json` does not exist before the first Wazuh alert. Initial absent source now yields an empty checkpoint candidate; a later first file is read from byte zero, without being classified as historical or a source gap. A file disappearing after a real checkpoint still fails closed.
- 32/32 parser/SFTP tests PASS. Read-only live API still confirms the Windows Agent active; the live SFTP alerts file is still absent. No production worker was enabled and no DB write/event occurred.
- Read-only database check confirms `cyberlab` at migration `20261221_03`, zero Wazuh checkpoint rows and no security policy. Rule 554 is level 5; a min-level-5 auto-incident policy would affect every Wazuh alert at level 5+. Owner approval is required before adding it or enabling the production Collector.
- Read-only least-privilege review found only the intended column-level Agent sync updates and no audit UPDATE/DELETE. The related PostgreSQL Agent/RBAC regression passed 1/1 in an isolated schema.

### Remaining owner-only UAT — 2026-12-23 09:47 UTC

- **Narrator (NOT RUN):** use the current-source isolated UI at `http://127.0.0.1:5176/users`. Owner manually enables Narrator, Tabs to Notifications, opens the panel, listens for the button accessible name and live/status text, then Tabs and presses Escape to confirm focus returns to Notifications. Record the exact observed announcement; do not infer PASS from the accessibility tree. The app's current notification empty-state or rows should be recorded as actually rendered, not assumed.
- **VM lifecycle (NOT RUN):** no exact test VM/action has been selected in this checkpoint. Do not use the Wazuh VM or an intentionally vulnerable guest as a test target without a specific owner approval.

## Current evidence refresh — 2026-12-23 10:07 UTC

- **PASS — Agent heartbeat:** current pinned-CA Manager API read returned two agents, including `<registered-windows-agent>` with status `active`, version `Wazuh v4.14.11`. The owner's elevated wrapper output reported WazuhSvc Running/connected, Agent `4.14.11-1`, and the approved FIM-only path. No FIM event was created.
- **PASS — current-source UAT smoke:** Admin login, dashboard render and logout were exercised against an isolated target-guarded `cyberlab_test` schema with the Collector disabled. Existing UAT dashboard rows are not genuine Wazuh records. The temporary `5175/8012` smoke processes were stopped; the owner pair `5176/8013` remains healthy.
- **PASS — read-only runtime:** host RAM sample was 2.65 GiB available, CPU average 8%. Strict pinned SSH facts identify Ubuntu Server 24.04.5, 2 vCPU, ~46.5 GB free on `/var/ossec`, NAT and host-only interfaces; default route uses NAT. UFW rules remain unverified because `sudo` is interactive. No route/firewall change was attempted.
- **Remaining gates:** (1) owner approval for one production event plus policy/Collector/backend scope; (2) exact test VM and exact lifecycle action approval; (3) owner listening test for Narrator. Do not use test fixtures as production evidence or power-cycle any VM.

## Host and hypervisor read-only refresh — 2026-12-23 10:08 UTC

- `VMAuthdService` is Running/Automatic; read-only VMware inventory shows only `dedicated Wazuh VM` running, and VirtualBox reports zero running VMs. Host RAM available is 2.94 GiB, so no additional VM was started. No VM state changed.

### Current status — 2026-12-23 10:24 UTC

- **PASS — Windows Agent:** owner wrapper confirms version `4.14.11-1`, service Running, `connected`, and the FIM-only directory `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`; all other named telemetry/response modules remain disabled. The certificate fingerprint was pinned by the wrapper. MSI was not rerun and no FIM file was created.
- **PASS — Manager read-only state:** CA-verified API sees `<registered-windows-agent>=active` and Manager `Wazuh v4.14.11` (two agents total).
- **PASS — target safety check:** production transaction was explicitly read-only and confirmed `cyberlab`/`public`, zero production security policies, zero Collector checkpoint for `local-manager`, and disabled Collector configuration. No production write occurred.
- **PASS — UAT endpoint availability:** `http://127.0.0.1:5176/` and `http://127.0.0.1:8013/api/v1/health` return HTTP 200. Existing test rows remain isolated in `cyberlab_test` and are not Wazuh live evidence.
- Host currently has 3.12 GiB available RAM. No additional VM was started; the live VM lifecycle assertion is still NOT RUN.
- **Remaining owner gates:** (1) decide whether to approve a temporary production policy at minimum rule level 5, which affects every alert at level 5 or higher, and one genuine benign FIM file event followed by verification of the full production chain; (2) listen with Narrator and report the actual spoken Notifications/status/focus-return result; (3) name and approve an exact test VM and power operation once resource prerequisites are met; (4) review the current exact Git bundle before any stage/commit/push. M07–M14 are not marked accepted.

### Production services available — 2026-12-23 10:33 UTC

- Current-source production UI/API are restored on loopback `http://127.0.0.1:5173` and `http://127.0.0.1:8000`; health, Swagger, OpenAPI (78 paths) and Vite API proxy pass. No sign-in was performed in this check.
- Startup used process-scoped overrides to disable VM-job, inventory-sync, metrics and Wazuh Collector workers; `backend/.env` remains unchanged. Database guard passed, revision is `20261221_03`, and no data write or migration occurred.
- RAM currently available is 2.77 GiB; do not start another VM before the recorded 4 GiB gate. Only `dedicated Wazuh VM` is running.

### Guest firewall verification history

The initial pinned SSH attempt `sudo -n /usr/sbin/ufw status verbose` returned `sudo: a password is required`; it made no privileged change. The owner later supplied the live interactive `sudo ufw status verbose` output recorded below. The inbound host-only rules are now verified; outbound NAT remains allowed, so full egress isolation is still not claimed.

### Owner-provided guest firewall and final UAT target — 2026-12-23 16:31 UTC

- The owner provided the live sudo ufw status verbose result. UFW is active, incoming defaults to deny, outgoing to allow, routed traffic is disabled. On ens193, guest <WAZUH_MANAGER_HOST_ONLY_IP> allows TCP 22, 55000, 1514 and 1515 only from host-only peer <WINDOWS_HOST_ONLY_IP>. NAT outbound remains permitted; this is not full egress isolation. The prior Guest firewall evidence needed note is fulfilled by this output.
- Current-source isolated UAT target: UI http://127.0.0.1:5177/login, API health http://127.0.0.1:8014/api/v1/health. Both returned 200. The backend launch guard confirms cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, Alembic 20261221_03, and Collector/jobs/metrics disabled. No authentication or write occurred in this refresh.
- http://127.0.0.1:5175 and API port 8012 were independently observed listening, but their process database/schema target is unverified. Do not use these endpoints for UAT or stop them until their owner and target are identified.
- For the remaining Narrator assertion, use the prepared 5177 login and an existing UAT account whose password you know. Then enable Narrator, navigate to Notifications and check the announcement/status and focus restoration after closing the dialog. Report the exact spoken result; do not send credentials.
- The Wazuh VM is the only running VM per owner output. No VM operation occurred. Production Collector remains disabled and no genuine production event was created.

### Live infrastructure and package verification — 2026-12-23 16:47 UTC

- Strict pinned SSH recheck identifies Ubuntu Server 24.04.5 LTS x86_64, 2 vCPU, about 3.0 GiB guest-available RAM and about 44 GiB free on the root volume also mounted for /var/ossec. Manager 4.14.11-1 is active. SSH host-key fingerprint remains pinned to the saved value.
- Host sample is 0.93 GiB free. The dedicated Wazuh VM remains the only running VM; no VM was started/stopped and no resource-heavy workload was started.
- Manager DEB signature and all signed member hashes now pass against the published Wazuh key; no package update occurred. Official release notes list 4.14.12 and 5.0.0 after 4.14.11; the installed pair was not upgraded.
- A local migration-role password was rotated after an approved diagnostic error exposed its URL in tool output. The new credential was not printed; only ignored backend/.env was updated. Test and production read-only target guards pass without a database change.
- Narrator remains an owner listening check. Production Collector and event chain remain separately gated. The policy threshold under consideration is global to every alert with rule level at least 5.

### Owner-provided Agent and Manager diagnostics — 2026-12-23

> Public-repository copy: local IP addresses, account names, VM storage paths, and host/certificate fingerprints are represented by placeholders. Substitute locally verified values before running an example command.

- **PASS — runtime/target snapshot:** the owner supplied `DATABASE_TARGET=cyberlab/public`, runtime `cyberlab_app`, loopback `true`, Collector flag `true`, backend health `ok`, and `FRONTEND_RESTARTED=false`. This confirms the stated runtime target/health only; it does not prove alert ingestion.
- **PASS — Windows Agent readiness:** owner-run elevated diagnostic reports service Running, state file present, enrolled key material present, Agent 4.14.11, valid XML, approved scope match, and no recent warning/error lines. The explicit FIM entry is `realtime=yes` for `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`.
- **PASS — Manager daemon presence:** owner-provided `wazuh-control status` shows the standalone Manager daemons needed for collection, remote-agent communication, analysis, database and API are running. `wazuh-clusterd` is not running, as expected for a single Manager.
- **FAIL — event output:** strict pinned SFTP continued to find no `/var/ossec/logs/alerts/alerts.json` about 15 minutes after the single approved marker. Production alerts/incidents/notifications remain zero. No second marker or file mutation was made.
- **NOT RUN — live Manager output settings:** the screenshot did not include alert-file metadata or `jsonout_output` / `log_format` / `log_alert_level`. The read-only pinned-SSH attempt using `sudo -n` returned `sudo: a password is required` before the diagnostic script ran; it made no change. API Manager status remains unavailable to the configured least-privilege account (403), and no privileges were widened.
- **Next exact verification:** in the Ubuntu guest, run the single read-only command below. When the sudo prompt appears, enter only the Ubuntu account password and press Enter; the password will not be echoed. Do not paste the command again at the password prompt.

```bash
sudo /bin/bash -c '/var/ossec/bin/wazuh-control status; echo --- ALERT FILES ---; ls -l /var/ossec/logs/alerts/alerts.json /var/ossec/logs/alerts/alerts.log 2>&1; echo --- ALERT CONFIG ---; grep -nE "jsonout_output|log_format|log_alert_level" /var/ossec/etc/ossec.conf'
```

- **Decision after output:** if JSON alert output is disabled, assess the smallest scoped config correction and restart only `wazuh-manager` after owner approval; if enabled, inspect Manager/Agent logs and FIM timing before requesting another event. The already-approved single marker has been consumed as the event attempt; a second genuine filesystem change needs separate owner approval.

## Owner-provided Manager output and current SFTP discrepancy — 2026-12-23 18:17 UTC

- The guest-root read-only command returned `jsonout_output=yes` and `log_alert_level=3`; both `alerts.json` and `alerts.log` exist. The single approved marker has not yet been identified in either source; no second filesystem change was made.
- The production app's pinned SFTP adapter still observes a missing/empty source, while the guarded DB checkpoint for manager key `cyberlab-wazuh` is healthy at offset/file-size 0. Production alert count is 0. This makes the restricted SFTP view/mount the current diagnostic focus; the Manager JSON writer is enabled.
- Next read-only check: compare the real alert file with the chroot bind-mount path, show mount options, and test read permission as the restricted SFTP user. Do not change systemd mount, ACL, firewall, policy, or service until that evidence has been reviewed and a scoped change is authorized.

Run this **read-only** block once at the Ubuntu guest shell. At the sudo password prompt, type the Ubuntu password and press Enter; do not paste the command at the password prompt. It prints metadata and permissions only, not alert contents or credentials:

```bash
sudo /bin/bash -c 'echo --- SFTP ID ---; id cyberlab-wazuh-sftp; echo --- SOURCE AND CHROOT METADATA ---; stat -Lc "dev=%d inode=%i mode=%a owner=%U group=%G size=%s path=%n" /var/ossec/logs/alerts /var/ossec/logs/alerts/alerts.json /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts/alerts.json 2>&1; echo --- MOUNT ---; findmnt -T /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts -o TARGET,SOURCE,FSTYPE,OPTIONS; echo --- MOUNTPOINT ---; mountpoint -q /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts; printf "mountpoint_exit=%s\\n" "$?"; echo --- SFTP USER PERMISSION ---; runuser -u cyberlab-wazuh-sftp -- test -x /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts; printf "directory_traverse_exit=%s\\n" "$?"; runuser -u cyberlab-wazuh-sftp -- test -r /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts/alerts.json; printf "alert_file_read_exit=%s\\n" "$?"; echo --- APPROVED MARKER MATCH ---; if grep -Fq -- "cyberlab-live-fim-acceptance-20261223.txt" /var/ossec/logs/alerts/alerts.json; then echo approved_marker_in_manager_json=yes; else echo approved_marker_in_manager_json=no; fi'
```

Interpretation: mountpoint exit `0` means the expected bind mount is present; source and chroot file device/inode should match for a bind view; permission-test exit `0` means the restricted SFTP identity can traverse/read. The final check reports only whether the approved marker filename appears in the JSON and prints no alert payload. A non-zero result is diagnostic evidence only; do not repair live state until reviewed and separately scoped. The production cursor is at `sftp-v3:source-not-created`, offset/file-size zero, while the root view reports an existing 2.64 MB file. Restoring visibility could make the live Collector read historical lines from byte zero; do not expose the mount until that catch-up and database-write scope are reviewed and approved.

## SFTP mount ordering diagnosis — 2026-12-23 19:00 UTC

- **PASS — Manager output:** owner-provided read-only output confirms the standalone Manager daemons are active, `jsonout_output=yes`, `log_alert_level=3`, and both guest-root alert files exist. The file sizes reported were 2,641,640 bytes for `alerts.json` and 1,338,766 bytes for `alerts.log`. This does not prove the approved marker is present.
- **PASS — pinned read-only mount check:** Manager is active; the expected SFTP mount unit is inactive but enabled; its target is an ordinary directory on the guest root filesystem, not a mounted bind view, and the target has no `alerts.json`.
- **Root cause:** current-boot journal records a systemd ordering cycle between the mount unit and `local-fs.target`. The installed unit has default mount dependencies plus `After=wazuh-manager.service`, which can place the manager-dependent mount on the wrong side of `local-fs.target`.
- Added a guarded repair helper and corrected first-boot template. The helper requires the unit to match the known baseline, Manager to be active and mount inactive; it creates a root-only backup, validates the corrected unit, disables automatic activation, reloads systemd, and does **not** start or expose the mount. Local focused tests (19), Bash syntax, Windows PowerShell parsing, and guest `systemd-analyze verify` on a temporary candidate pass; the temporary directory was removed. The helper has not been applied to the guest.
- **Owner action:** in Windows PowerShell, run the command below. It uses strict pinned SSH and asks for Ubuntu sudo interactively; enter the password only at that prompt. It will not start the mount, restart Manager, change the Collector, or write the database.

```powershell
$projectRoot = (Resolve-Path 'PATH_TO_CYBERLAB').Path
Set-Location $projectRoot
& .\scripts\prepare-wazuh-sftp-mount-ordering.ps1 -ManagerAddress 'VERIFIED_HOST_ONLY_IP' -GuestUser 'GUEST_SSH_USER'
```

Replace the three quoted placeholders with the local repository path and already verified guest values before running.

- **Still gated:** after preparation, do not start/expose the mount while production cursor `sftp-v3:source-not-created` remains at byte zero. The existing 2.64 MB file can be read as history. A bounded, reviewed cursor/backfill step is required before the sole existing marker can be ingested. Genuine event remains **FAIL/not verified**; downstream event assertions remain **NOT RUN**.

## Wazuh host-side source recheck — 2026-12-24 08:15 UTC

- The owner-provided guest console output confirms JSON output is enabled and the Manager's root-view `alerts.json` and `alerts.log` exist. Current host probes show the exact Wazuh VM running and ports 22/1514/1515 reachable.
- The 19:35 UTC checkpoint records the corrected mount-order unit applied, with automatic activation disabled and the bind mount inactive; this supersedes the earlier 19:00 preparation handoff.
- The application's pinned, read-only SFTP reader still reports the source as missing (`file_size=0`, `bytes_returned=0`, `source_missing=true`). The read-only cursor preflight remains blocked; no `--apply`, mount activation, or database write was performed.
- **Next owner-required gate:** the source/chroot mount and restricted-reader permission need the already supplied sudo-only read-only guest check. After that, the owner must approve a bounded skip of the existing alert history and a new genuine event before exposing the file to the enabled production Collector. No alert-backed application assertions can be marked PASS yet.

## Production runtime refresh — 2026-12-24 08:28 UTC

- The production backend/UI were restored on loopback `8000/5173` with the guarded project script. Process-only overrides disable job, inventory, Wazuh Collector and metrics workers; `backend/.env` was unchanged. API health/UI return 200 and OpenAPI has 78 paths.
- Read-only production query confirms `cyberlab/public`, runtime `cyberlab_app`, loopback and revision `20261221_03`. Wazuh alert, linked incident and linked notification counts are 0; checkpoint remains at offset/file-size 0 with `degraded/source_unavailable`, last updated at 06:30 UTC. Current direct SFTP metadata probe succeeds but cannot see the file in the restricted view; because the Collector is process-disabled, this stored error is not refreshed. No migration, cursor or application-row write was made.
- Current Wazuh API read-only inventory reports two active agents. Live event acceptance remains incomplete while the Collector is process-disabled pending cursor/history handling.

## Current owner UAT continuation — 2026-12-24 15:26 UTC

- Production app is available at `http://127.0.0.1:5173`; API health is `http://127.0.0.1:8000/api/v1/health`. The latest unauthenticated health requests returned HTTP 200. Browser assertions were not performed in this turn.
- One approved genuine FIM marker has already produced two production alerts (IDs 145 and 146). Sign in through the normal Admin flow, open **Security alerts**, search for `cyberlab-benign-fim-20261224T092335675Z.txt`, and confirm the two records. Then open **Reports**, export the alert CSV, and confirm it contains the same alert IDs. Do not create another marker or alter the retained file.
- Read-only DB verification found one disabled policy, zero incidents and zero notifications. Do not enable the global minimum-level policy: it cannot target a single agent/rule and could create incidents for unrelated alerts. No incident or notification should be created manually or by direct SQL as a substitute for this acceptance evidence.
- Narrator speech and app-mediated VM lifecycle remain NOT RUN. The Wazuh Manager VM is currently stopped. One host sample found 3.35 GiB available, below the active 4 GiB guest-start gate; no VM start was attempted. When the owner has restored at least 4 GiB available and the approved exact VM is ready, report that fact before the guest check continues. Do not start or change any other VM.
- Current checkpoint: no source gap; the initial history was intentionally skipped. Collector is configured enabled, but it is degraded while the Manager guest is unavailable. No migration or production history import is needed or authorized.

## Current owner UAT continuation — 2026-12-24 15:45 UTC

- **PASS — Manager and host Agent:** pinned SSH and CA-verified Manager API identify Manager 4.14.11 and two active agents. The dedicated Wazuh guest is running.
- **PASS — Collector safely paused:** the guarded production helper verified `cyberlab/public` / `cyberlab_app` / loopback, set only the local ignored Collector flag to false, restarted only the tracked backend, and confirmed health. The frontend was not restarted.
- **PASS — existing production data:** read-only query shows 305 security alerts, no incidents or notifications, and the existing EOF cursor at 19,178,701 bytes with `initial_history_skipped=true` and no gap. Do not apply another cursor baseline.
- **OWNER ACTION — restart the already-approved read-only source mount:** after guest restart the unit is disabled/inactive. In a regular host PowerShell, use the exact `ssh.exe` command below; SSH uses the pinned host key, and Ubuntu will prompt locally for sudo. Expected output is `ActiveState=active`, followed by `findmnt` options containing `ro`. This starts only the existing bind mount and verifies it; it does not start the Collector or change the source file.

```powershell
$key = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
ssh.exe -i $key -o IdentitiesOnly=yes -o "UserKnownHostsFile=$knownHosts" -o HostKeyAlias=cyberlab-wazuh -o StrictHostKeyChecking=yes -tt <GUEST_SSH_USER>@<WAZUH_MANAGER_HOST_ONLY_IP> "sudo /bin/systemctl start 'var-lib-cyberlab\x2dwazuh\x2dsftp-var-ossec-logs-alerts.mount' && sudo /bin/systemctl show 'var-lib-cyberlab\x2dwazuh\x2dsftp-var-ossec-logs-alerts.mount' -p ActiveState -p UnitFileState --no-pager && sudo /usr/bin/findmnt -no TARGET,SOURCE,FSTYPE,OPTIONS --target /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts"
```

- Once the output is available, the next steps are a read-only SFTP/source-generation and existing-cursor comparison, then a guarded Collector restart. Do not use `--apply` again; the verified EOF baseline and live alert rows already exist. Do not enable the global incident policy or create a second marker as a substitute for a scoped policy.
- **NOT RUN:** authenticated Dashboard/CSV, Narrator speech, app-mediated VM lifecycle, and incident/notification effects. M07–M14 remains **NOT READY**.

## Wazuh guest recovery recheck — 2026-12-24 15:55 UTC

- Read-only VMware inventory briefly showed no running guests after host SSH timed out. The verified dedicated Wazuh guest was restarted; pinned SSH and Manager API now pass with two active agents. The guest Manager service is active.
- Collector remains disabled and the production cursor/data snapshot is unchanged. The mount is still `inactive`/`disabled`; the guest start does not activate it automatically.
- The sudo mount command above is still the only owner action needed before source/cursor comparison. Send its output when complete; do not run `wazuh_cursor.py --apply` again.

## Existing cursor and Collector recheck — 2026-12-24 16:05 UTC

- Owner output confirms the existing mount is active and `ro`. Read-only source/cursor verification passed: matching source generation, matching offset, no gap. The initialization `--apply` was not repeated.
- The guarded Collector restart passed and advanced the cursor from its verified baseline. Current production count is 347 alerts, zero incidents, zero notifications, with no enabled policies. Existing genuine FIM alert records remain the browser-review target.
- **Source integrity note:** 3,835 bytes remain after the last complete record without a newline; they do not parse as a full JSON object. The source file remains unchanged and the Collector cursor is not advanced over the tail. Do not create another marker until this is resolved.
- **OWNER ACTION — authenticated Browser UAT:** sign in through `http://127.0.0.1:5173/login` using the normal Admin account, then tell me when the header shows Admin. Next we will inspect Security alerts for the existing FIM marker and export the alert CSV. Do not send a password in chat.
- No policy was enabled because its current scope is global; incident/notification acceptance remains NOT RUN. Narrator and app-mediated lifecycle remain NOT RUN; M07–M14 is **NOT READY**.

## Owner diagnostic result — 2026-12-24 16:27 UTC

The production Browser check is complete for existing real data. The existing real FIM event is visible; the filtered CSV endpoint returned two medium rows and wrote a successful audit entry. Notifications and Incidents are currently empty because the level-5 policy remains disabled. The Admin browser session was signed out.

The Windows Agent appears `disconnected` in the Manager API/UI although `WazuhSvc` is Running. The owner has run the read-only diagnostic from **PowerShell Run as Administrator**; its redacted result is recorded in `LIVE-INTEGRATION-RESULTS.md` and stored in ignored `logs/uat/wazuh-agent-diagnostic-latest.txt`:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <LOCAL_PROJECT_ROOT>\logs\uat\diagnose-wazuh-agent-elevated.ps1
```

This command is retained as a repeatable reference; replace `<LOCAL_PROJECT_ROOT>` with the local project root before running it again. The diagnostic found TCP/1514 timeouts and repeated duplicate host-only IP enrollment rejections, followed by a server-reply warning. It did not restart the service, alter Agent configuration, or create a FIM marker. The source’s remaining 3,835 bytes are still not newline-terminated/complete JSON; no source/cursor repair has been made. Do not create another marker or enable the global policy until these facts are reviewed.

## Manager-side Agent conflict check — 2026-12-24 16:27 UTC

The owner-run Windows diagnostic is complete. Recent redacted logs report TCP/1514 timeouts and repeated duplicate-IP enrollment failures for the host-only Agent, followed by a server-reply warning. This does not yet prove which Manager record owns the conflicting address.

An unattended pinned-SSH read-only check with `sudo -n` was blocked because no sudo authorization was cached. It made no changes and sent no password. The following interactive owner check is still required.

Run this read-only check in Windows PowerShell after replacing the two uppercase placeholders with the already verified SSH user and host-only Manager address. SSH host-key verification is strict; Ubuntu prompts for sudo locally. It prints the Manager's agent inventory and only matching duplicate-IP log lines, never client keys:

```powershell
$key = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
$guestUser = '<GUEST_SSH_USER>'
$managerAddress = '<WAZUH_MANAGER_HOST_ONLY_IP>'
ssh.exe -o ConnectTimeout=8 -i $key -o IdentitiesOnly=yes -o "UserKnownHostsFile=$knownHosts" -o HostKeyAlias=cyberlab-wazuh -o StrictHostKeyChecking=yes -tt "$guestUser@$managerAddress" "sudo /var/ossec/bin/agent_control -l; sudo /usr/bin/tail -n 300 /var/ossec/logs/ossec.log | /usr/bin/grep -E 'Duplicate IP|Unable to add agent' | /usr/bin/tail -n 12"
```

Send only that output. Do not delete the Manager record, clear Windows `client.keys`, alter UFW, or force re-enrollment. We will identify the exact conflict and then use the already approved Agent deployment scope for a targeted correction if needed.

## Manager inventory result — 2026-12-24 16:43 UTC

The read-only command completed over pinned SSH. It listed exactly two records: the local Manager and one disconnected Windows Agent at the same host-only address that appears in the enrollment warning. The filtered log explicitly says the Manager will not remove the existing Windows registration because the force option is disabled. The conflicting record is therefore the existing Windows registration itself; no other duplicate record appeared. Machine-specific identifier and address are omitted from this tracked report.

No removal or re-enrollment was attempted. Wazuh 4.14 troubleshooting lists removal or an eligible Manager force policy as replacement paths; CyberLab deliberately keeps force disabled. Do not use either path without a new explicit scope decision. The project has not read or printed the key material.

The local diagnostic wrapper output was then found to be stale and partly unusable: the nested diagnostic piped an object through `Format-List`, so the redirected file began with PowerShell format records. That defect is fixed in source and the focused regression passes. The existing ignored output file predates the fix. To refresh read-only status, run this on the host in an elevated PowerShell (it overwrites only the ignored diagnostic report, not Agent config or service):

```powershell
Set-Location '<LOCAL_PROJECT_ROOT>'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\logs\uat\diagnose-wazuh-agent-elevated.ps1
```

Expected output begins with `DIAGNOSTIC_SAVED=PASS`; inspect the generated text only for service status, state-file presence, key-file length, config hash/scope and redacted log summary. Do not copy any key contents or credential into chat. This refresh is evidence collection only; it does not repair or restart the Agent.

## Đối chiếu Agent key chỉ đọc

Các probe host mới nhất xác nhận TCP/1514, 1515 và cổng API Manager có thể truy cập qua VMnet1; kiểm tra route-source cũng PASS. Service đang Running nhưng Manager vẫn báo Agent disconnected. Để phân biệt key client local cũ với lỗi transport mà không hiển thị hoặc chuyển nội dung key, chạy bước dưới trong cùng PowerShell elevated sau khi làm mới diagnostic ở trên. Thay placeholder chữ hoa bằng thông số SSH đã pin và ID/name từ inventory Manager do owner cung cấp:

```powershell
$managerAddress = '<WAZUH_MANAGER_HOST_ONLY_IP>'
$managerSshUser = '<GUEST_SSH_USER>'
$managerAgentId = '<REGISTERED_AGENT_ID>'
$agentName = '<WINDOWS_AGENT_NAME>'
& .\scripts\verify-wazuh-agent-key-match.ps1 `
  -ManagerAddress $managerAddress `
  -ManagerSshUser $managerSshUser `
  -ManagerAgentId $managerAgentId `
  -AgentName $agentName
```

Helper cần quyền Administrator để đọc file key local và hỏi sudo Ubuntu qua SSH identity đã pin nghiêm ngặt. Helper tạo challenge ngẫu nhiên mới rồi so sánh HMAC trong bộ nhớ. Kết quả so sánh là `KEY_MATCH=PASS` hoặc `KEY_MATCH=FAIL`; local preflight có thể trả `KEY_MATCH=BLOCKED`. Helper không in key, hash key, challenge hay proof và không đổi file, registration, service hoặc cấu hình. Nếu lệnh dừng vì SSH/sudo/Python error, gửi riêng loại lỗi hoặc dòng lỗi an toàn, không gửi key hay mật khẩu. Không xóa key hoặc bật Manager force.

Sau lỗi quoting từ phiên bản lệnh trước, helper hiện base64-transport Python source qua SSH. Diagnostic elevated cũng trả thêm `AgentStateStatus` theo allowlist, không in toàn bộ `wazuh-agent.state`. Khi chạy lại, gửi riêng `KEY_MATCH=...` và `AgentStateStatus=...` hoặc loại lỗi an toàn; không gửi mật khẩu, khóa hay nội dung log thô.

## Trạng thái Browser UAT mới nhất — 2026-12-24 17:24 UTC

Môi trường cô lập hiện được khởi động lại tại `http://127.0.0.1:5177/`; API health là `http://127.0.0.1:8014/api/v1/health`. Guard đọc-only đã xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, Collector/jobs/metrics tắt và runtime không-superuser. Cả hai listener chỉ bind loopback và trả HTTP 200. Công cụ điều khiển không kích hoạt được cửa sổ Chrome sau một lần refresh/retry; chưa đăng nhập hoặc thực hiện thao tác UAT mới trong trình duyệt. Các PASS UAT cũ vẫn giữ nguyên; Narrator và VM lifecycle qua UI còn NOT RUN.

## Read-only continuation — 2026-12-24 18:19 UTC

- Production and isolated UAT health/UI GETs returned HTTP 200. No login, form submission, or UAT mutation was performed. Existing dated role/interaction UAT results remain unchanged.
- `vmrun list` shows the exact `CyberLab-Wazuh` VM already running; no power action occurred. Strict pinned SSH confirmed Manager active and `findmnt` reported the alerts bind path `ro`; the guest still has NAT as its default route.
- Production read-only query confirms 347 alerts, 0 incidents, 0 notifications, 0 enabled policies; cursor is healthy at EOF 19,222,528 with no pending bytes and the pinned SFTP read found no additional bytes.
- Agent 001 remains disconnected. Do not reuse the previous one-event production approval for another marker or enable the global policy. The current process is not Administrator, so the owner-only HMAC check/any identity recovery remains open.
- Current Chrome activation failed twice after refreshing the returned window handle. No Browser UAT assertions ran. Narrator and app-mediated lifecycle remain NOT RUN; M07–M14 is **NOT READY**.

## Thời điểm policy và alert — 2026-12-24 18:31 UTC

Audit production chỉ đọc xác nhận policy 1 (`min_rule_level=5`, `auto_incident=true`) bị tắt lúc 2026-12-23 17:28:15 UTC. Alert endpoint thật 145 (rule 554, level 5) phát sinh và được tiếp nhận ngày hôm sau lúc 09:23:34.963 / 09:23:37.103759 UTC. Không có incident tự động liên kết. Vì vậy trang incident/notification trống phù hợp với trạng thái policy tại lúc tiếp nhận; đây chưa phải bằng chứng đạt chuỗi sự kiện downstream. Không bật lại policy toàn cục hoặc tạo marker production khác nếu chưa có phê duyệt mới. Agent 001 vẫn mất kết nối và M07–M14 vẫn NOT READY.

## Kiểm tra lại đường truyền Agent

Kiểm tra TCP qua host-only: port 1515 PASS, port 1514 FAIL. `WazuhSvc` chạy và cấu hình Agent hợp lệ; log gần nhất có lỗi enrollment do IP trùng và không kết nối được server. Guest read-only cho thấy Manager active, process `wazuh-remoted` và listener 1514, nhưng probe loopback thất bại. Chẩn đoán sudo cần mật khẩu; chưa có thay đổi dịch vụ hay cấu hình. **CHƯA NGHIỆM THU:** heartbeat Agent và event chain mới vẫn chưa được xác minh.

## Browser UAT runner check

`frontend/package.json` chỉ dùng Node built-in `node --test`; không có Playwright/Cypress/Selenium hoặc browser test runner đã cài. CUA Chrome activation thất bại ở lần thử trước, nên lượt này không có browser assertions mới. Không cài dependency. UAT server vẫn chạy, nhưng các assertion mới chỉ được đánh dấu đạt sau khi trình duyệt tương tác thực sự xác minh chúng.

## Verifier HMAC và kết quả live — 2026-12-24 23:38 UTC

Owner-run helper trước sửa trả `KEY_MATCH=BLOCKED reason=manager_key_read`. Lỗi thực tế là sai vị trí argv: Base64 source bị đọc như nonce và verifier dừng trước khi đọc key file. Helper đã sửa; regression test vị trí đối số **PASS**. Owner chạy lại và nhận **`KEY_MATCH=PASS`**, xác nhận key khớp. Agent vẫn disconnected do lỗi transport TCP/1514; không gửi key/mật khẩu.

## Continuation — 2026-12-24 23:46 UTC

- Owner reran the corrected HMAC verifier and confirmed `KEY_MATCH=PASS`; the Agent identity matches Manager ID/name/key. No key or registration was changed.
- Collector-role `GET /manager/status` returns HTTP 403, so no additional API permissions were granted. Read-only Manager daemon/UFW/log diagnosis still requires interactive guest sudo.
- UAT UI/API remain available on loopback at `http://127.0.0.1:5177/` and `http://127.0.0.1:8014/api/v1/health`. The current browser tab is at `/login`; no new authenticated assertion ran in this continuation. Owner sign-in is needed to resume Browser UAT.
- The latest verified Agent transport remains disconnected with host TCP/1514 failing and TCP/1515 reachable. Do not interpret HMAC match as a heartbeat. No new production FIM event or policy change was made.
- One host resource snapshot showed 5.69 GiB available RAM, 32% CPU load and 111.44 GiB free on D:. `CyberLab-Wazuh` was already running; no power operation occurred. M07–M14 remains **NOT READY**.

## Agent transport read-only snapshot — 2026-12-24 23:51 UTC

- Windows Agent service is Running; host-only TCP/1514 fails while TCP/1515 succeeds. Pinned guest SSH reports Manager service active.
- Listener output shows TCP/1514 Recv-Q 129 / Send-Q 128; filtered established/SYN-RECV counts are zero and the remoted process exists. This is a diagnostic clue, not a proven cause.
- A guest-sudo read-only snapshot of systemd, listener and filtered Manager log is pending. No operational state was modified.

## Production cursor preflight — 2026-12-24 23:55 UTC

- Read-only preflight confirms production target `cyberlab/public`, role `cyberlab_app`, loopback, and counts 347 alerts / 0 incidents / 0 notifications / 0 enabled policies.
- Cursor is healthy, generation-matched, history-skipped and aligned at EOF `19,222,528`; no gap/pending data, and pinned SFTP returns zero new bytes. No database, source, or cursor mutation occurred.

## Interactive UAT browser evidence — 2026-12-25 01:56 UTC

- UAT launcher guard verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, and non-superuser runtime. Collector/job workers remained disabled.
- Admin sign-in loaded Dashboard. Notification Center displayed a live connection and one unread Medium notification; closing the panel did not mark it read.
- Browser downloaded local `cyberlab-alerts.csv`; the UAT Audit page recorded a successful `report.export` with 2,408 rows. Treat this only as isolated UAT evidence, not a genuine production event.

## Wazuh transport continuation — 2026-12-25 02:29 UTC

- Owner-run guarded VM start succeeded for `CyberLab-Wazuh`; three start-gate RAM samples were 5.30/5.27/5.28 GiB. This is infrastructure readiness only, not an Agent or event acceptance result.
- Strict pinned SSH and read-only Manager API checks confirm Manager `active`, Agent 001 disconnected, and Manager 1514 queue `129/128`; Windows `WazuhSvc` is running with a `SYN_SENT` socket. `/var/ossec/logs/ossec.log` is root-only and requires interactive sudo for the next read-only diagnosis. No restart or configuration change occurred.
- A fresh database-read-only check confirms the production cursor is still healthy at EOF `19,222,528` with zero bytes after it; counts remain `347/0/0/0` for alerts/incidents/notifications/enabled policies. The genuine post-cursor event and downstream effects remain NOT RUN.

## Kiểm tra lại guarded guest-start — 2026-12-25 04:14 UTC

- **BLOCKED:** owner chạy helper khởi động đúng VM trong PowerShell Administrator. Script dừng với `Available RAM fell below the 4 GiB guest-start gate`; output không cung cấp giá trị các mẫu RAM.
- Không khởi động VM, thao tác Manager/Agent, ghi DB/cursor/policy production, ghi source file hoặc đổi network/firewall. Không thử lại liên tục; chỉ tiếp tục guest sau khi một lần guarded run vượt gate hiện hành.
- **PASS — UAT cô lập đã ghi nhận vẫn hợp lệ:** Dashboard Admin, Notification Center và CSV export đã được kiểm tra trong `cyberlab_test`. Lần chạy gate này không tạo bằng chứng event production.

## Xác minh chỉ đọc guest và runtime — 2026-12-25 04:25 UTC

- **PASS — guest hiện sẵn sàng cho đọc:** VMware hiện báo đúng `CyberLab-Wazuh` đang chạy; pinned SSH hoạt động. Ubuntu 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM tổng/3.1 GiB available; volume root 54 GiB/44 GiB available. NIC NAT vẫn cung cấp default route.
- **PASS — Manager package/service:** Wazuh Manager 4.14.11-1 active. **FAIL — Agent transport:** API báo `cyberlab-windows-host` disconnected; TCP/1514 queue `129/128`.
- **PASS — production cursor chỉ đọc:** 347 alerts, 0 incidents/notifications/enabled policies; cursor healthy/no-gap ở EOF `19,222,528`, source có 0 byte mới.
- **PASS — loopback runtime:** production API/UI và UAT API/UI trả HTTP 200. UAT guard xác minh database `cyberlab_test`, schema hiện hành, revision `20261221_03`, runtime non-superuser; Collector/job workers tắt. Production background Collector, VM job worker, inventory sync và metrics worker được ép tắt khi khởi động.
- Chưa có thao tác ghi database production, nguồn Wazuh, firewall, route hay VM trong lượt này. Chưa lặp Browser UAT PASS; Narrator, event chain production và VM lifecycle qua ứng dụng còn thiếu.

## Owner-run transport diagnostics — 2026-12-25 04:31 UTC

- **PASS — read-only Manager status:** Wazuh Manager and expected standalone daemons are running; `journalctl -p warning..alert` returned no entries. Listener TCP/1514 remains host-only but its queue is `129/128`; TCP/1515 is active.
- **FAIL — Agent connection:** Manager `authd` repeatedly reports that enrollment from the host-only IP duplicates Agent 001 and refuses to remove/replace the existing registration because force is disabled. The Windows elevated diagnostic reports Agent service Running, state disconnected, XML/scope PASS and previous HMAC key comparison PASS. Windows Agent log records duplicate-IP and 1514 timeout errors.
- This confirms repeated auto-enrollment rejection and the transport failure, but not the cause of the full TCP accept queue. No service restart, enrollment/key/registration change, firewall change, policy/event, or database/source/cursor write occurred.
- **Next verification:** capture process/thread state and a narrow, allowlisted read of only `<remote>` connection settings and kernel socket limits. Do not paste configuration files or keys. Keep the Agent registration unchanged; do not enable force or delete/re-enroll Agent 001.
## Collector generation-gap guard and UAT tab recheck — 2026-12-25 09:13 UTC

- The isolated UAT browser tab at 127.0.0.1:5177/login showed the sign-in form when inspected. No credentials were entered, and no authenticated assertions or data changes ran in this continuation. Existing dated UAT PASS results were not repeated or downgraded.
- Production Collector review found that its prior generation-rotation path persisted 7,989 authentic records from a new source generation. The database total was 8,336 (347 rows associated with the prior generation); new-generation records had no syscheck event in the inspected aggregate. This is an unintended historical import, not synthetic evidence. No production rows were removed or rewritten.
- The production cursor is gap-marked at the previous generation/offset 7,493,750; current inspected source size was 7,500,416. The guarded cursor utility refused its apply preflight because production state is non-empty. No apply/reset/rebaseline was attempted.
- Local Collector correction now blocks reads after a persisted gap, records rotation without advancing the old cursor, and rejects gap batches. Isolated PostgreSQL regression: 18 passed, 22 deselected; Ruff and git diff --check passed. The production process was controlled-restarted under the already authorized local runtime workflow; no schema or data cleanup occurred. Subsequent state snapshots showed no additional ingestion.
- Current owner actions still needed for acceptance: sign into the isolated UAT page using the UAT account if further Browser UAT is desired; approve a precise, non-destructive cursor recovery plan before any production checkpoint write; separately approve one new benign event/policy scope after Agent heartbeat and source-tail checks; select an exact VM and lifecycle action for app-mediated acceptance. No owner acceptance is inferred.
## Collector paused; cursor recovery preflight — 2026-12-25 09:25 UTC

- The tracked disable helper passed the production DB/loopback guard, set the local ignored Collector flag false and restarted only the tracked backend. API health remained HTTP 200; the UI process was not restarted.
- The read-only gap-rebaseline preflight passed twice with stable metadata within each run. Latest snapshot: 8,336 alerts and 2 quarantine rows preserved; source EOF 7,512,427. An earlier run saw 7,505,012, so the file is still changing over time.
- No apply, cursor edit, alert deletion, history import, policy/event write, migration, guest service change, VM action or network change occurred. Before an apply, create/verify a fresh restricted backup, get owner approval for the exact metadata-only checkpoint update, and repeat preflight under lock.
- UAT browser remains at the isolated sign-in page unless the owner completes sign-in; no authenticated assertion was run here.


## UAT and Wazuh revalidation — 2026-12-25 09:37 UTC

- **PASS — UAT sign-in/render:** owner signed into `http://127.0.0.1:5177/dashboard`. Accessibility tree shows the Overview Dashboard, notification control and five discovered VM records / five linked assets. The dashboard is backed by the guarded UAT schema, not production; no action or write was made during this inspection.
- **PASS — database guard:** read-only checks confirm `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback and distinct non-superuser runtime/migration roles. Runtime table reads succeed; `alembic_version` was checked only with the migration role.
- **PASS — live Agent heartbeat:** Wazuh Manager API reports Agent 001 `cyberlab-windows-host` active. No key, enrollment, service or configuration was changed.
- Production Collector remains disabled. A backup is verified and the gap-rebaseline read-only preflight is READY, but the checkpoint-only write remains pending explicit owner approval. Do not enable the Collector or create another production FIM marker until that gate and a separate event scope are approved.
- Narrator speech and app-mediated lifecycle remain NOT RUN; no owner acceptance is inferred.


## Production VM inventory read-only verification — 2026-12-25 09:45 UTC

- **PASS — inventory/link integrity:** target-guarded read-only production query confirmed five current VMs and five explicit VM-asset links; state totals are one running, three stopped and one suspended, all non-stale.
- No VM lifecycle operation occurred. App-mediated lifecycle acceptance still awaits an owner-selected VM/action and the required resource gate. The current UAT Dashboard host reading is 2.6 GB available, below the 4 GiB gate; it is one sample, not a stable multi-sample pass.

## UAT notification center — 2026-12-25 09:49 UTC

- **PASS — isolated UI:** Admin session at `http://127.0.0.1:5177/dashboard` opened and closed the Notifications panel. It showed live updates connected and one existing UAT notification. No notification was marked read; no production data was touched.
- **NOT RUN — Narrator speech:** no targetable Narrator window was available to automation; no unrelated browser input was sent. Owner can verify speech manually with Windows Narrator on the UAT dashboard, listening for the page heading, Notifications button and notification panel controls. Record whether each name/state is spoken; do not use the accessibility tree as speech evidence.

## Latest UAT/live gate status — 2026-12-25 11:14 UTC

- **PASS — isolated responsive/keyboard evidence:** the UAT Dashboard at `http://127.0.0.1:5177/dashboard` was checked at 390×844 with no horizontal overflow. Notifications opened and Escape closed the panel, restoring focus to its trigger; unread state remained unchanged.
- **Owner-run Narrator assertion remains open:** on the UAT Dashboard, start Windows Narrator, navigate by Tab to the page heading/Notifications button, open the notification panel, and listen for the panel heading and controls. Record what Narrator actually speaks; do not infer speech from the browser accessibility tree.
- **Live lifecycle gate remains open:** no exact non-vulnerable VM and action was selected. The active goal requires at least 4 GiB available across three stable host samples before any new guest start; the last available snapshot was one sample at 2.58 GiB. No VM power action was taken.
- **Live environment snapshot:** production head `20261221_03`, 8,967 alerts / 1 incident / 1 notification / 0 enabled policies; Agent 001 active; cursor healthy/no-gap at EOF `8,150,949`, no pending bytes. No production mutation was made in this revalidation.

## Latest live/browser gate refresh — 2026-12-25 11:35 UTC

- **PASS — live read-only checks:** production target `cyberlab/public`, runtime `cyberlab_app`, loopback; 8,991 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor is healthy/no-gap/history-skipped at EOF `8,173,112`, with no pending bytes. CA-verified Manager API reports Windows Agent 001 active at `11:34:59Z`.
- Owner-provided console screenshot shows Manager active after restart and UFW inbound default deny with host-only scoped rules. A separate pinned SSH read confirms port 1515 listens on all IPv4 interfaces while its UFW ingress rule is scoped to host-only; no network or firewall change was made.
- Production/UAT APIs and UI roots return HTTP 200. The latest Chrome automation attempt could not activate its window and sent no input.
- **Owner actions remain:** use Narrator on the isolated UAT Dashboard and record the spoken heading/button/panel labels; select one non-vulnerable VM and a specific app-mediated lifecycle action. The active goal requires three stable host readings at or above 4 GiB before starting any guest. Do not infer owner acceptance from these operational checks.

## Alert classification follow-up — 2026-12-25 11:42 UTC

- **PASS — production read-only:** guarded metadata query confirms the 12 alerts in the reviewed window are Manager status rules `5501/5502/5715`, all `syscheck=false`; raw payloads and descriptions were not selected. Current cursor is healthy at EOF `8,175,928`, with no pending/source-tail bytes.
- This does not create a new FIM assertion. Existing genuine event-chain evidence remains the only event-specific production evidence; Narrator, selected lifecycle job and owner acceptance remain open.

## Browser UAT continuation interrupted — 2026-12-25 17:49 UTC

- **PASS — isolated UAT availability/target:** loopback listeners on 5177/8014 and HTTP 200 for UI root/API health. A separate read-only guard confirmed configured test database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback DB server and a non-superuser migration role distinct from the runtime URL role. This does not establish a current browser login.
- Computer Use opened a new Chrome tab but was stopped by physical Escape before navigating to `http://127.0.0.1:5177`. No login, test assertion, form submission, or application/database write occurred. This is not evidence that the UAT session is currently open.
- Existing Browser UAT PASS evidence remains valid as dated evidence; no checks were repeated. Actual Narrator speech and a specific owner-selected safe VM/action remain outstanding. Before starting any guest, obtain three stable host samples with at least 4 GiB available, as required by the active goal.
- The Manager `<ciphers>` setting also remains NOT VERIFIED. The owner can run the read-only pinned-SSH command documented above and share only the returned `<ciphers>` line; no credential should be sent.

## Host resource and VM inventory check — 2026-12-25 17:56 UTC

- **PASS — read-only host resources:** three samples 5 seconds apart report `1.26 / 1.21 / 1.18 GiB` available RAM; CPU load is `42 / 50 / 68%`; D: has `110.9 GiB` free.
- **PASS — read-only VM state:** VMware lists only the already-running `CyberLab-Wazuh`; VirtualBox lists no running guests. No start/stop/suspend/resume command or lifecycle job was issued.
- **NOT MET — current-goal start gate:** all samples are below 4 GiB. An exact owner-selected safe VM/action is still needed; do not start a guest until a later three-sample set meets the gate.
- UAT UI/API remain healthy and target-guarded as recorded above. Narrator speech and owner acceptance remain open.

## Production/Wazuh read-only refresh — 2026-12-25 18:00 UTC

- **PASS — production guard:** `cyberlab/public`, revision `20261221_03`, loopback DB, migration role non-superuser. Production UI/API ports 5173/8000 are loopback-bound and returned HTTP 200.
- **PASS — Wazuh/Agent:** CA-verified API reports two active agents; Windows Agent 001 is active, last seen at 17:59:31 UTC, version 4.14.11.
- **PASS — cursor:** production has 9,013 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor remains healthy/no-gap/history-skipped at EOF `8,193,660`, pending 0; SFTP has no new bytes.
- Read-only only. No new event, cursor/policy/data write, service/config change or VM action. Existing event-chain evidence was retained without another marker.

## App availability and resource recheck — 2026-12-25 18:04 UTC

- **PASS — read-only availability:** production and isolated UAT UI roots/API health returned HTTP 200 on loopback.
- **NOT MET — live lifecycle:** host samples were 0.88/1.02/1.02 GiB available; VMware lists the already-running Wazuh guest, VirtualBox none. No lifecycle job or power command was issued. Do not repeat sampling until an external resource-state change.
- Existing browser PASS evidence remains dated evidence; this HTTP check is not a new Browser UAT assertion. Narrator speech and owner acceptance remain open.

## Owner-run Narrator check — 2026-12-25 18:10 UTC

- **PASS — owner-reported:** owner says Narrator spoke a label and focus returned to the Notifications control after Escape on the UAT Dashboard.
- **NOT VERIFIED:** exact spoken strings for the page heading, Notifications button, panel title and live-update status were not included yet. This does not establish those individual accessible-name assertions.
- No production data, VM state or app data was changed. Owner acceptance remains pending.

## Manager cipher read-only check — 2026-12-25 18:12 UTC

- Pinned SSH identity and host-key checks succeeded, but the ordinary `hungpham` guest account received `Permission denied` reading `/var/ossec/etc/ossec.conf` without sudo.
- **NOT VERIFIED:** the `<ciphers>` value remains unobserved. Only an interactive sudo read can complete this; no file permissions or Wazuh settings were changed.

## Production event-chain update — 2027-01-02 21:36 +07

- **PASS:** the read-only Wazuh mount/cursor recovery, Collector restore, one genuine FIM alert (#9095), auto Incident #3, Admin notification, audit, Dashboard and filtered CSV are verified in `E-PROD-FIM-CHAIN-2027-01-02.md`.
- The temporary policy used for this approved single event is disabled. The Collector remains enabled.
- **Still open for owner acceptance:** Kali-to-target isolation and genuine Simulation evidence are unverified; exact Narrator speech strings are not recorded. M03–M06 remain accepted. M07–M14 is not owner-accepted, and M15 is not started.
