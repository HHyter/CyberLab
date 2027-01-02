# Current blockers and exact closure steps

## Current state refresh — 2026-12-23 16:00 UTC

- **PASS — Manager guest:** exact approved `dedicated Wazuh VM` VM is running; strict pinned SSH succeeds; Ubuntu 24.04 amd64 and Manager service active.
- **PASS — Windows Agent:** CA-verified Manager API reports two agents and `<registered-windows-agent>=active`; owner wrapper reports Agent 4.14.11-1 Running/connected with the approved FIM-only scope. No FIM event was created.
- **PARTIAL — guest isolation:** host-only service ports are reachable, NAT-address probes from Windows are blocked, but guest default route still uses NAT and effective UFW rules could not be read without interactive sudo. Do not claim egress isolation.
- **PASS — source preflight:** pinned SFTP metadata shows `alerts.json` absent and zero payload; Collector remains disabled.
- **PASS — loopback apps:** production `5173/8000` and isolated UAT `5175/8012` return HTTP 200. Production Collector remains disabled; no production DB/event mutation occurred.
- **OPEN:** the genuine production event/Collector requires its separate explicit approval; Narrator speech and app-mediated VM lifecycle remain NOT RUN. Owner acceptance remains pending.
- Owner directed skipping RAM measurement. No further RAM check was used as a gate.

## Wazuh and browser gate refresh — 2026-12-23 10:07 UTC

- **PASS:** owner-run elevated Agent wrapper reports Agent 4.14.11-1, WazuhSvc Running/Automatic and `connected`; fresh CA-verified read-only API reports `<registered-windows-agent>=active` (2 agents total).
- **PASS — scope:** FIM only under the approved test directory; Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. No test file/event was created.
- **BLOCKED — production event:** production Collector remains disabled and production has no checkpoint or policy. Approval is pending before any database write, worker activation/backend restart or genuine FIM event; the proposed level-5 policy would apply globally to all alerts at level 5+.
- **PASS — limited browser smoke:** current-source Admin login/dashboard/logout succeeded against guarded `cyberlab_test`; this does not repeat or replace the earlier role/accessibility assertions. Existing UAT rows are not Wazuh evidence.

## Latest verified state — 2026-12-23 10:07 UTC

The historical matrix below is retained for audit context; use this current gate table for the live state.

| Gate | Current status | Exact prerequisite/procedure |
|---|---|---|
| Wazuh guest/topology | **PASS — VM/Manager running; isolation incomplete** | Pinned read-only checks verify Ubuntu Server 24.04.5, 2 vCPU/4 GiB, Wazuh Manager 4.14.11-1 and API gateway active. One VM is running: `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx`; `VMAuthdService` is Running. Guest default route still uses NAT, so full egress isolation is not claimed. |
| External Windows Agent | **PASS — connected** | Owner-run wrapper confirms Agent 4.14.11-1/WazuhSvc Running and `<registered-windows-agent>` connected; independent read-only Wazuh API reports the same agent `active`. Only FIM path `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test` is enabled; no test event was created. |
| Production Wazuh ingest | **BLOCKED — owner approval and policy** | Collector flag remains false. Production `cyberlab` is at `20261221_03`, has no `local-manager` checkpoint and no security policies. A level-5 auto-incident policy affects every Wazuh alert at level 5+, not only the FIM acceptance file. No production write/event occurred. |
| Browser UAT | **PARTIAL; smoke PASS** | Current-source Admin login/dashboard/logout passed on guarded `cyberlab_test`; owner UAT UI/API `127.0.0.1:5176/8013` return HTTP 200. Earlier role, CSV, keyboard/focus and responsive PASS evidence stands. Narrator spoken output remains NOT RUN. |
| Live VM lifecycle | **NOT RUN** | No real VM power action; requires exact owner-selected test VM and action approval. |
| Release/owner acceptance | **PENDING** | Branch `feature/final-live-integration` remains at `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 59 candidate files (36 tracked, 23 untracked), 0 staged. No commit/push/merge. Re-review exact diff/secret scan and owner acceptance; M07–M14 are not accepted. |

Latest read-only state confirms the Wazuh Agent heartbeat and Manager API status. Production Collector, DB event writes, a global incident policy and a genuine FIM event remain gated. No VM power, host/guest network, production DB, commit, push or Git history change occurred in this checkpoint; only source/tests and project evidence files are modified locally.

## Historical matrix (superseded for guest/Manager facts)

The audit API/UI filter gap and missing notification alert/incident links with exact IDs were repaired; isolated API/RBAC and frontend source checks pass. Remaining blockers require live guest/Wazuh evidence or owner browser, speech, acceptance and Git decisions.

| Gate | Exact reason / attempts | Missing prerequisite | Human action genuinely required | Exact next procedure |
|---|---|---|---|---|
| M01/M07 guest facts | No authenticated guest source was available in this execution. Host-side inventory is not guest evidence. | Owner guest console access and chosen target | Yes — owner login is needed; no password in chat | Run sanitized read-only commands listed in `OWNER-UAT.md`; record OS/resources/routes/listeners; then review compatibility and capacity. |
| M07 Wazuh install/source | `Get-Service` found zero Wazuh services; no verified guest OS/resources or approved package/source. | Supported guest target, repo/signature/network plan, available resources | Yes — exact guest/package deployment and service scope required | Verify current vendor support and local RAM/disk margin; approve an exact lightweight Manager deployment plan before installation. Do not install onto an unverified guest. |
| M08 isolation / event | No guest route/isolation evidence or approved FIM path; no VM was started and no attack/simulation ran. | Proven isolated network plus one bounded benign event plan | Yes — owner selects/approves target and test path | Confirm host-only/NAT isolation in guest and hypervisor; then authorize one benign FIM file event and restore only that test file. |
| M09/M10 live data | No Wazuh source, host trust, read-only credential/path or genuine alert; `cyberlab` has no alert/incident rows. | Manager/source, verified CA or SSH host key, bounded reader and approved write path | Yes — credentials and real source access belong to owner | Provision trust/reader locally; ingest one genuine benign source event; verify cursor/id/hash/timestamps/dedup and incident/audit flow; no fixture rows. |
| M11 live toast | Live notification policy recipient roles were not owner-confirmed; no genuine event/source exists. | Recipient-role decision and M09/M10 live source | Yes — select authorized recipient group and perform real owner UAT | Follow M11 in `OWNER-UAT.md`; record source/commit/client clocks and measure only genuine event-to-toast. |
| M12 browser/accessibility | Incognito UAT on 5174/8011 and disposable `cyberlab_test` schema completed for four roles, sampled RBAC, CSV, notification empty state, simulation metadata, 390 CSS px across 16 routes, duplicate-submit, disable/enable and keyboard traversal. The 282 visible/enabled Tab stops matched DOM order across all 16 routes; menu/notification focus passed. Latest frontend run: 51/51 tests, lint and typecheck PASS. Narrator was enabled but exposed no readable accessibility state; audio recording was rejected before capture because the active model has no audio-input support. No axe/Playwright/Cypress scan is configured. | Actual spoken output needs suitable audio-input or an owner/listener; no keyboard blocker remains | Human action is required only to hear/confirm screen-reader speech; no owner action is required for the already automated checks | For screen reader, on UAT `http://127.0.0.1:5174/users`, open Notifications and record the actual spoken trigger name, connection/empty-state announcements, then Tab/Escape focus return. Do not infer speech from the browser accessibility tree. |
| M13 performance live | 30 PostgreSQL API and 10 notification fixture samples are measured; no live Wazuh timing exists. | Genuine event and client observation | Yes — depends on M07–M11 live gates | Measure source-to-ingest-to-toast with a declared clock basis after live source is approved. Keep existing fixture numbers labeled isolated. |
| M14 owner sign-off | Technical handover is prepared; no owner review/acceptance was given for M07–M14. | Human review of report and pending gates | Yes — acceptance belongs to project owner | Review `HANDOVER.md`; decide each live gate and owner status. No milestone is auto-accepted. |
| Git stage/commit/push | Working tree has uncommitted M07–M14 edits; zero files are staged. The active Git workflow requires a reviewed exact file set and authorization before publication. | Owner-reviewed staged diff/file list and explicit publication authorization | Yes — review/authorization for external Git write | Inspect final status/diff/secret scan/ancestry and approve the exact branch publication action. Until then do not stage, commit or push. |

M03–M06 acceptance remains unchanged. M07–M10 remain unaccepted. No Wazuh, exporter, Prometheus or Grafana service was installed; no VM power state changed; no database downgrade or SQLite import was attempted.
## Live blockers — 2026-12-22 15:27 UTC

| Gate | Status | Evidence and next action |
|---|---|---|
| Current-source four-role Browser UAT | PASS for automated/UI-observed assertions | isolated schema and ports recorded in `BROWSER-UAT.md`; do not repeat passed flows |
| Narrator spoken output | NOT RUN | Computer Use audio capture rejected the attempt because this model does not support audio input; owner must listen and verify actual speech |
| Windows Agent | OWNER ACTION REQUIRED | the prior elevated attempt failed before MSI due CIM route-value parsing; code/test fix is PASS and host-only ports pass. Rerun the exact elevated wrapper in `OWNER-UAT.md`, then verify `WazuhSvc` and Manager heartbeat |
| Production Wazuh event | BLOCKED | Collector disabled; needs explicit one-event production-write approval |
| Real VM lifecycle | NOT RUN | exact selected VM and exact power transition must be named/approved |
| Git checkpoint | REVIEW READY, NOT PUBLISHED | 47 paths, zero staged; requires exact-bundle review/authorization before commit/push |

### Latest live-integration gate status — 2026-12-22 16:54 UTC

- **PASS:** Windows VMnet1 route source resolves with the actual Windows CIM shape; TCP/1514/1515 are reachable on the approved host-only path. The prior attempt passed Manager certificate SHA-256/CA checks and stopped before MSI; `WazuhSvc` remains absent.
- **OWNER ACTION REQUIRED:** rerun the corrected Windows Agent wrapper from elevated PowerShell. No install/heartbeat is claimed until the command reports success and a read-only Manager check confirms the named endpoint connected.
- **NOT RUN/BLOCKED:** production event chain remains unapproved and Collector disabled; live VM lifecycle still requires a named VM/power operation; Narrator speech requires owner listening; Git remains unpublished.

### Windows Agent retry status — 2026-12-22 17:12 UTC

- **PASS:** helper resolves the actual `SelectedSourceAddress` CIM field and matches it to VMnet1; live read-only route/port checks pass (`<WINDOWS_HOST_ONLY_IP>`, TCP/1514 and 1515). `WazuhSvc` remains absent.
- **PASS:** MSI runs without `WAZUH_*` deployment variables; the installer applies and validates the CA-pinned narrow configuration before explicit service start. Targeted regression and PowerShell parser checks pass.
- **OWNER ACTION REQUIRED:** rerun the exact command in `OWNER-UAT.md` from elevated PowerShell. Installation, enrollment and heartbeat have not occurred.
- Production Collector write, selected VM lifecycle, Narrator speech and owner acceptance remain separate open gates.

### Retry prerequisites rechecked — 2026-12-22 17:16 UTC

- The staged public Manager CA still passes the reviewed fingerprint/CA checks, and the staged MSI still passes signature/hash checks. Agent service and install directory remain absent; no install was attempted.
- The owner action remains one elevated PowerShell invocation from `OWNER-UAT.md`; current local CA staging means an Ubuntu sudo prompt is not expected.

## Status recheck — 2026-12-22 17:05 UTC

- Production DB target/revision and UAT service/schema were checked read-only; production Collector remains disabled.
- Windows Agent is still pending owner execution of the corrected Admin PowerShell command. No service or heartbeat exists yet.
- Remaining human gates are actual Narrator listening, one approved production event, exact VM lifecycle approval, and owner acceptance. No new guest or service was started and Git remains untouched.

### Windows Agent state — 2026-12-22 17:30 UTC

- The owner-approved MSI installation succeeded (4.14.11, MSI exit 0). A code defect then looked for Linux daemon validators; the Windows package has `wazuh-agent.exe` and the service is installed but stopped. `client.keys` remains empty.
- Corrected code and regression checks pass. Installation/config state is not yet operational: protected config baseline verification, applying the narrow config, starting the service and confirming Manager heartbeat require an elevated recovery run.
- The assistant process is not elevated, and no targetable Admin PowerShell window is available through the authorized automation surface. The owner can rerun the same command in `OWNER-UAT.md`; no MSI reinstall is needed or permitted by the recovery path.


### Current Agent and Collector status — 2026-12-22 17:38 UTC

- Windows MSI installation has since succeeded. The service remains Stopped, and a safe recovery is implemented and tested. The tool token is non-elevated; desktop inventory exposes no Administrator PowerShell window. **Exact missing prerequisite:** an elevated PowerShell invocation of the documented recovery wrapper. Owner plans to check tomorrow; no action is needed tonight.
- Wazuh API read-only check passes; host-key-pinned SFTP reaches the guest, but its alerts directory is empty. Worker is disabled. **Exact missing prerequisite for ingestion:** a genuine alert file/event plus the separately approved production ingestion gate. No synthetic data was added.
- Other open gates: one approved production benign event, selected VM lifecycle permission, owner-heard Narrator output, final UAT and acceptance. Do not change production DB, VM state, Git history or milestone status while these remain open.


### Current-source runtime gate — 2026-12-22 17:47 UTC

- UAT is online and isolated: UI/API `5175/8012` on loopback; DB guard confirms the named `cyberlab_test` schema at `20261221_03` with separate least-privilege roles.
- Historical UAT alert rows/checkpoint predate this check; the currently pinned SFTP directory is empty. No fresh alert or production event is claimed.
- Production services remain stopped. Default start config enables VM-job and resource-metrics workers; starting it without a scoped gate could dispatch real VM jobs or write production metrics. Leave it stopped until owner authorizes the exact runtime scope.


### Guest and host recheck — 2026-12-22 17:49 UTC

Guest/Manager remains available through pinned SSH. Host-only 1514/1515/55000 pass while NAT-side probes fail; no network change is needed for the approved host-only path. Host RAM is ~3.55 GiB, below the 4 GiB gate for starting another guest; do not start a second VM. Existing Windows Agent service is still stopped.

### Cổng UAT hiện tại — 2026-12-23 06:05 UTC

- **BLOCKED — Browser UAT:** Windows đang ở màn hình khóa. Cần chủ máy mở khóa trước khi nhập liệu/đăng nhập. Môi trường cô lập đúng đang chạy tại `http://127.0.0.1:5176/` (API 8013), trỏ vào schema đã xác minh; cặp cũ `5175/8012` đã dừng vì backend chọn `cyberlab_test/public`.
- **BLOCKED — Windows Agent:** ACL đủ quyền; cần output chẩn đoán chỉ đọc chạy elevated để tìm nguyên nhân lỗi 1226. Giữ WazuhSvc ở trạng thái dừng.
- **NOT RUN:** chuỗi Wazuh production event, VM lifecycle được chọn, và kiểm tra Narrator bằng tai người dùng. Không thay đổi dữ liệu live hoặc trạng thái VM.

- **BLOCKED — approved VM start:** resource preflight passes at 6.43/6.45/6.44 GiB, but the current token is Medium/standard and `VMAuthdService` is Stopped. After unlocking, the owner must run the existing guarded VM-start helper in Administrator PowerShell; it targets only `dedicated Wazuh VM`.

### Enrollment TLS Windows Wazuh Agent — 2026-12-23 09:11 UTC

- **Đã xác nhận:** danh tính Manager là CN=Wazuh, không có SAN; endpoint Agent là IP <WAZUH_MANAGER_HOST_ONLY_IP>. CA pin khớp nhưng xác minh IP thất bại. Agent Windows đang chạy nhưng không có client.keys; Manager chưa xác nhận Agent này.
- **Đã chuẩn bị và kiểm thử local:** xoay chứng thư/rollback có phạm vi hẹp và recovery an toàn cho trạng thái đang Running nhưng chưa enrollment. Trong lượt sửa source này chưa thay đổi Manager/Agent live.
- **Đã hoàn thành sau snapshot này:** owner xoay cert Manager bằng helper cục bộ có rollback, cài CA pin và kết nối Windows Agent; Manager API xác nhận heartbeat active. Không chạy lại thao tác xoay cert.
- Bước này không cho phép đổi UFW, host/guest network, production DB, phiên bản package, MSI hoặc VM khác.

### Cập nhật TLS Agent — 2026-12-23 09:25 UTC

- Cert Manager đang phục vụ đã được xác minh chỉ đọc: CN/SAN IP <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint bật, TLS/IP verification PASS; SHA-256 <current-Manager-certificate-fingerprint>.
- Helper xoay cert fail-closed do file không còn khớp baseline cũ; lượt đó không sửa Manager. Không chạy lại helper.
- Windows đang stage cert cũ; owner cần chạy wrapper Agent trong Administrator PowerShell với SHA-256 mới. Manager API heartbeat vẫn pending.

### Wazuh Agent kết nối thành công — 2026-12-23 09:32 UTC

- **PASS:** elevated wrapper xác nhận Windows Agent 4.14.11-1 `connected`; read-only Wazuh API độc lập xác nhận `<registered-windows-agent>=active`, Manager 4.14.11. Mục BLOCKED cũ phía trên về Agent heartbeat pending đã được thay thế bởi bằng chứng mới này.
- **PASS:** API và SSH SFTP trust/key authentication đã kiểm tra read-only; host key dùng strict pinned known-hosts. File `alerts.json` chưa tồn tại do chưa phát sinh FIM event.
- **BLOCKED — production event chain:** production Collector flag vẫn `false`; không bật hoặc ghi production cho đến khi có phê duyệt riêng cho đúng một benign FIM file trong `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`.
- **NOT RUN:** Narrator speech, real VM lifecycle qua CyberLab và owner final acceptance. Không có giả lập event hay bản ghi.

### Collector initial-file handling — 2026-12-23 09:37 UTC

- **PASS:** fixed the SFTP adapter's initial no-file state; 32/32 parser/source tests pass, including first-event ingestion from an absent or empty file. Existing checkpoint disappearance still fails closed.
- **BLOCKED:** production Collector stays disabled; read-only target is `cyberlab`/revision `20261221_03`, no initial checkpoint, and no active auto-incident policy. An enabled min-level-5 policy would affect all Wazuh alerts at or above level 5. Require owner approval before creating the policy, persisting checkpoint/agent status or one genuine FIM alert into `cyberlab`.
- **PASS:** read-only privilege audit confirms narrowly scoped Agent column updates and immutable audit records; targeted PostgreSQL Agent/RBAC regression passed 1/1 in a disposable test schema.
- **BLOCKED — remaining browser automation:** Edge was minimized and pointed at a user PDF; accessibility capture and activation failed twice, including after refreshing the returned window. No navigation/input occurred. Stop automation retries; Narrator spoken-output remains NOT RUN and requires owner listening.

### Windows Agent connected; remaining live gates — 2026-12-23 10:24 UTC

- **PASS:** owner-run wrapper confirms Windows Agent `4.14.11-1`/WazuhSvc Running/connected; the independent TLS-verified Manager API confirms `<registered-windows-agent>=active` on Manager `Wazuh v4.14.11`.
- **PASS:** FIM remains limited to `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`; Windows Event Logs, Syscollector, SCA, rootcheck and Active Response are disabled. No test event was made.
- **PASS:** read-only production SQL confirms `cyberlab`/`public`, zero security policies, zero `local-manager` checkpoint; Collector env remains disabled. UAT `5176/8013` health is HTTP 200.
- **BLOCKED:** production event chain requires owner decision on a level-5 policy that applies globally to all alerts at or above level 5 and authorization for one genuine event. Do not enable worker or write until that gate is answered.
- **NOT RUN:** actual Narrator speech and real VM lifecycle via CyberLab. No extra VM started because available host RAM is 3.12 GiB, below the recorded 4 GiB start threshold. Git checkpoint remains uncommitted/unpublished and requires exact review.

### Latest live Wazuh gates — 2026-12-23 17:33 UTC

- Production Collector is now enabled and its source checkpoint remains healthy. The temporary level-5 global auto-incident policy was disabled after the approved single marker attempt.
- **FAIL/not observed:** strict SFTP still reports `alerts.json` absent; production has no event alert, incident or notification. Downstream event acceptance is **NOT RUN**.
- Owner diagnostics confirmed Agent/FIM configuration and core standalone Manager daemons. The remaining read-only `alerts.json` metadata and `jsonout_output`/`log_format`/`log_alert_level` output needs one clean sudo command. API `/manager/status` remains denied under the least-privilege API identity; do not broaden it.
- Narrator speech and selected live VM lifecycle remain NOT RUN. No migration, network/VM change, Git publication, or M07–M14 acceptance occurred.

## Revalidated current blockers — 2026-12-23 18:32 UTC

- **PASS:** pinned SSH, Ubuntu guest identity, production DB/revision guard, local Alembic head, Manager API and both active Wazuh agents. Host-only TCP 22/1514/1515/55000 succeeds; same-port NAT probes fail. The guest NAT default route and outbound allow remain, so egress isolation is not claimed.
- **FAIL/not verified:** the SFTP account still cannot see the Manager alert file; production Wazuh alert count remains zero. Manager JSON output is enabled and owner-reported root metadata shows the file exists.
- **BLOCKED on owner read-only guest output:** compare `/var/ossec/logs/alerts` and its chroot mount metadata, mount options and SFTP user permissions, and report whether the exact approved marker filename appears without printing alert payloads. The command is in `OWNER-UAT.md`.
- **Additional live write gate:** production cursor is `sftp-v3:source-not-created` at offset/file-size 0 while root reports an existing 2.64 MB file. Restoring visibility can cause historical catch-up. Do not modify mount, cursor, Collector or policy until a bounded ingest plan is approved.
- **NOT RUN:** event-backed Dashboard/Notification/Incident/Audit/CSV checks, Narrator speech and app-mediated lifecycle on a specifically owner-selected VM. No M15 or merge.

## Access retry — 2026-12-23 18:41 UTC

- The read-only guest diagnostic was attempted over the already pinned SSH identity using `sudo -n`; it returned `sudo: a password is required` before execution. It made no configuration or data change. The owner must run the documented command at an interactive guest sudo prompt or provide an authorized interactive session.
- Production/UAT health endpoints and UI roots returned HTTP 200. The correct API health route is `/api/v1/health`.
- Chrome had no existing target window. A fresh Chrome window showed the locked Windows desktop; computer interaction stopped without navigation or authentication. Browser assertions and Narrator listening remain unverified pending an unlocked desktop and owner UAT session.
- Do not expose the current alert file to the Collector while its production cursor remains the source-missing sentinel at offset zero; possible historical backfill remains an unresolved write-scope gate.

## Collector backfill behavior confirmed — 2026-12-23 18:46 UTC

- Source review confirms the behavior: when a file appears after `sftp-v3:source-not-created`, `WazuhSFTPAlertSource.read()` sets the read offset to zero; the worker parses and persists those records. The isolated regression `test_sftp_source_waits_for_initial_file_then_reads_first_alert_without_gap` verifies first-file ingestion from offset zero.
- The risk is code-confirmed, not hypothetical. The current 2.64 MB file must not become visible to the production Collector until owner-approved handling of existing lines/cursor is established. No code, cursor, DB, mount or service was changed during this review.

## SFTP mount ordering diagnosis and guarded repair — 2026-12-23 19:00 UTC

- **PASS — owner Manager output:** JSON alert output is enabled at level 3; Manager alert files exist in the guest-root view; standalone Manager daemons are running. This does not prove the approved marker is among those alerts.
- **PASS — pinned read-only guest check:** Manager is active; the expected systemd mount unit is inactive/enabled; the SFTP target is not a mountpoint and has no visible `alerts.json`. Current-boot journal confirms an ordering cycle with `local-fs.target`.
- **Root cause:** the existing bind mount unit inherits systemd mount ordering that conflicts with its dependency on `wazuh-manager.service`. A reviewed correction explicitly disables default dependencies, orders after local filesystems and Manager, and before shutdown/SSH.
- **PASS — validation:** 19 focused unit tests, Bash syntax, PowerShell parser, guest `systemd-analyze verify` on an isolated temporary candidate, temporary-directory cleanup and diff whitespace pass. The guarded guest helper validates exact baseline/state, makes a root-only backup, disables automatic mount activation and reloads systemd. It never starts the mount. The helper is not yet applied.
- **BLOCKED — owner interactive sudo:** run the exact command in `OWNER-UAT.md`. After it passes, stop at the still-open historical-ingest gate; do not start the mount or alter the production cursor until the bounded plan is approved.
- Genuine event remains **FAIL/not verified**; Dashboard/Notification/Incident/Audit/CSV event assertions remain **NOT RUN**. Production DB remains at `20261221_03`; no DB write, cursor change, mount action, Manager restart, network change, or new FIM marker occurred in this check.

## Current live blockers — 2026-12-24 16:27 UTC

- **BLOCKED — Windows Wazuh Agent:** Manager API/UI report agent `001` disconnected, last keepalive 15:49:46 UTC. The owner-run elevated diagnostic found TCP/1514 timeouts and duplicate-IP enrollment rejections. A pinned-SSH `sudo -n` inventory attempt was blocked because interactive sudo authentication is required. The exact conflicting Manager record remains unknown pending a read-only Manager inventory/log check; no service/config/registration change has been made.
- **BLOCKED — source tail:** cursor is healthy and aligned at 19,218,693 with history skipped and no gap; the source has 3,835 non-newline-terminated bytes after the cursor. No parse, source repair, cursor skip, or new event was attempted.
- **PARTIAL — CSV:** production API generated/audited a two-row medium alert CSV response. Local file save is not verified.
- Notifications and incidents are correctly empty with the global policy disabled. Do not claim incident/notification end-to-end acceptance or enable a broad policy as a substitute.

## Windows Agent enrollment conflict — 2026-12-24 16:27 UTC

Owner-run elevated diagnostics show repeated TCP/1514 timeouts and duplicate host-only IP enrollment rejections, while Manager API/UI report the Windows Agent disconnected. The exact Manager registration conflict is not yet known. Next is a read-only Manager `agent_control -l` plus filtered log check using pinned SSH and interactive sudo. No client key, Manager record, service, network or configuration was changed.

## Current Windows Agent and source blockers — 2026-12-24 16:43 UTC

- **PASS — conflict inventory resolved read-only:** Manager lists only the local Manager and one disconnected Windows Agent. Its logs report the same host-only address as duplicate and explicitly retain the existing Windows registration because forced replacement is disabled. There is no evidence of a second registered agent with that IP.
- **BLOCKED — Agent identity/session recovery:** the current Windows Agent heartbeat remains disconnected. Automatic force replacement is intentionally off. No key, Manager registration or service was changed. Wazuh 4.14 replacement guidance allows removal or configured force; neither is approved for this recovery. Refresh the elevated diagnostic through the corrected plain-text serializer before deciding whether a non-destructive existing-key recovery is possible.
- The existing partial-install recovery helper requires an empty `client.keys`; the last captured non-secret metadata reported 106 bytes. Do not rerun that installer helper for this already-enrolled endpoint; its guard should refuse and it cannot repair an existing identity.
- **PASS — diagnostic helper correction:** stable non-secret key/value output now replaces captured PowerShell formatting records. The focused regression passed; the existing ignored diagnostic file predates this fix and remains stale.
- **PASS — chuẩn bị diagnostic đối chiếu key không phá hủy:** helper mới so sánh client key local/Manager qua HMAC challenge ngẫu nhiên; không in secret/HMAC và không thay đổi hai phía. Kiểm tra parser PowerShell và Python lồng đều PASS. Còn chờ owner chạy elevated với sudo guest tương tác.
- **BLOCKED — source tail/new event:** production cursor remains at the last complete Wazuh JSON record; a 3,835-byte tail is not newline-terminated and not a complete JSON object. No skip, source repair, cursor advance, or new marker was performed.
- **NOT RUN — incident/notification event assertion:** policy remains disabled because its minimum-level scope applies broadly. Existing genuine alert, Dashboard and CSV endpoint/audit evidence is recorded; downloaded-file save remains unverified.
- **NOT RUN — Narrator and real app-mediated VM lifecycle:** no desktop listening check or VM action occurred in this update.

### Production source tail recheck — 2026-12-24 17:00 UTC

- **PASS — read-only DB/cursor check:** `cyberlab/public`, `cyberlab_app`, loopback; 347 alerts, no incidents/notifications, no enabled policies. Cursor remains healthy, no-gap and history-skipped at 19,218,693; source size 19,222,528.
- **BLOCKED — tail not complete:** read-only SFTP returned 3,835 trailing bytes with no complete JSON record. No source, cursor, DB, policy, or Agent state changed. Do not skip the tail or create another marker until it resolves.

### Bàn giao chẩn đoán Windows Agent — 2026-12-24

- Chủ dự án báo `DIAGNOSTIC_SAVED=PASS`, nhưng bản workspace vẫn có bản ghi định dạng PowerShell cũ và thiếu tóm tắt service/config dạng key-value đã sửa. Phần log đã lọc lặp lại timeout TCP/1514 và enrollment trùng IP; nội dung này không xác nhận trạng thái Agent hiện tại hoặc hai key có khớp nhau hay không.
- Helper HMAC và kiểm tra cú pháp/an toàn Python lồng đều PASS trên máy phát triển. Cần quyền Administrator Windows để đọc key local và sudo Ubuntu tương tác để đối chiếu với key trên Manager. Helper chưa chạy trên production; chưa có thay đổi khôi phục nào.
- Lần chạy helper đầu tiên thất bại ở cú pháp do quoting lồng giữa `exec`, PowerShell và OpenSSH. Đã bỏ `exec`, kiểm tra cú pháp PowerShell/Python và chạy thử đúng dạng SSH với `/etc/hostname` cùng ID giả; nhận `KEY_MATCH=FAIL` như dự kiến. Không đọc file key thật hoặc thay đổi live.
- **BLOCKED — heartbeat Agent:** Manager vẫn báo bản ghi Windows bị ngắt kết nối. Chỉ tiếp tục sau khi có tóm tắt elevated mới và kết quả đối chiếu key; không bật force, xóa registration, xóa/enrollment lại key hoặc restart service dựa trên artifact cũ.

### Cập nhật chẩn đoán và UAT — 2026-12-24 17:24 UTC

- **PASS — chẩn đoán Windows:** Agent Running, state file có, độ dài file key 106, Wazuh 4.14.11; XML/config và FIM scope đều PASS. Không thao tác key/service.
- **PENDING — đối chiếu HMAC:** lệnh đầu gặp lỗi quote, chưa đọc file key trên Manager. Cách quote đã sửa và xác nhận bằng file công khai/dummy; chưa chạy lại với key thật.
- **PASS — UAT cô lập khả dụng:** database guard xác nhận đúng `cyberlab_test` và schema/revision; Collector tắt; UI/API cổng 5177/8014 trả HTTP 200, chỉ bind loopback.
- **BLOCKED — tự động hóa UAT tương tác:** Chrome không kích hoạt được sau một lần refresh/retry; không có thao tác browser nào xảy ra. Narrator, assertion account-flow mới và VM lifecycle qua app vẫn chưa được xác minh.
- **PASS — production chỉ đọc:** 347 alert, không có incident/notification/policy bật; cursor ở record hoàn chỉnh cuối cùng với 3,835 byte đuôi chưa hoàn chỉnh. Không ghi source, cursor, DB hoặc tạo FIM marker.

### Sửa quoting helper đối chiếu HMAC — 2026-12-24 17:37 UTC

- **PASS — sửa lỗi cục bộ:** helper mã hóa source Python thành base64 trước khi gửi qua SSH, tránh lỗi parse do quoting PowerShell/OpenSSH. Regression của helper và diagnostic đều PASS; thử nghiệm SSH chỉ đọc với payload vô hại cũng PASS.
- **PENDING — kết quả live:** lần owner chạy trước dừng ở Python `SyntaxError` trước khi so sánh Manager key. Cần chạy lại helper đã sửa từ PowerShell Run as Administrator; SSH sẽ hỏi sudo Ubuntu tương tác. Chỉ báo `KEY_MATCH=PASS/FAIL/BLOCKED` hoặc loại lỗi, không gửi credential.
- Không thay đổi Agent key/service/registration, Wazuh Manager, firewall/network, production database/source/cursor/policy hoặc VM. Cho tới khi Manager API xác nhận connected, heartbeat và live Wazuh end-to-end vẫn **BLOCKED/NOT RUN**.

### UAT/login và diagnostic status — 2026-12-24 17:45 UTC

- **PASS — UAT DB isolation:** read-only guard confirmed the exact `cyberlab_test` schema and revision, loopback binding, non-superuser runtime role and separate migration role. Runtime's inability to read `alembic_version` is expected; migration role supplied revision evidence.
- **PASS — login accessibility subset:** accessible names, keyboard focus order, required empty-form validation, and no horizontal overflow at 390px. This does not cover authenticated workflows.
- **PASS — new state summary implementation:** elevated diagnostic reports an allowlisted Agent state token only; tests cover valid and unknown records. Current Codex token is not elevated, so the actual state remains pending an owner-run diagnostic.
- **BLOCKED — live Wazuh identity:** Manager still reports Agent disconnected. The corrected HMAC helper and new state summary both require elevated PowerShell plus interactive Ubuntu sudo. No destructive key/registration recovery was performed.
- **NOT RUN:** authenticated Browser role workflows, dialog/cancellation checks, incident/notification event chain, Narrator, app-mediated VM lifecycle, and genuine new FIM event. Existing production source tail remains incomplete; no skip, repair or new marker was made.

### Wazuh NUL tail and parser handling — 2026-12-24 17:55–18:02 UTC

- **Observed:** with production `cyberlab/public` and the Collector cursor at offset `19,218,693`, the pinned SFTP source size stayed `19,222,528`; two reads two seconds apart returned the same 3,835 bytes. Every byte was NUL, there were no newline bytes, and JSON parsing failed at byte 0. The source file itself was not modified.
- **Root cause:** the existing bounded JSONL parser preserves a short unterminated tail as pending. It had no terminal-invalid-byte rule, so this NUL-only tail could not complete as valid JSON and kept the cursor behind EOF.
- **Correction:** added `nul_byte_in_record` quarantine for raw NUL in an unterminated tail. It records only source generation/range/reason/digest through the existing transactional quarantine path and advances to the bytes observed; it does not store raw bytes or edit `alerts.json`. Valid partial JSON without NUL remains pending.
- **Verification:** 71 parser + PostgreSQL integration tests PASS on isolated test DB; Ruff, Mypy and whitespace checks PASS. Guarded production backend restart passed the exact DB/process checks. A read-only postcheck verified exactly one quarantine row for `19,218,693–19,222,528`, matching the pre-deployment digest, cursor healthy/no-gap at EOF `19,222,528`, and unchanged source bytes/file size. Production alerts/incidents/notifications/enabled policies remain `347/0/0/0`.
- **Remaining blocker:** Windows Agent ID `001` still reports disconnected in the CA-verified Manager API, so no new FIM event or downstream incident/notification was produced. Preserve the source file and Manager identity. Do not force enrollment or replace keys.
- **Human intervention required:** an elevated Windows token is needed to inspect the protected Agent state and run the corrected read-only HMAC key comparison; Ubuntu sudo is needed for the Manager-side helper. No code or test work is blocked on that owner-only authentication. The production parser correction is already deployed and the source/cursor checks passed.

## Current status — 2027-01-02 21:36 +07

- **RESOLVED — SFTP visibility/cursor gap and production downstream chain:** the approved read-only mount is active; guarded cursor apply skipped old history and preserved existing data; Collector is healthy. Genuine Alert 9095, linked Incident #3, notification, audit and CSV evidence all passed. Temporary policy is disabled. See `E-PROD-FIM-CHAIN-2027-01-02.md`.
- **OPEN/BLOCKED — isolated Kali-to-target acceptance:** current host-only segments are not verified as shared and guest egress isolation is not established. Do not start a target or run attack tooling, change network/firewall, or count the FIM event as Simulation evidence.
- **OPEN — owner acceptance:** exact Narrator spoken strings are not captured in evidence; M07–M14 remains NOT READY for owner acceptance. M03–M06 remain ACCEPTED; M15 remains unopened.
