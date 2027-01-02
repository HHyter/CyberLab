# Báo cáo nghiệm thu cuối M00–M14

## Xác minh lại — 2027-01-02 04:49 UTC

- Browser Admin production đã xác minh số category Dashboard và điều hướng category bằng dữ liệu thật; Alert 9081 là FIM rule 554 thật và xuất hiện trong CSV lọc 42 dòng có audit. Provider refresh đã xác minh 5 VM/5 asset links, không đổi power state.
- Alert 9081 không liên kết incident/notification. Alert 8521 vẫn là full downstream chain thật đã xác minh riêng.
- Collector được pause bằng helper có guard. Manager API báo 4.14.11 và Agent 001 active. Guest root xác nhận `alerts.json` 104.202 byte; SFTP bind target hiện chưa mounted và không có file. Cursor `degraded/source_unavailable`, no-gap; chưa `--apply`, bật Collector, policy hay event mới.
- Đợt chẩn đoán mới xác nhận Manager có `alerts.json` 104.202 byte ở source root, trong khi SFTP bind target hiện không có mount/file. Tool có thêm recovery mode guarded cho `degraded/source_unavailable`; toàn bộ PostgreSQL M07 security suite 49/49 PASS, Ruff/MyPy PASS, nhưng live preflight/apply chưa chạy.
- **Khuyến nghị hiện tại: NOT READY để nghiệm thu M07–M14.** Cần bật lại bind mount `ro`, xác minh SFTP target rồi chạy cursor read-only preflight; chỉ apply/restart Collector nếu guard đạt. Kết nối lab cô lập xuyên hypervisor và Simulation evidence còn mở. M03–M06 vẫn accepted; M15 chưa mở.

## Đính chính phân loại Wazuh — 2027-01-02

Một số ghi chú lịch sử bên dưới gọi rule `5501/5502/5715` là Manager status. Metadata Wazuh cho biết đây là PAM/SSH authentication hoặc session events; chúng không phải service status và không phải FIM evidence. Rule `554` thuộc nhóm `syscheck` và là FIM. Đính chính này không thay đổi record/evidence nguồn và không suy ra alert nào là tấn công.

## Cập nhật bằng chứng guest sau restart — 2026-12-25 11:01 UTC

- Ảnh console do owner gửi xác nhận `wazuh-manager` active sau restart, TCP/1514 listen trên host-only với queue `0/128`; UFW active và chỉ có inbound allow từ host-only Windows đến guest trên TCP/22, 55000, 1514, 1515.
- Truy vấn runtime chỉ đọc xác nhận production `cyberlab/public` / `cyberlab_app` / loopback, Agent 001 active, cursor healthy/no-gap ở EOF `8,142,684`, không còn byte nguồn sau cursor. Alembic head gần nhất là `20261221_03`; không chạy migration.
- Production và UAT UI/API đều HTTP 200; UAT target là `cyberlab_test`. Alert count hiện 8,958 (tăng 9 so với snapshot 10:52), nên không áp dụng nhãn quiet-window cho snapshot mới. Có 1 incident, 1 notification, 0 policy bật.
- Inbound firewall scope đã được xác minh. Full egress isolation vẫn **NOT VERIFIED** vì UFW allow outbound và default route đi qua VMware NAT. Narrator, VM/action lifecycle cụ thể do owner chọn và owner acceptance vẫn mở; RAM không còn là gate theo chỉ đạo owner. Khuyến nghị M07–M14 vẫn **NOT READY**.

## Production data-plane quiet-window verification — 2026-12-25 10:52 UTC

- **PASS — read-only production guard:** `cyberlab/public`, runtime `cyberlab_app`, loopback; Alembic head verified by `db_migrate --target app --verify-head` as `20261221_03`.
- **PASS — source/Agent:** checkpoint healthy/no-gap/history-skipped at offset=observed size `8,134,494`, pending 0; Windows Agent 001 active, latest keepalive 10:51:20 UTC.
- **PASS — no ingestion growth in sample:** 8,949 alert rows and latest ingest time were unchanged across two read-only DB snapshots 35 seconds apart. This is a bounded quiet-window check, not a claim that no future alerts will occur.
- The verification queries were read-only; no manual source request, migration, policy change, VM operation or network/firewall change was initiated. The production Collector remained enabled under its existing configuration. Remaining owner gates are recorded above and in `OWNER-UAT.md`.

## Guest/network verification and remaining lifecycle gate — 2026-12-25 10:47 UTC

- **PASS — guest/SSH:** pinned SSH host identity matches the reviewed ED25519 fingerprint. Read-only guest probe confirms Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, 55 GiB root LV, 43 GiB free on `/var/ossec`, and active `wazuh-manager`.
- **PASS — host-only vs VMware NAT reachability:** Windows host-only probes to TCP 22, 1514, 1515 and 55000 succeed; probes to the guest NAT address fail for all four. Alert-source bind mount is read-only. Listener 1515 and SSH 22 are wildcard-bound, while 1514 and 55000 bind host-only.
- **PARTIAL — firewall/egress:** readable UFW defaults show incoming DROP, outgoing ACCEPT, forwarding DROP. Current active status/per-port rule list remains unverified because `sudo -n ufw status verbose` requires interactive guest sudo. The guest still has a default VMware NAT route, so full egress isolation is not proven. No network/firewall change was made.
- **BLOCKED — live lifecycle:** latest host sample reports 2.54 GiB available, below the active goal's stable ≥4 GiB gate. No VM job or power-state change occurred; exact VM/action approval is still pending.

## Revalidation — genuine Wazuh FIM, production browser and CSV — 2026-12-25 10:32 UTC

- **PASS — production target/cursor:** read-only verification confirms `cyberlab/public`, runtime `cyberlab_app`, loopback, Alembic `20261221_03`. The approved gap rebaseline preserved all 8,336 pre-apply alerts and 2 quarantine rows and advanced only the cursor. Current cursor is healthy, no gap, history-skipped, offset=observed EOF `8,125,234`, no pending bytes. No migration or historical alert import occurred.
- **PASS — persisted genuine event chain:** production alert 8521 is a real Wazuh syscheck `added` event (rule 554, level 5, Agent `cyberlab-windows-host`). It links to open Incident 1; a notification references that alert/incident; `security.incident.auto_create` audit is successful. The temporary acceptance policy is disabled again. Database and browser/export evidence are recorded separately below.
- **PASS — runtime:** Collector is enabled through the guarded helper, backend health is `ok`, Agent is active, and target/least-privilege loopback guards pass.
- **FIX/PASS — SFTP session churn:** Wazuh source keeps a single host-key-pinned read-only SSH/SFTP session across polls and reconnects after transport failure; worker owns cleanup on shutdown, gap and source config change. Two production DB snapshots 35 seconds apart kept 8,939 total alerts, and the later 45-second sample had no new alerts. No production database schema/data correction beyond the previously approved cursor apply and genuine event/policy actions occurred in this code-fix checkpoint.
- **Automated regression:** Wazuh parser/SFTP 37/37; M07 PostgreSQL 43/43 on isolated `cyberlab_test`; Ruff/Mypy PASS; existing Starlette/httpx deprecation warning only.
- **PASS — production Browser/CSV:** Admin browser shows Alert #8521 detail (medium/rule 554/Windows Agent), linked Incident #1, matching unread Notification, and Audit `security.incident.auto_create` with alert id 8521. Medium CSV was downloaded locally: 39 rows, 5,763 bytes, one matching alert id; successful `report.export` audit verified. Notification remains unread.
- **NOT RUN / OPEN:** actual Narrator speech, app-mediated lifecycle for an owner-selected VM/action, and final owner acceptance. M03–M06 remain accepted; M07–M14 is **NOT READY**; M15 remains unopened. No VM power or network operation was performed.

## Revalidation — production VM inventory and asset link — 2026-12-25 08:47 UTC

- **PASS — runtime/discovery:** the tracked local API and frontend were restarted after identifying that the backend process predated the ignored VMware inventory-root update. Health is `ok`; the frontend returned HTTP 200. Authenticated discovery then completed with four VMware VMs and one VirtualBox VM.
- **PASS — production workflow:** Admin provider refresh persisted five VM records. Admin used the application’s create-from-VM flow for `CyberLab-Wazuh`; the asset detail confirms the link to the observed running VMware VM. The three other VMware VMs are stopped and Kali is suspended. No power action was sent.
- **PASS — persistence/audit:** a read-only transaction confirmed `cyberlab/public`, `cyberlab_app`, loopback, 5 VM rows, 5 assets and 5 VM-asset links. Audit has successful `inventory.sync`, `assets.create_from_vm` and `inventory.vm_asset.link` actions for the new record. Hostname/IP remain unknown rather than inferred.
- **Scope:** no migration, lifecycle operation, Wazuh policy/source/cursor change or network change. A pre-restart guard found no queued/running VM job; one pre-existing `uncertain` record remains unchanged.
- This resolves the fifth-VM production inventory/link gap. It does not complete M07–M14 acceptance: event-specific Wazuh Dashboard/Notification/Incident/Audit/CSV evidence, local CSV save, actual Narrator speech, an owner-selected app-mediated lifecycle test, and owner acceptance remain open. Recommendation remains **NOT READY**; M03–M06 remain accepted and M15 remains unopened.

**Cập nhật evidence gần nhất:** 2026-12-25 08:47 UTC

**Khuyến nghị M07–M14:** **NOT READY**

**Owner acceptance:** M03–M06 đã nghiệm thu; M07–M14 chưa được owner nghiệm thu; M15 chưa mở.

## Revalidation — fifth provider VM missing from production — 2026-12-25 08:31 UTC

- **PASS — read-only provider discovery:** VMware reports a complete set of four VMs, including running `CyberLab-Wazuh`; VirtualBox reports one suspended Kali VM. Total actual provider inventory is five. No VM power operation was sent.
- **PASS — production guard/read-only:** `cyberlab/public` via loopback, runtime `cyberlab_app`; four VM rows are present and all four have asset links.
- **GAP — production synchronization:** `CyberLab-Wazuh` is absent from the production VM table, leaving its asset association incomplete. No provider sync or DB/asset write occurred. Complete this through an authenticated Admin application session and verify audit, then update the count from 4/5 to 5/5.
- Overall M07–M14 remains **NOT READY**.

## Revalidation — Wazuh FIM persistence and cursor guard — 2026-12-25 08:23 UTC

- **PASS — production guard/liveness:** read-only target is `cyberlab/public` on loopback as `cyberlab_app`; 6,401 alerts, 0 incidents, 0 notifications and 0 enabled policies. Backend health is `ok`; frontend root returns HTTP 200. Wazuh API reports both agents active; Windows Agent last seen `08:17:14Z`.
- **PASS — genuine upstream event:** existing production alert IDs 145/146 are Wazuh syscheck alerts from `cyberlab-windows-host` matching the approved benign FIM marker, rules 554/level 5 and 550/level 7. This does not establish event-specific incident, notification, audit UI or CSV completion.
- **BLOCKED — cursor:** persisted `gap=true` and `initial_history_skipped=true`; offset/observed size 5,675,906. Same-generation source read has 2,819 bytes and three complete valid records. Read-only `wazuh_cursor.py --skip-existing-history` was rejected by the non-empty-checkpoint guard. No cursor apply/reset, history import, Collector control, or new production event was done. Keep the recorded integrity gap visible.
- **NOT RUN / open:** event-specific incident/notification/audit/CSV browser verification and local CSV save; real Narrator speech; app-mediated VM lifecycle using an owner-selected VM/action; final owner acceptance. Overall M07–M14 is **NOT READY**.

## Revalidation — production asset links — 2026-12-25 08:10 UTC

- **PASS — VM-to-asset association:** production target guard was `cyberlab/public` on loopback as `cyberlab_app`; the pre-state was four active VM rows, zero assets and zero links. The authenticated Admin API created and linked four assets to the four existing inventory records.
- **PASS — integrity and audit:** API and read-only PostgreSQL verification confirm 4/4 links. Audit confirms four successful `assets.create_from_vm` and four successful `inventory.vm_asset.link` actions by Admin. Asset identity fields stay unset when unverified; observed VM names, `other` type and `unknown` criticality were used.
- CyberLab-Wazuh is not a production VM inventory record and was not added. The previous five UAT links remain in the isolated test database.
- This does not change overall acceptance: Wazuh event-specific Dashboard/Notification/Incident/Audit/CSV, local CSV save, actual Narrator speech, selected-VM app-mediated lifecycle and owner acceptance are still open. Recommendation remains **NOT READY**.

## Revalidation — 2026-12-25 08:01 UTC

- **PASS — production target guard/read-only:** `cyberlab/public`, `cyberlab_app`, loopback; 5,411 Wazuh alerts, no incidents, no notifications, no enabled policies.
- **BLOCKED — source cursor integrity:** source generation matches current read, but persisted checkpoint still reports `gap=true` and history was intentionally skipped. Offset/observed `4,745,952`; bounded read has 2,813 bytes, 3 valid complete JSON lines, no invalid or partial lines. This does not establish a new Windows FIM event. No cursor apply, Collector operation or DB write was performed.
- **NOT RUN — spoken accessibility:** Computer Use exposed no Narrator app/window; actual speech cannot be claimed from browser accessibility state.
- **Remaining acceptance gates:** a newly authorized genuine FIM event with scoped incident/notification policy, event-specific production Dashboard/Audit/CSV and local save; actual Narrator speech; app-mediated lifecycle for an owner-selected VM/action; owner acceptance. Recommendation remains **NOT READY**.

## Revalidation — 2026-12-25 07:57 UTC

- **PASS — isolated VM/asset UAT:** `5177/vms` shows all five current VM records linked to an asset. The guarded links are in `cyberlab_test`; no additional link or production write occurred in this checkpoint.
- **FIX/PASS — lifecycle dialog keyboard behavior:** the confirmation dialog now receives the clicked action trigger explicitly. Browser checks opened Start on `Metasploitable2-Linux`, canceled once with Escape and once with Cancel, and observed focus return to Start both times. `Queue Start` was not activated and no VM job/power transition occurred.
- **PASS — service liveness:** production API/UI and isolated UAT API/UI returned HTTP 200 at loopback `8000/5173` and `8014/5177`. This is liveness evidence only; UAT data is not production evidence.
- **PASS — frontend checks:** 62/62 automated tests, ESLint, TypeScript check and Vite production build passed.
- **Open gates:** the last guarded production-source evidence still records the Wazuh cursor integrity gap and no event-specific incident/notification chain. Production CSV file-save, actual Narrator speech, a real app-mediated VM lifecycle job for an owner-selected VM/action, and owner acceptance remain unverified. Recommendation remains **NOT READY**.
- No migration, production cursor/policy/event write, Collector control, VM lifecycle command, network change or Wazuh service/configuration change was performed in this checkpoint. M03–M06 remain accepted; M15 remains unopened.

## Revalidation — 2026-12-25 07:10 UTC

- **PASS — VMware state detection and UI availability:** after adding the missing local VMX root to ignored runtime configuration, read-only hypervisor smoke reports complete VMware inventory with `CyberLab-Wazuh` running and three VMware VMs stopped; VirtualBox inventory is complete with Kali suspended. Current-source isolated UAT refresh shows Start/Resume controls for the appropriate states, including unlinked VMs. No real lifecycle command was submitted.
- **PASS — isolated UAT target:** API `127.0.0.1:8014` is guarded to `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; Collector and VM job worker are disabled. The provider refresh wrote only isolated UAT inventory/audit observations.
- **FIX/PASS — WebSocket transaction lifecycle:** a long-lived notification socket had retained a read-only auth transaction. The endpoint now ends that transaction after each authorization check. Full M07 PostgreSQL tests **38/38 PASS**, focused Ruff/Mypy **PASS**, and hypervisor tests **43/43 PASS**; post-restart UAT connections have no `idle in transaction` session.
- **Still NOT RUN:** production genuine FIM event with event-specific Dashboard/Notification/Incident/Audit/CSV assertions, production CSV local save, actual Narrator speech, and an app-mediated lifecycle job on a precisely selected VM/action. M07–M14 remains **NOT READY** pending these gates and owner acceptance; M03–M06 stay accepted; M15 stays unopened.
- Production database/cursor/policy, network and Wazuh configuration were not changed. No VMware or VirtualBox power state changed.

## Revalidation — 2026-12-25 06:52 UTC

- **PASS — Wazuh Agent/Manager:** read-only Manager API reports Agent 001 active, Wazuh 4.14.11, keepalive at `2026-12-25T06:52:29Z`. Owner-provided guest snapshot reports the Manager active without restart, a `0/128` TCP/1514 accept queue, and one established host-only connection.
- **PASS — production database and source:** target `cyberlab/public`, `cyberlab_app`, loopback; supported Alembic head `20261221_03`. The read-only live snapshot contains 2,450 alerts and no incidents, notifications or enabled policies. Source generation matches the checkpoint, while `gap=true` and skipped-history state remain. The bounded post-cursor tail contains five complete valid records and no Windows Agent/FIM record.
- **PASS — app availability/UAT observation:** production and UAT API/UI endpoints return HTTP 200. Existing isolated UAT Audit view renders 85 records; no UAT write occurred.
- **NOT RUN / OPEN:** no new genuine Windows FIM event, event-specific production Dashboard/Notification/Incident/Audit/CSV proof or production CSV file save. The live policy remains disabled. Actual Narrator speech and app-mediated lifecycle for an exact selected VM/action are not verified.
- No database, migration, cursor, event marker, policy, network, Wazuh configuration, key or VM power operation occurred. M07–M14 remains **NOT READY**; M03–M06 remain accepted and M15 remains unopened.

## Read-only revalidation — 2026-12-25 06:34 UTC

- **PASS — Agent heartbeat:** CA-verified Manager API reports Agent 001 `cyberlab-windows-host` active, Wazuh 4.14.11, last keepalive `2026-12-25T06:33:47Z`. Owner-provided read-only guest snapshot shows Manager active, no service restarts, `wazuh-remoted` 27 threads, TCP/1514 queue `0/128`, and one established host-only connection. Earlier 1514 saturation is historical and its root cause remains unproven.
- **PASS — app/schema reachability:** production and isolated UAT health/UI endpoints returned HTTP 200. Production is still `cyberlab/public` via loopback, Alembic `20261221_03`; no migration ran.
- **PASS with integrity warning — production collection:** read-only snapshot reports 1,613 alerts, 0 incidents, 0 notifications, 0 enabled policies. Cursor and source generation match at this snapshot; cursor remains `status=gap`, `gap_detected=true`, history-skipped, pending 0. A source read found 3 complete valid records after byte `1,178,500`; the eight newest persisted records and three source rows sampled were Manager-local level-3 events, with no `syscheck`. This proves no new Windows FIM event in the sampled slice and does not pass the event-specific acceptance path.
- **PASS — isolated Browser UAT read:** UAT Audit page reload rendered 85 audit entries; the UAT Dashboard showed its isolated snapshot of 2,408 alerts, 1 incident and 0 unread notifications. No UAT mutation was made. UAT alerts/incidents/notifications are not production evidence.
- **BLOCKED / NOT RUN:** no new genuine Windows FIM event was run; production incident/notification remain absent with no enabled policy. The current policy implementation only filters by global minimum rule level and cannot scope a temporary rule to one agent/path, so no broad policy was enabled. Production authenticated UI and local CSV evidence for a new event remain NOT RUN.
- **NOT RUN:** actual Narrator speech (audio capture is unavailable to this model); app-mediated VM lifecycle (no exact VM/action was selected for this checkpoint). No VM lifecycle command was issued.
- All verification commands in this update were read-only. No migration, source/cursor rewrite, policy, event marker, firewall/network, Wazuh configuration, key, or VM power change was made by the verification. The already-running production collector continues to persist real Manager-local records; the sample does not establish a Windows FIM event.
- One auxiliary read-only SQL diagnostic initially queried nonexistent `created_at`; it failed before returning records. The query was corrected to the model's `event_at` field and rerun successfully; no data was changed.
- The installed Manager remains `4.14.11-1`. Wazuh's official 4.x release notes list `4.14.12` dated 2026-12-21; no upgrade was performed in this goal. See [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html).

## Wazuh ingestion sau controlled restart — 2026-12-25 06:11 UTC

- Sau khi xác minh PID và thời điểm khởi chạy, chỉ restart backend/frontend production đã theo dõi. Runtime override bật Wazuh Collector được duyệt và tắt worker VM-job, inventory-sync, metrics. Guard DB, health, OpenAPI và UI root đạt; UAT vẫn chạy.
- Manager API báo Agent 001 active lúc `2026-12-25T06:07:36Z`. Bằng chứng DB/source chỉ đọc mới nhất: 625 cảnh báo production, 0 incident, 0 notification, 0 policy bật; source generation hiện tại khớp cursor và vẫn giữ gap tường minh. Cursor ở byte 259.370; snapshot source 263.466 byte, gồm bốn dòng alert hoàn chỉnh và 209 byte dở dang.
- Mẫu metadata phần đuôi source có rule 5501/5502/5715 mức 3 và không có trường/nhóm `syscheck`. Không tạo test marker hoặc policy; bước này không reset/skip cursor.
- **NOT READY:** trình duyệt production cần phiên Admin; tab ở `/login`, chưa nhập credential. Dashboard/Notification/Incident/Audit/CSV có xác thực, lưu CSV cục bộ, sự kiện FIM thật, Narrator, VM lifecycle và nghiệm thu cuối của owner còn mở. M03–M06 vẫn đã nghiệm thu; chưa mở M15.

## Read-only production state correction — 2026-12-25 06:01 UTC

- Guard production vẫn xác nhận `cyberlab/public` / `cyberlab_app` / loopback. Truy vấn mới nhất có 394 cảnh báo, 0 incident, 0 notification, 0 policy bật; tăng 47 so với số 347 đã ghi trước đó.
- Cursor hiện theo source generation hiện tại tại offset 43.560 và giữ gap. Snapshot source 47.130 byte, có bốn JSON hợp lệ hoàn chỉnh (3.570 byte) sau cursor. Snapshot này không xác nhận bản ghi nào là FIM.
- Cờ trong `.env` bị ignore cho biết Collector bật, nhưng chưa rõ giá trị runtime thực tế hoặc nguồn làm dữ liệu tiến lên. Các lệnh trong lần tiếp tục này không ghi production hoặc điều khiển service. Nội dung “Collector tắt / số liệu không đổi” trước đó đã bị trạng thái hiện tại thay thế.
- **NOT READY:** chưa có incident hoặc notification; UI/CSV production theo sự kiện, lưu file cục bộ, Narrator, VM lifecycle qua ứng dụng và nghiệm thu owner còn thiếu. M03–M06 vẫn đã nghiệm thu; chưa mở M15.

## Bổ sung bằng chứng Wazuh — 2026-12-25 05:52 UTC

- Owner-provided read-only Manager snapshot shows an active service with no restart, one established host-only TCP/1514 connection, and an empty `0/128` listener queue. This supersedes the earlier saturated-queue observation for the time of this snapshot only; no root cause was established and no service/network change was made.
- Added source-generation gap regressions. Parser/SFTP **36/36 PASS**, isolated PostgreSQL Collector **2/2 PASS**, targeted Ruff **PASS**. Existing deprecation warning is non-blocking for these focused tests.
- Live production remains **NOT READY**: source generation and saved cursor differ; Collector stays disabled, and no production write/cursor advance or genuine new FIM event occurred. Browser event-specific downstream assertions, actual Narrator speech, app-mediated VM lifecycle and owner acceptance remain incomplete. M03–M06 remain accepted; M15 remains unopened.

**Ngày cập nhật:** 2026-12-25 05:52 UTC
**Khuyến nghị:** **NOT READY**
**Owner acceptance:** M03 và M04–M06 giữ `ACCEPTED`; M07–M10 và M11–M14 vẫn `PENDING`. Báo cáo này không tự nghiệm thu milestone.

## Runtime hiện hành — 2026-12-25 05:45 UTC

- **PASS — production and UAT services:** production UI/API and isolated UAT UI/API return HTTP 200 on loopback (`5173/8000` and `5177/8014`). Production was started with process-only overrides disabling Collector, VM job worker, inventory sync and metrics; `backend/.env` was not changed. The production API's least-privilege database guard passed at startup.
- No production migration, source/cursor change, Collector run, VM operation or database write was performed to restore these services. The app endpoints can still serve authenticated requests, so production live-write acceptance remains separate and pending.

## Live gate recheck — 2026-12-25 04:10 UTC

- **PASS — production database read-only guard:** current connection target remains `cyberlab/public` as `cyberlab_app` over loopback. Cursor remains healthy at EOF `19,222,528`, with no gap, no pending bytes and history skipped. Production counts remain 347 alerts, 0 incidents, 0 notifications and 0 enabled policies.
- **BLOCKED — Wazuh guest availability:** `vmrun list` reports zero running VMs and pinned SSH timed out. The exact-VM guarded start script returned `VM_START=BLOCKED reason=Administrator_required` before a VM command; no RAM samples or VM start occurred in this process.
- The prior 02:51 Agent transport failure still requires a live guest to diagnose. No FIM marker, Wazuh policy, cursor, production database, network, or VM state was changed in this recheck. Overall recommendation remains **NOT READY**.

## Cập nhật nghiệm thu chức năng — 2026-12-25 05:41 UTC

- **PASS — Agent heartbeat:** pinned, CA-verified read-only Manager API reports `cyberlab-windows-host` Agent 001 as `active`, last keepalive `2026-12-25T05:35:55Z`. Root-only guest evidence shows one established TCP/1514 session and an empty accept queue (`0/128`); no restart or identity/firewall change was made. This supersedes the earlier disconnected/backlog observation for current status, but does not explain the transient queue failure.
- **BLOCKED — production Collector generation guard:** production target remains `cyberlab/public`/`cyberlab_app` on loopback with 347 alerts, 0 incidents, 0 notifications and 0 enabled policies. Cursor remains at old generation EOF `19,222,528`; the current source has a new generation, is growing, and the guarded read returned 29 valid JSON records with `gap=true` and zero FIM/syscheck records. No Collector, cursor update, import or marker was run. The source-generation transition must be reviewed before collection resumes.
- **PASS — isolated browser read:** test-only UAT guard verified `cyberlab_test` and schema `m12_test_164f760d21a644baa506437ee4b6ab8a` at revision `20261221_03`; UAT backend/UI were started on loopback with Collector/worker/metrics disabled. Audit (85 UAT rows) and Dashboard (2,408 UAT alerts, one UAT incident) rendered. These are not production alert evidence. Production UI/API were not restarted by this check.
- **NOT RUN:** no event-specific production Dashboard/Notification/Incident/Audit/CSV assertion or local production CSV save; no Narrator speech; no app-mediated VM lifecycle. Owner acceptance remains pending. Recommendation remains **NOT READY**.

## Kiểm tra lại cổng guest — 2026-12-25 04:14 UTC

- **BLOCKED — khởi động Wazuh guest:** owner chạy script guarded từ PowerShell Administrator. Script báo `Available RAM fell below the 4 GiB guest-start gate` và thoát trước `vmrun start`; output không kèm số liệu từng mẫu RAM.
- Không đổi VM power state, Manager/Agent, database/cursor, Collector, policy, alert source, firewall hay network. Không lặp polling RAM.
- Bằng chứng production read-only lúc 04:10 vẫn là 347 alerts, 0 incidents, 0 notifications, 0 policy đang bật; cursor healthy/no-gap tại EOF `19,222,528`, không byte mới. Bằng chứng UAT cô lập Dashboard/Notification/CSV vẫn PASS, nhưng không phải evidence production.
- **Khuyến nghị vẫn NOT READY.** Agent transport, event thật mới và chuỗi downstream production, Narrator, lifecycle qua ứng dụng và owner acceptance còn mở. Không mở M15.

## Xác minh chỉ đọc guest và runtime — 2026-12-25 04:25 UTC

- **PASS — guest hiện chạy:** VMware list đúng `CyberLab-Wazuh`; strict pinned SSH xác nhận Ubuntu 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM với 3.1 GiB available, volume root 54 GiB với 44 GiB available. Lượt này không gửi lệnh start/stop.
- **PASS — Wazuh Manager:** package 4.14.11-1, service active. **FAIL — Agent transport:** API báo Agent `cyberlab-windows-host` disconnected, last seen `2026-12-24T15:49:46Z`; TCP/1514 listener queue đầy `129/128`. Chưa có log root xác định nguyên nhân.
- **BLOCKED — network isolation:** NIC NAT vẫn là default route cùng NIC host-only. Chưa xác minh full egress isolation và không thay đổi firewall/route.
- **PASS — production integrity:** production guard là `cyberlab/public`/`cyberlab_app`, 347 alerts, 0 incidents, 0 notifications, 0 enabled policy. Cursor healthy/no-gap tại EOF `19,222,528`; source đọc 0 byte mới. Không import, không ghi production.
- **PASS — loopback applications:** production API/UI `8000/5173` và UAT API/UI `8014/5177` trả HTTP 200. UAT guard xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, runtime non-superuser. UAT Collector/workers tắt; production Collector, job worker, inventory sync và metrics worker tắt trong lần khởi động.
- **NOT RUN / còn mở:** event FIM production mới và downstream Dashboard/Notification/Incident/Audit/CSV, spoken Narrator, VM lifecycle qua ứng dụng, owner acceptance.
- **Khuyến nghị vẫn NOT READY.** M03 và M04–M06 giữ ACCEPTED; M07–M14 chờ nghiệm thu; M15 chưa mở.

## Functional acceptance update — 2026-12-25 02:51 UTC

- **PASS — isolated UAT target and availability:** read-only verification confirms `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback, distinct non-superuser runtime/migration roles, UI/API bound to `127.0.0.1`, health OK and 78 OpenAPI paths.
- **PASS — current UAT audit workflow:** Dashboard navigation to Audit, structured export-detail rendering, and `report.export` filtering (24 matches; clearing restored 85 records) worked. The 2,408 alert rows and associated notification/incident data are isolated UAT records, not production Wazuh evidence.
- **FAIL — current Wazuh Agent transport:** pinned read-only SSH confirms Manager active and `wazuh-remoted` present, but TCP/1514 is not reachable from the host. The listener queue is full at `Recv-Q=129/Send-Q=128`; Windows `WazuhSvc` is Running. No restart or configuration change was performed.
- **NOT RUN / BLOCKED — live event chain:** no new post-cursor genuine FIM event or event-specific Dashboard/Notification/Incident/Audit/CSV verification was possible while transport is unavailable. Actual Narrator speech and app-mediated VM lifecycle remain NOT RUN.
- **Safety:** UAT database checks used read-only transactions. No production database, Wazuh policy/cursor/source, network setting, or VM state was changed in this acceptance pass. Overall recommendation remains **NOT READY**.

## Current correction — 2026-12-24 15:26 UTC

- Isolated UAT keyboard focus remains **PASS**: the solid `#244eb7` ring measured **7.37:1** against white; the related frontend tests, lint and build passed at the earlier recorded checkpoint.
- The owner later activated the read-only alert mount and approved skipping existing history. The guarded production cursor baseline and one genuine FIM event passed; details and exact alert IDs are recorded below. The Wazuh Manager VM is currently stopped, so this is not a claim that the source is available now.
- Authenticated browser evidence for the real alerts/CSV, incident and notification workflow, Narrator speech, and app-mediated live VM lifecycle remain **NOT RUN/BLOCKED**. Final recommendation remains **NOT READY**.

## Wazuh production continuation — 2026-12-24 15:26 UTC

- Owner confirmed the Wazuh alerts bind mount active with read-only options. After explicit approval to skip existing history, the guarded EOF baseline applied at offset 18,889,025; verification confirmed matching observed EOF, history skipped, no gap and no quarantine.
- The one approved genuine FIM marker was persisted as Wazuh alerts 145 and 146 (levels 5 and 7). The latest read-only production snapshot shows 305 alerts, 0 incidents, 0 notifications and one disabled policy. No migration or legacy history import occurred.
- Production API/UI are healthy (HTTP 200). The Wazuh guest is currently stopped; the latest single host RAM sample was 3.35 GiB, below the 4 GiB guest-start gate. The Collector is enabled but its source is unavailable; its cursor did not rewind and no gap is recorded.
- Authenticated browser detail/CSV evidence, incident and notification workflow, Narrator speech, and app-mediated VM lifecycle remain **NOT RUN**. The current global threshold policy was not enabled, and no extra event or synthetic record was created. M07–M14 remains **NOT READY** and owner acceptance remains pending.

## Browser login accessibility — 2026-12-24 08:55 UTC

- Isolated UAT login page at `127.0.0.1:5177/login`: accessible names/labels and password input semantics pass; Tab and Shift+Tab focus order pass. No credentials or form submission; no DB write.
- Visual focus-ring contrast and Narrator speech remain **NOT RUN**. This does not change the overall **NOT READY** recommendation.

## Recheck cursor/SFTP hiện hành — 2026-12-24 08:42 UTC

- Owner output xác nhận Wazuh Manager chạy, JSON output bật và alert files tồn tại; read-only SSH pinned xác nhận chỗ mount SFTP hiện chưa mount. Adapter trả `source_missing=true`, 0 bytes.
- Production PostgreSQL đọc ở chế độ read-only: `cyberlab/public`, `cyberlab_app`, loopback, revision `20261221_03`, 0 alert/quarantine. Cursor là sentinel ở byte 0 và `degraded/source_unavailable`.
- Đã sửa preflight và service guard để nhận chính xác trạng thái sentinel degraded này; trạng thái nào khác và dữ liệu chưa hoàn chỉnh vẫn bị từ chối. PostgreSQL M07 regression **36/36 PASS**, Ruff/Mypy **PASS**. Database guard production **PASS**; CLI preflight vẫn `BLOCKED` vì nguồn SFTP chưa thấy.
- **Không thực hiện live mutation:** không start mount/Collector, không apply cursor, không bật policy, không tạo marker, không đổi schema hoặc ghi production records. Bước tiếp theo cần owner gửi output chẩn đoán mount/SFTP và phê duyệt rõ việc đặt cursor tới EOF để bỏ qua alert history.
- Wazuh event chain, Narrator spoken acceptance và VM lifecycle qua app vẫn chưa hoàn tất. Khuyến nghị toàn cục vẫn **NOT READY**.

## Cập nhật evidence hiện hành — 2026-12-23 19:50 UTC

- **Wazuh Manager source — PASS, upstream only:** owner-provided read-only console output confirms standalone Manager services are running, `jsonout_output=yes`, `log_alert_level=3`, and both alert files exist. A privileged metadata-only summary found 6,743 valid JSON lines in `alerts.json`; five records reference the approved FIM directory. Four filtered matches reported rule `5402`. No raw alert body was printed. This does not prove Collector ingestion.
- **Collector source visibility — BLOCKED:** the repaired alert bind-mount unit is deliberately disabled/inactive; the pinned SFTP view still cannot see `alerts.json`. Production checkpoint remains the zero-offset `sftp-v3:source-not-created` sentinel. The last read-only DB verification found 0 Wazuh alerts, 0 incidents, and 0 notifications. No history was ingested.
- **Cursor safety — software PASS, live apply pending approval:** `backend/app/tools/wazuh_cursor.py` defaults to read-only preflight and requires explicit `--apply` to set the cursor to verified source EOF, guarded by exact DB target/sentinel, no existing alert/quarantine and the Collector advisory lock. PostgreSQL regression file passed 32/32; targeted Ruff and Mypy passed. The read-only live preflight was blocked while SFTP was unmounted; `--apply` has not run. Owner approval to skip existing history is pending.
- **Runtime — PASS for health only:** production API `127.0.0.1:8000/api/v1/health`, isolated UAT API `127.0.0.1:8014/api/v1/health`, and UAT UI `127.0.0.1:5177/` each returned HTTP 200. Live backend PID/start-time records matched the project PID tracker; no stop or restart was performed.
- **Git — PASS:** branch `feature/final-live-integration` was clean and remote-synchronized at `939be02373bcdd73dcd0124778c49c16325213fb`; the reviewed changes were secret-scanned and no merge occurred.
- **Remaining acceptance:** Browser Admin/Dashboard/keyboard evidence is dated 19:22 UTC and predates the cursor helper; it does not exercise that helper. Narrator spoken output and app-mediated lifecycle on an owner-selected safe VM remain NOT RUN. The genuine event chain through PostgreSQL, Dashboard, Notification, Incident, Audit and CSV remains NOT RUN. M07–M14 remain unaccepted.
- **Recommendation:** **NOT READY**.

## Regression bảo vệ baseline — 2026-12-23 19:54 UTC

- Initial cursor SFTP inspection now fails closed if file size, modification time or first-line generation changes during inspection, preventing a rotate-between-stat-and-hash race from producing an unsafe EOF offset.
- The new fake-SFTP rotation regression passes. Parser/SFTP suite: **33/33 PASS**; PostgreSQL Collector/security suite: **32/32 PASS**; targeted Ruff and Mypy: **PASS**.
- This software fix does not authorize a live cursor write or mount start. Production source visibility, genuine event-chain evidence, Narrator, live VM lifecycle and owner acceptance remain open; recommendation stays **NOT READY**.

## Cập nhật mới nhất — 2026-12-23 17:33 UTC

- **Production target:** read-only guard confirms `cyberlab/public`, runtime `cyberlab_app` via loopback; established schema revision remains `20261221_03`. No migration or fixture copy occurred. Production API health is 200.
- **Collector and source:** Collector is enabled after the guarded owner-run restart; its DB checkpoint remains healthy and advances, and the CA-verified API reports two active agents. The pinned SFTP source still reports `alerts.json` absent after the single approved FIM marker.
- **Attempted event:** a single harmless 57-byte marker was created in the approved Windows FIM directory. No Wazuh alert reached the Collector after about eight minutes. DB counts are 0 alerts, 0 incidents, 0 notifications, 31 audit rows, one disabled temporary policy and two agents.
- **Policy containment:** the approved level-5 auto-incident policy was created, then disabled. Audit contains one successful create and one successful update. The historical row remains disabled; no broad policy is left active.
- **Evidence/status:** Windows elevated diagnostics PASS for Agent service, enrollment state, XML and realtime FIM path; owner Manager status output shows required standalone Manager processing daemons running. The genuine FIM alert assertion is **FAIL/not observed**. Dashboard, notification, incident, alert-audit and CSV assertions for that event are **NOT RUN**. Manager alert-file metadata and output-level configuration still need the owner's read-only sudo output; API `/manager/status` remains denied for least privilege.
- **Remaining acceptance:** owner Narrator speech and a separately selected, safe, app-mediated real VM lifecycle test remain NOT RUN. Git changes remain uncommitted/unpublished, and no M07–M14 acceptance is claimed.
- **Recommendation:** **NOT READY**.

**Recheck at 17:40 UTC:** the alert file remains absent about 15 minutes after the marker; the healthy Collector checkpoint advances but alert/incident/notification counts remain zero. The event-chain status is unchanged.

## Trạng thái hiện hành — 2026-12-23 16:06 UTC

- **Database/runtime:** read-only runtime target `cyberlab`/`cyberlab_app` on loopback `127.0.0.1`, schema `public`; migration role independently verified head `20261221_03`. `security_source_checkpoints` exists with zero `local-manager` rows; production `security_policies` is empty. No migration or DB write occurred.
- **Wazuh Manager and guest:** owner output and current read-only `vmrun list` show the exact approved `dedicated Wazuh VM` VMX running; strict pinned SSH succeeds. Ubuntu 24.04 amd64 reports `wazuh-manager=active`; the fresh CA-verified API query reports Wazuh `4.14.11`, two agents, and `<registered-windows-agent>=active`.
- **Windows Agent:** owner-run wrapper reports Agent `4.14.11-1`, WazuhSvc Running/connected, and FIM only on `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`; MSI was not rerun and no FIM event was created. This is independently re-confirmed by the current Manager API.
- **Guest topology/firewall:** host-only `<WAZUH_MANAGER_HOST_ONLY_IP>` and NAT `<WAZUH_GUEST_NAT_IP>`; default route remains through NAT. Owner-provided interactive `ufw status verbose` confirms active UFW, default deny incoming/allow outgoing, routed disabled, and only source `<WINDOWS_HOST_ONLY_IP>` on `ens193` allowed to guest ports 22, 55000, 1514 and 1515. Windows host-only TCP probes pass and NAT-address probes fail. Inbound restriction is verified; full egress isolation is not, because outbound is allowed and the NAT route remains.
- **Host/app availability:** production UI/API at `127.0.0.1:5173/8000` and isolated UAT UI/API at `127.0.0.1:5175/8012` return HTTP 200; all listeners bind loopback. UAT uses the guarded `cyberlab_test` schema; production Collector and other background workers are disabled.
- **Resource instruction:** the owner explicitly directed us to skip RAM measurement. No further memory measurement was made.
- **Collector source read:** CA-verified API and strict host-key-pinned SFTP both pass. Metadata-only SFTP reports `/var/ossec/logs/alerts/alerts.json` is not yet created and returned 0 payload bytes; no event or application data was written.
- **Genuine event and lifecycle:** Collector production remains disabled. No production checkpoint, alert, incident, notification, or event was written. No live VM lifecycle action was run; both gates remain open.
- **UAT:** isolated `cyberlab_test` UI/API 5175/8012 are available. Chrome is currently on a page unrelated to CyberLab; no UI input was sent. Previously passed role, CSV, simulation, dialog, notification, keyboard and responsive assertions were not repeated. Actual Narrator speech is **NOT RUN**.
- **Regression/security:** Wazuh parser/SFTP tests 32/32 PASS; targeted PostgreSQL Agent/RBAC workflow 1/1 PASS in an isolated schema; Ruff PASS. Current `git diff --check` PASS. No production DB write or app-mediated VM lifecycle action occurred in this refresh.
- **Wazuh version:** deployed and owner-selected Wazuh 4.14.11-1 remains unchanged; no upgrade was performed.
- **Live Wazuh gate:** missing production policy means a FIM add alert (rule 554, level 5) will not auto-create an incident/notification. A min-level-5 policy applies to all alerts at or above 5. Owner approval is required before creating it, enabling Collector, restarting production backend or producing one genuine event.
- **Remaining owner UAT:** listen to Narrator announcements and identify/approve a separate safe VM/action for application lifecycle acceptance. Production event/policy/Collector still require their own explicit approval.
- **Git:** branch `feature/final-live-integration`, HEAD `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 61 candidate paths (38 tracked changes, 23 untracked), zero staged. `origin/main...HEAD` remains 0 behind / 1 ahead. No commit, push, merge, tag or M15. Owner acceptance M07–M14 remains pending.

## Cập nhật hiện hành — 2026-12-23 16:06 UTC

### Wazuh and network evidence

- **PASS — live Wazuh availability:** strict host-key-pinned SSH succeeds; guest is Ubuntu 24.04 amd64; Manager is active. The current CA-verified Manager API query reports two agents and `<registered-windows-agent>=active` at Wazuh `4.14.11`.
- **PASS — network probes:** host-only ports 22, 1514, 1515 and 55000 are reachable; the same ports at the guest's VMware NAT address are not reachable from Windows. The guest still has a default NAT route. `sudo -n ufw status verbose` could not run because interactive sudo is required; effective guest firewall and egress isolation remain unverified.
- **PASS — source metadata only:** pinned SFTP reports `alerts.json` does not exist and returns 0 bytes. No event was generated and the Collector remains disabled.
- Production and isolated UAT services return HTTP 200 on loopback. The owner instructed skipping RAM measurement; no RAM was measured in this refresh.
- Owner's latest `vmrun list` output and independent host/guest recheck agree that the exact Wazuh VM is running. No restart was issued.

## Cập nhật trước đó — 2026-12-23 15:53 UTC

- At this earlier check, the owner-run Agent wrapper reported connected but the Manager guest was stopped; that state was later superseded by the 16:00 pinned SSH and API check.
- The earlier `vmrun`/service start attempt failed from a non-elevated process; later guest availability does not change the fact that the attempt made no VMX, network, database or service configuration changes.
- Production and UAT HTTP health checks are PASS on loopback (`5173/8000` and `5175/8012`). Production DB's last read-only guard remains at `20261221_03`; no production policy, checkpoint, alert or event write occurred.
- The owner instructed skipping RAM measurement. This does not imply production event/policy approval, VM lifecycle acceptance, Narrator completion, Git publication or milestone acceptance. Recommendation remains **NOT READY**.
- UAT review found no Playwright/Cypress E2E harness in the frontend; no dependency was installed. Existing Browser PASS evidence remains dated and intact; the current UI was not manipulated because Chrome is open on an unrelated page.

## Cập nhật trước đó — 2026-12-23 10:47 UTC

- **PASS — Windows Wazuh Agent:** owner-run wrapper confirms `4.14.11-1`, service Running/connected, verified partial installation reused without rerunning MSI, and FIM limited to `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. The other named telemetry/response modules are disabled. No test event was generated.
- **PASS — independent Manager check:** a fresh read-only API call using the configured CA bundle confirms Manager `Wazuh v4.14.11`, two agents, and `<registered-windows-agent>=active`.
- **PASS — focused regression:** Wazuh parser 32/32; Wazuh deployment/helper suite 40 passed + 23 subtests; Windows Agent configuration and diagnostic PowerShell regression scripts PASS.
- **PASS — current loopback availability:** production API/UI and UAT API/UI all returned HTTP 200; production OpenAPI contains 78 paths. Pinned SFTP metadata-only read returned zero file/payload bytes; no genuine alert is available yet.
- Host available RAM is 2.83 GiB at the latest sample; no additional VM was started. The existing Manager guest remains in service. Guest UFW policy still needs a privileged read-only `sudo ufw status verbose`; full guest isolation is not claimed.
- **Open owner gates:** one genuine production FIM event plus production Collector/policy and downstream DB/UI writes require explicit approval; actual Narrator speech needs an owner listener; VM lifecycle requires a named safe VM/action and sufficient headroom. Git remains uncommitted/unpublished and no M07–M14 acceptance is claimed. Recommendation stays **NOT READY**.
- **PASS — DB target and least privilege:** runtime role `cyberlab_app` was correctly denied `alembic_version` read (SQLSTATE 42501) inside a read-only transaction. The separate guarded migration-role read confirmed `cyberlab` / `public`, revision `20261221_03`, zero policy rows and zero `local-manager` checkpoints. No grant or data change was made.

The historical snapshots below retain their original timestamps. Where they conflict with this section or newer timestamped evidence, this current section takes precedence.

## Snapshot lịch sử

**Cập nhật trạng thái hiện hành — 2026-12-21 13:45 UTC:** production `cyberlab` được xác minh chỉ đọc ở Alembic head `20261221_03`; API/UI production trả HTTP 200, OpenAPI trên API 8000 có 78 path. UI/API UAT cũ trên 5174/8011 cũng trả 200 nhưng backend chỉ có 66 path; không dùng cặp này cho current-source UAT. Cả bốn listener chỉ bind `127.0.0.1`. PostgreSQL service đang Running; host còn 3.78 GiB RAM khả dụng. Ubuntu guest do owner mở chưa có guest-side OS/resource/network/SSH identity evidence; TCP/22 và 55000 từ host trước đó đều đóng. Wazuh chưa cài; Manager/Agent 4.14.11 SHA-512 khớp sidecar chính thức nhưng chữ ký GPG chưa xác minh. Genuine event chain, VM lifecycle qua ứng dụng, screen-reader speech và owner acceptance chưa hoàn tất. **NOT READY FOR FINAL ACCEPTANCE.**

Đoạn snapshot dài ngay dưới đây được lập lúc 08:05 UTC; các kết luận production/runtime cũ trong đó đã được cập nhật tại các mục có timestamp mới hơn.

## Cập nhật Wazuh live gate — 2026-12-22 03:05 UTC

- Production database remains at previously verified Alembic head `20261221_03`; this continuation did not connect for writes or run migrations. Existing cyberlab/cyberlab_test contents were not changed.
- Owner-provided read-only guest facts confirm Ubuntu Server 24.04.5 amd64, root LV 55 GiB with 48,322,830,336 bytes available, NAT + host-only VMnet1 and no bridge. NAT egress remains enabled; full egress isolation is not claimed.
- Local Wazuh deployment preflight, 20/20 bootstrap tests, PowerShell parsing, Bash syntax, private-key ACL helper and high-confidence secret scan passed. No Manager/Agent package was installed and no Manager/Collector service started. Guest authentication remains blocked; no credential from chat was replayed.
- Genuine Wazuh event, production ingestion, notification/incident/audit/CSV event evidence, live VM lifecycle and owner acceptance remain **NOT RUN/BLOCKED**. Recommendation remains **NOT READY**.

Working tree đã khép GAP-04 VM restart và GAP-05 asset groups/tags ở software layer trong schema PostgreSQL test cô lập. Lần regression gần nhất: backend **167 passed + 13 subtests**, frontend **60/60**, strict full-source typecheck, lint, production build (1,619 modules), Ruff, MyPy 94 source files và migration `--target test` lên head `20261221_03` đều PASS; còn một Starlette/httpx deprecation warning. Compileall mặc định bị Windows WinError 5 khi replace bytecode hiện có, nhưng compileall với cache ngoài source PASS. Production `cyberlab` vẫn `20261219_02`, chưa có bảy relation mới, cột `assets.group_id` hoặc constraint restart. RC r14/r6 và r15-final cũ. RC r17 local đã được đóng gói với 411 source files, manifest 411 hash và 0 custom high-confidence secret matches; tất cả hash trong archive khớp. Sau khi đóng gói có chỉnh sửa docs-only trong báo cáo tích hợp, nên r17 chưa chứa bản cuối các báo cáo đó; source code/configuration không đổi. GET/OPTIONS live probes trên 5173/5174/8000/8011 trả 200; API runtime vẫn thiếu current-source routes. Wazuh 5.0 yêu cầu tối thiểu 8 GiB/4 CPU cho riêng Manager; Wazuh 4.14.11 có mức Manager-only tối thiểu 2 GiB/2 CPU, khuyến nghị 4 GiB/8 CPU và cần 20 GB trống ở `/var/ossec` trước lần khởi chạy đầu. Guest metadata 4 GiB/2 vCPU chỉ đạt mức tối thiểu; guest OS/storage/isolation chưa xác minh và chưa có genuine event chain. Browser UAT current-source còn thiếu screen-reader speech evidence. Các cổng production migration, service deployment, guest/Wazuh, real VM lifecycle và owner acceptance vẫn mở. Hệ thống chưa đủ điều kiện live-ready hoặc final acceptance.
## Recheck chỉ đọc — 2026-12-21 08:05 UTC (lịch sử, được cập nhật sau)

- `cyberlab` được guard qua kết nối loopback, revision `20261219_02`; working-tree head là `20261221_03`. Exact row counts và privilege facts được kiểm tra trong transaction read-only; evidence local được Git ignore. Không đọc row payload, không ghi DB.
- Runtime DB role vẫn non-superuser, không có memberships/object ownership/schema CREATE hoặc audit UPDATE/DELETE. Bảy relation mới và `assets.group_id` chưa có; production migration còn là gate riêng.
- Host RAM 4.31/15.19 GiB; thấp hơn guest-start threshold 6 GiB. Không khởi động guest, cài Wazuh, thay đổi mạng hay tạo alert thật.
- Working tree có 93 candidate paths, 0 staged. High-confidence secret scan không có match; `git diff --check` PASS. Production backup đã xác minh ở private directory: SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`, `pg_restore --list` 320 entries và data-stream validation PASS. Không restore/migrate.
- Production backend/frontend vẫn là process cũ; PID tracker khớp 8000/5173. Chưa restart. Migration, controlled restart và Git publication chờ approval riêng.

## Hậu kiểm chỉ đọc — 2026-12-20 23:03 UTC

- PostgreSQL service Running/Automatic; UI 5173/5174 và API 8000/8011 trả HTTP 200 qua loopback. VMware/VirtualBox running lists rỗng; không có Windows Wazuh service.
- RAM trống 5.90/15.19 GiB lúc 23:01 UTC, dưới ngưỡng guest-start 6 GiB; ba CPU samples một giây lúc 23:03 UTC: 3.7%, 3.1%, 4.5% (mean 3.8%). Không bật guest.
- Vendor docs hiện hành đặt mức tối thiểu cho riêng Wazuh Manager 5.0 là 4 CPU core/8 GB RAM; guest 4 GiB không đạt. Wazuh 4.14.11 vẫn chỉ là ứng viên chưa có sizing Manager-only được công bố và chưa live-tested. Xem [Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) và [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html).
- Phê duyệt Git cho đúng 17 file/2 commits đã được đối chiếu với `5e837f3` và `406a802` trên `origin/feature/m07-wazuh`; remote tip là `406a802`, tree bằng HEAD `2829c97`. Working tree hiện có 93 path-diffs chưa commit, nội dung không phải exact patch đã duyệt; zero staged. Không commit/push tập này.

Lần đo tài nguyên/liveness cuối lúc 23:12 UTC: RAM trống 5.87/15.19 GiB, CPU trung bình 2.6% qua ba mẫu một giây, C: 22.50 GiB/D: 127.62 GiB; PostgreSQL Running; bốn UI/API health/login checks vẫn HTTP 200. Guest vẫn dưới 6 GiB gate.

Kết luận tiếp tục là **NOT READY** cho tới khi production migration/deployment có approval riêng, guest và Wazuh được xác minh/triển khai, genuine event chain và các acceptance còn mở có bằng chứng.

## Recheck chỉ đọc — 2026-12-21 07:37 UTC

- Host: 5.70/15.19 GiB RAM trống; C: 22.71 GiB/D: 127.62 GiB trống. PostgreSQL service Running; listener app và DB chỉ ở loopback; 5173/5174 login và 8000/8011 health đều HTTP 200. VMware/VirtualBox running lists rỗng; Wazuh Windows service count 0.
- Production schema parity **FAIL**: `python -B -m app.tools.db_migrate --verify-head` exit 1. Đã xác nhận riêng bằng SQLAlchemy transaction read-only có `SET TRANSACTION READ ONLY` và rollback, target `cyberlab` tại `127.0.0.1:5432`, revision thực tế `20261219_02`; working-tree head vẫn `20261221_03`. Không chạy migration.
- Runtime source parity **FAIL**: OpenAPI hiện hành trên 8000/8011 đều 66 paths, thiếu `/api/v1/networks`, `/api/v1/monitoring/history` và Admin reset route. Health 200 không chứng minh current-source deployment.
- RC r17 được tạo từ snapshot 411 file project + manifest, toàn bộ 411 archive hashes khớp, custom high-confidence secret scan 0; SHA-256 `9b1f51ae760a77826724381f78704be09805eebd80bd5068fc5d95b43f5aaa3e`. Archive nằm trong Git-ignored `logs/releases`, chưa deploy/publish. Báo cáo này được cập nhật sau lúc đóng gói; không có code/config changes sau snapshot.
- Working tree có 93 path-diffs, 0 staged. Hai commit thuộc approval 17-file đã tồn tại trên remote; không commit/push diff mới.

## Nghiệm thu phần mềm

| Nhóm | Kết quả | Bằng chứng |
|---|---|---|
| Dashboard alert/incident/source consistency và RBAC | PASS trong isolated PostgreSQL | Source audit thấy `/api/v1/dashboard` dùng `dashboard_security_summary` + `security_source_snapshot`; repository aggregate đọc `SecurityAlert`, không đọc `LegacyAlert`. `test_dashboard_uses_collector_alerts_incidents_and_source_state` gọi collector persistence thật (`persist_collector_batch`) rồi so dashboard/alerts/status, severity/time buckets, source health/timestamp, incident totals và notification persistence; `test_dashboard_hides_security_aggregates_without_summary_permission` phủ permission boundary. Full PostgreSQL suite đã PASS; production untouched |
| Admin password reset | PASS trong isolated PostgreSQL và frontend contract | Revoke session, password hash, audit redaction và non-admin/short-password cases |
| VM unregister | PASS trong isolated PostgreSQL | Archived record, provider unchanged, active/uncertain job conflict, audit, RBAC và repeat-not-found |
| Resource history | PASS trong isolated PostgreSQL/source tests | Bounded API, persistence model/service/repository, opt-in sampler và migration graph; production chưa migrate |
| Network/interface/IP inventory | PASS trong isolated PostgreSQL và Admin Browser UAT | PostgreSQL native CIDR/INET, migration constraints/grants, CRUD, RBAC, audit, CIDR/IP conflict guards; 4 targeted cases PASS; UI tạo network/interface/IP, sửa network, hủy delete và lưu PostgreSQL thành công |
| Audit UI cho network entities | PASS sau sửa | Entity filter hỗ trợ `network`, `network_interface`, `ip_address`; action labels bao phủ create/update/delete; regression test frontend được thêm và chạy |
| Backend suite | **167 passed, 13 subtests passed, 0 failed**, 1 deprecation warning | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` |
| Frontend tests | **60/60 passed** | `npm test --prefix frontend` |
| JavaScript/JSX typecheck | PASS toàn frontend | `npm run typecheck --prefix frontend` |
| Frontend lint | PASS | `npm run lint --prefix frontend` |
| Production build | PASS, Vite 6.4.6, 1,619 modules | `npm run build --prefix frontend` |
| Backend Ruff | PASS | `ruff check app migrations tests` |
| Backend Mypy | PASS, 94 configured source files | `cd backend; .\.venv\Scripts\mypy.exe app` |
| Compileall | **BLOCKED** mặc định bởi Windows WinError 5 khi replace `.pyc`; **PASS** với cache ngoài source | `cd backend; .\.venv\Scripts\python.exe -B -X pycache_prefix=.cache\python-bytecode -m compileall -q app migrations` |
| Alembic graph/migration | PASS, một head `20261221_03`; chain `20261219_02 → 20261221_01 → 20261221_02 → 20261221_03`; isolated test schema được migrate tới head và tự cleanup | `cd backend; .\.venv\Scripts\python.exe -B -m app.tools.db_migrate --target test` |
| Dependency environment | PASS | `pip check`: no broken requirements; FastAPI 0.168.1, SQLAlchemy 2.0.59, Pydantic 2.14.4, Psycopg 3.3.10, Alembic 1.20.1, Paramiko 5.1.0. Node 24.14.0/npm 11.9.0; `npm ls --depth=0` PASS. Existing isolated `npm ci` evidence used unchanged lockfile; no new install was needed because dependencies did not change |
| Release package currentness | PASS — r17 package integrity; BLOCKED — exact final docs snapshot | `logs/releases/cyberlab-m00-m14-final-integration-rc-20261221-r17-final.zip`, 411 source files + manifest (412 entries), all 411 hashes verified, 0 high-confidence secret matches, SHA-256 `9b1f51ae760a77826724381f78704be09805eebd80bd5068fc5d95b43f5aaa3e`. The package predates the latest docs-only reporting edits; code/config are unchanged. Not deployed or published. Repackage only if an exact current-docs artifact is needed |
| Secret review | PASS — custom high-confidence secret/path scan | Quét toàn bộ 93 candidate paths hiện tại (70 tracked modifications, 23 untracked): 0 private-key, credential-URL, GitHub/AWS/Slack token hoặc machine-specific user/workspace path hits. `gitleaks` không được cài đặt; đây là custom pattern scan, không phải kết quả của `gitleaks`. |

`npm ci` đã PASS trước đó trên bản sao frontend cô lập bằng lockfile hiện tại: 180 packages added, lockfile unchanged. Lần cập nhật này chỉ thêm test command, không đổi dependency/lockfile; các trạng thái trên là software evidence, không thay thế browser/live gates.

## Nghiệm thu live

| Assertion | Kết quả | Lý do / bước còn lại |
|---|---|---|
| PostgreSQL service, loopback, DB roles | PASS cho read-only inspection | Read-only migration-role query tại 21:50 UTC xác nhận `cyberlab`, 18.7, `127.0.0.1/32`, revision `20261219_02`; `cyberlab_app` không superuser/CREATEDB/CREATEROLE/CREATE schema/audit UPDATE/DELETE. Production DB không bị ghi |
| Source/runtime/database synchronization | BLOCKED | Production `20261219_02`; local head `20261221_03`; bảy relation mới, cột `assets.group_id` và constraint restart chưa áp dụng. Ports 8000/8011 dùng process/source cũ và không công bố các endpoint mới. RC r6 stale, chưa deploy. Theo yêu cầu gần nhất, cần duyệt gói backup/migration/rollback trước lần chạy production |
| Login/session/network CRUD trên source mới | PARTIAL PASS | Isolated UAT lịch sử trên `5175/8012` và schema ngẫu nhiên `cyberlab_test`: Admin network/interface/IP CRUD safeguards và audit, cùng Analyst navigation/denied `/users`/allowed Reports/Profile PASS. Các lượt đó chạy trước migration head `20261221_03`; Browser UAT chưa được lặp lại với code/head hiện tại. Operator/Viewer current-source, User CRUD và phần còn lại vẫn NOT RUN. Process/schema riêng của lượt retest đã được dọn; pre-existing `5174/8011` được giữ nguyên |
| VMware/VirtualBox real lifecycle qua CyberLab | NOT RUN | Không gửi power command; cần exact VM target và scoped approval |
| M01 guest routes/isolation | BLOCKED | Chưa có guest OS/session evidence; VM metadata không chứng minh route/egress thực tế |
| Wazuh Manager/Agent/Collector | BLOCKED | Host service chưa có; guest facts/SSH identity/isolation, CPU/RAM capacity và exact deployment approval còn thiếu |
| Genuine benign alert → notification → incident → audit → CSV | BLOCKED | Chưa có agent/source; tuyệt đối không tạo record giả để lấp evidence |
| Screen-reader speech | NOT RUN | Chưa có screen-reader/audio evidence; cần owner nghe thực tế hoặc tool phù hợp |
| Owner UAT và final acceptance | PENDING | Owner chưa nghiệm thu M07–M14 |

## Lỗi đã xử lý

- Dashboard dùng nguồn persisted security alert và incident nhất quán, có permission-filtered aggregate.
- Bổ sung password reset an toàn cho Admin, revoke session và không đưa password vào audit.
- Bổ sung VM unregister chỉ archive dữ liệu CyberLab; active jobs bị chặn và provider VM không bị tác động.
- Bổ sung historical resource metrics với schema append-only, bounds, giới hạn truy vấn và sampler tắt mặc định.
- Bổ sung end-to-end PostgreSQL network/interface/IP inventory với CIDR/INET, Admin/Operator permission, strict address validation, audit và delete/conflict guards. Chỉ có inventory record, không thay network thật.
- Regression của unregister test ban đầu không commit fixture state của lifecycle job; fixture được sửa bằng transaction boundary phù hợp và targeted test/full suite PASS. Không có lỗi production DB.
- Lệnh Alembic đầu tiên không truyền config path nên báo thiếu `script_location`; chạy lại bằng `-c migrations\alembic.ini` cho kết quả graph đúng. Không có migration nào được thực thi lên production.

## Rủi ro và quyết định còn chờ

1. Production source và database schema lệch working tree; migration mới nhất cần backup đã xác minh và approval exact target/revision. Checkpoint phải giữ nguyên row counts dữ liệu nghiệp vụ; chỉ cho phép permission `networks:manage` tối đa +1 và role-permission admin/operator tối đa +2 theo migration `20261221_02`. Chi tiết backup, revision, verification và forward-only rollback ở `LIVE-INTEGRATION-RESULTS.md`.
2. Không còn quyết định kiến trúc về asset groups/tags hoặc restart để hỏi lại; cả hai đã triển khai và kiểm thử trong schema test cô lập. Migration và deployment production vẫn là gate riêng.
3. Latest host snapshot at `2026-12-20 21:51:25 UTC` has 5.50 GiB free/15.19 GiB, below the 6 GiB guest-start preflight; D: has 127.63 GiB free. VMware and VirtualBox each report zero running VMs; no Wazuh Windows service exists. Current docs list 4.14.11 as latest 4.x, while 5.0 requires Indexer credentials/certificates and changes paths/architecture. The 4.14 Server guide still leaves the Manager + Agent without Filebeat/Indexer topology unverified; quickstart sizing is all-in-one, not Manager-only. Package signature/hash were not verified because GPG/GPGV are unavailable. Ubuntu guest 4 GiB/2 vCPU remains unvalidated for the proposed Manager workload. Temporary 5175/8012 processes are stopped; pre-existing 5174/8011 were retained.
4. Git checkpoint chưa tạo cho 93 working-tree path-diffs (70 tracked modifications, 23 untracked; 0 staged). Phê duyệt 17 files/2 commits/push `feature/m07-wazuh` đã được đối chiếu; hai commit cùng 17-path diff đã nằm trên remote. Working-tree content hiện tại không phải patch được duyệt (một số filenames có thể trùng); không stage/commit/push. Không force-push, merge main, rewrite history hoặc tạo tag.

## Kết luận

Software regression và current-source Browser UAT đã có các PASS được ghi trong [BROWSER-UAT.md](../m11-m14/BROWSER-UAT.md). Production source/schema parity hiện PASS theo xác minh chỉ đọc mới nhất; các checkpoint trước về mismatch được giữ làm lịch sử. Dự án vẫn **NOT READY FOR FINAL ACCEPTANCE** vì guest facts/SSH trust, Wazuh live deployment, genuine alert chain, real VM lifecycle và screen-reader speech còn thiếu bằng chứng; owner acceptance M07–M14 còn pending. Xem [MVP-GAP-REGISTER.md](MVP-GAP-REGISTER.md), [LIVE-INTEGRATION-RESULTS.md](LIVE-INTEGRATION-RESULTS.md) và [RESUME.md](RESUME.md).

## Cập nhật nghiệm thu live — 2026-12-21 12:27 UTC

> Phần này thay thế các kết luận cũ về trạng thái source/schema production, current-source Browser UAT và guest power state. Lịch sử kiểm tra trước đó vẫn được giữ.

- **Production sync:** giữ PASS theo lần kiểm tra read-only 11:39 UTC: production `cyberlab` và source/runtime đã ở head `20261221_03`; không migrate hoặc restart lại.
- **Current-source Browser UAT:** PASS cho các kiểm thử thực thi trong schema disposable `cyberlab_test` tại `20261221_03`. Admin/Analyst/Operator/Viewer và các workflow UAT nêu trong `BROWSER-UAT.md` được kiểm tra. Login race đã sửa; sau sign-in Admin tới Dashboard ngay.
- **Frontend regression:** `npm test` 61/61 PASS; lint, full JSX/JavaScript typecheck, production build (1,619 modules) PASS.
- **Host/guest:** host 3.34/15.19 GiB RAM free sau khi dừng đúng hai UAT processes do agent khởi chạy. Một VMware guest do owner mở vẫn đang chạy. VMX ghi 4 GiB/2 vCPU, NAT + VMnet1; console hiện lock screen kiểu Windows mặc dù VM label là `Ubuntu 64-bit`. OS/guest facts còn chưa xác minh. Không start/stop/reconfigure VM.
- **Wazuh:** 5.0 Manager docs require Ubuntu 24.04/26.04, 8 GiB RAM/4 CPU and Indexer credentials/certificates; guest metadata does not meet this. For 4.14.11, the official Manager-only floor is 2 GiB/2 CPU, recommendation 4 GiB/8 CPU, plus 20 GB free at `/var/ossec` on first start. Guest OS and storage/headroom remain unverified. Manager and Agent 4.14.11 package SHA-512 values matched the official sidecars; GPG signature and SSH trust are unverified. No package was installed and no alert was fabricated.
- **Kết luận:** **NOT READY FOR FINAL ACCEPTANCE**. Guest facts/isolation và SSH identity **BLOCKED** chờ owner truy cập guest; Wazuh install/source và genuine event pipeline **NOT RUN** chờ supported plan và scoped approval; real VM lifecycle và spoken screen-reader acceptance **NOT RUN**; owner acceptance M07–M14 **PENDING**. M03/M04–M06 vẫn ACCEPTED. Không commit/push, merge, tag hoặc mở M15.

Evidence chi tiết: [BROWSER-UAT](../m11-m14/BROWSER-UAT.md), [OWNER-UAT](../m11-m14/OWNER-UAT.md), [LIVE-INTEGRATION-RESULTS](LIVE-INTEGRATION-RESULTS.md), [MVP-GAP-REGISTER](MVP-GAP-REGISTER.md).

## Runtime/production recheck — 2026-12-21 13:45 UTC

- PostgreSQL Windows service đang Running. Lệnh read-only `backend\.venv\Scripts\python.exe -B -m app.tools.db_migrate --verify-head` xác nhận `cyberlab` ở head `20261221_03` (**PASS**); không migration hoặc ghi row.
- GET UI/API trên cặp 5173/8000 và 5174/8011 đều trả HTTP 200. OpenAPI production 8000 có 78 path; API UAT cũ 8011 có 66 path. Bốn listener chỉ bind `127.0.0.1`; giữ nguyên các process hiện hữu.
- RAM host khả dụng 3.78 GiB. Không dừng process hay VM để giải phóng thêm tài nguyên.
- Exact-target UAT DB guard gần nhất xác nhận `cyberlab_test`, runtime/migration roles riêng và non-superuser; schema UAT cũ ở `20261219_02`. Không có DB write trong lần kiểm tra này.
- Guest-side Ubuntu facts và SSH host-key identity vẫn thiếu. Wazuh chưa cài; không thay service, network, firewall, VM state hoặc Git history.

## Git/resource hygiene recheck — 2026-12-21 13:50 UTC

- Branch `feature/final-live-integration`, HEAD `bcc9ca135613831267b81edbfb3e8b52105a03aa`; working tree có 19 path thay đổi, 0 staged. `git diff --check` và cached diff check PASS; high-confidence secret-pattern scan có 0 match. Không commit hoặc push.
- Đã thử dọn đúng hai DEB task-created trong `%TEMP%` (656,101,228 bytes tổng), nhưng host policy từ chối lệnh trước khi chạy. Cả hai file vẫn còn ngoài repository; không dùng cách lách policy.

## Guest console follow-up — 2026-12-21 13:53 UTC

- Read-only capture of the owner-opened VMware window shows a desktop background, not a terminal or OS/resource facts. No VM input or authentication was sent; guest facts remain outstanding.
- No `gpg`/`gpgv` or Python OpenPGP module was found in checked locations. Signature verification remains NOT RUN; no verifier was installed.

## Cập nhật cổng guest/Wazuh — 2026-12-21 12:41 UTC

- Official Wazuh 4.14.11 documentation resolves the earlier sizing gap: standalone Wazuh Manager minimum is 2 GiB RAM/2 CPU; recommended is 4 GiB/8 CPU. Its first start needs at least 20 GB free on the `/var/ossec` volume. The all-in-one recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB. The owner's VM metadata (4 GiB/2 vCPU) meets only the Manager minimum; guest free disk/RAM and OS remain unknown.
- One VMware VM is running under owner control and no VirtualBox VM is running. Host available RAM was 4.01 GiB in the latest point-in-time sample. Desktop automation could not activate the VMware window twice; no guest input was sent. This does not change the guest facts blocker.
- Wazuh 4.14.11 SHA-512 package checks **PASS**; GPG signature, SSH host-key pin, guest routes/listeners/isolation, installation and genuine FIM path remain NOT RUN/BLOCKED. No Wazuh/SSH/network/DB or VM power change was performed. M07–M14 remain pending; no owner acceptance or M15 work is claimed.

## Guest service reachability — 2026-12-21 12:51 UTC

- VMware Tools returned a guest address, withheld from logs. Host-origin TCP connect checks to ports 22 and 55000 returned closed. No credentials or application payloads were sent. These results show host reachability is unavailable for SFTP/API at this time; package presence and loopback-only guest service state remain unverified.
- The source adapters require pinned SSH host-key trust and verified HTTPS CA. Both remain unconfigured and closed; no bypass, SSH install, firewall change or service start was attempted. Guest OS/route/isolation blocker remains open.

## Wazuh installer checkpoint — 2026-12-21 16:04 UTC

The dedicated `dedicated Wazuh VM` VM's PCIe error was corrected and the Ubuntu Server 24.04.5 installer booted successfully. RAM remained 4.67 GiB or higher after startup. The installer is paused for owner account/password entry and confirmation of the new 60 GB virtual disk; no OS disk install or Wazuh package install has occurred. Agent 4.14.11 embedded signature/member verification is now PASS. Wazuh Manager/Agent runtime, SSH trust, genuine event pipeline and owner acceptance remain NOT RUN/BLOCKED. Final recommendation stays **NOT READY FOR FINAL ACCEPTANCE**. M03/M04–M06 remain accepted; no production DB operation, other VM operation, Git write, merge, tag, or M15 work occurred.

## Ubuntu Server and current live gate — 2026-12-21 16:20 UTC

- Owner-visible console confirms Ubuntu Server 24.04.5 LTS x86_64 booted to a logged-in shell. It is intentionally headless; CyberLab remains the management GUI.
- Host read-only checks confirm TCP/22 reachability via VMware NAT and VMX NAT + VMnet1 with no bridge. WSL OpenSSH host key matched the cloud-init key in the owner screenshot and is pinned in a local file outside Git. No client key or authenticated SSH session was used.
- Guest login banner reports a 27.86 GB `/` filesystem against a 60 GiB VMDK; exact free bytes and partition layout are still NOT RUN. Guest RAM/routes/listeners/VMnet1 address/isolation are also NOT RUN. Latest host RAM sample is ~2.71 GiB free.
- No Wazuh package, service, firewall rule, database write or existing-VM operation occurred. Manager-only runtime, API/SFTP, separate supported Agent, genuine event chain, real lifecycle acceptance and spoken screen-reader evidence remain BLOCKED/NOT RUN. No M15, merge or owner acceptance is claimed.
## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Current Wazuh integration status — 2026-12-22 02:25 UTC

- **Recommendation: NOT READY for final live acceptance.** The local Manager bootstrap and API gateway are prepared and covered by 17 passing tests, but neither is installed on the guest.
- Host resources were sampled once: 2.28/15.19 GiB RAM free, 27% average CPU load, D: 115.3 GiB free; the dedicated Wazuh guest was the only running VM.
- Pending evidence: guest-authenticated Manager installation/service startup, live API TLS and blocked-route checks, read-only SFTP restriction, Collector and database ingestion, a genuine FIM alert through the full UI/audit/export path, Agent selection/enrollment, and outstanding Browser UAT.
- No production or test database, other VM, network configuration, Git history, or Wazuh package/service was changed during this checkpoint. No M15 work or owner acceptance is claimed.
- A read-only SSH attempt with the locally pinned host key and management key was rejected (`Permission denied`); no password was used, and no authenticated guest command was run. Use interactive Ubuntu prompts for the next installation attempt.

## Wazuh live read-only follow-up — 2026-12-22 04:42 UTC

- A later configured, read-only Wazuh API/SFTP client smoke now succeeds; it supersedes the earlier no-authentication/no-service statements above. API verified Manager 4.14.11 and built-in agent `000:active`. Pinned SFTP returned bounded metadata only and skipped pre-existing alert history.
- Production `cyberlab` remains at `20261221_03` and was not written. The Collector worker remains disabled. Therefore no genuine FIM event or alert → PostgreSQL → dashboard/notification/incident/audit/CSV chain has been accepted.
- Final recommendation remains **NOT READY**. M07–M14 remain pending owner acceptance; M03–M06 remain accepted. No M15 work or Git publication occurred.

## Genuine isolated Wazuh event update — 2026-12-22 05:44 UTC

- **PASS:** Wazuh Manager 4.14.11-1 on the dedicated Ubuntu 24.04.5 guest emitted a genuine, benign Manager-local FIM event. The host Collector read it using verified API TLS and strict pinned SFTP; alert 562/rule 554 reached only the isolated `cyberlab_test` schema. Dashboard, alert detail, incident linkage, notification, auto-create audit and alert/incident CSV APIs passed.
- **FIXED:** year-9999 `lastKeepAlive` from built-in agent `000` previously caused timestamp decode errors on joined API reads. It now maps to unknown. Targeted backend/Wazuh/PostgreSQL tests **59 passed**; Ruff and py_compile passed.
- **CLEANUP PASS:** test policy disabled, only the known FIM test marker removed, original Manager config restored to its verified hash, Manager active after restart, and temporary UAT ports 8012/5175 stopped.
- **BLOCKED:** no external Windows Agent (needs elevated Admin install plus a separately approved host-only enrollment/transport allowlist); no production ingest/notification workflow (needs exact production one-event approval); no approved live VM lifecycle action. **NOT RUN:** spoken screen reader. M03–M06 remain accepted; M07–M14 owner acceptance remains pending. **NOT READY** for final acceptance.

## Controlled runtime sync — 2026-12-22 05:58 UTC

The current local source was loaded by the approved controlled backend/frontend restart. Startup's DB and least-privilege checks passed; production remained at `20261221_03`. Production and existing UAT UI/API health checks returned 200, with loopback-only listeners. The production Collector remains disabled. The source changes are uncommitted, so this does not establish a release checkpoint, production Wazuh event chain, or owner acceptance. Final recommendation remains **NOT READY**.

## UAT cleanup status — 2026-12-22 06:01 UTC

The older repository-managed UAT backend/frontend on ports 8011/5174 remain running. The host rejected the guarded stop request before execution, so no process changed. Production ports 8000/5173 remain healthy; test data was retained. Final handover must list owner-authorized shutdown of these exact UAT processes as pending cleanup. This does not alter the **NOT READY** acceptance recommendation.

## Current Wazuh package and endpoint gate — 2026-12-22 06:06 UTC

- The deployed Manager remains the tested, owner-selected `4.14.11-1` build. Official dedicated 4.14.12 release notes and package table now expose 4.14.12, while the main 4.x release index still lists only through 4.14.11. Treat the upstream index as stale/inconsistent; do not claim 4.14.11 is latest. The 4.14.12 package signature and CyberLab Collector regression are unverified and no live upgrade was run.
- Wazuh 5.0 requires a new Indexer-backed topology and higher Manager resources than this guest's 4 GB/2 vCPU. It is outside this approved Manager-only baseline.
- Read-only Windows preflight at 06:06 UTC confirmed the active token is not Administrator and no Wazuh/OSSEC service exists. Installing/enrolling the separately signed 4.14.11 Agent still needs owner-provided elevated PowerShell; no UAC bypass or package install was attempted.
- The final acceptance recommendation remains **NOT READY** until the external Agent, scoped production event, real VM lifecycle, screen-reader, and owner UAT gates are resolved.

## Read-only infrastructure refresh — 2026-12-22 06:18 UTC

- Guest Manager remains active on Ubuntu Server 24.04.5; pinned SSH confirms guest resources and host-only/NAT topology. UFW is active with inbound default deny and only host-only SSH/22 plus API gateway/55000 allows. Host-only port probes match that policy; NAT ingress is blocked. Manager/1514 remains filtered and enrollment/1515 has no listener.
- Host has 2.82 GiB available RAM, 21% sampled CPU load and 112.66 GiB free on D:. The production and older UAT UI/API endpoints returned 200. No additional workload, service, VM, database, firewall or application change was made.
- The dedicated guest and Manager checks improve the evidence for GAP-10/GAP-14 but do not satisfy separate endpoint enrollment, production event, VM lifecycle, spoken screen-reader, durable Git checkpoint or owner acceptance. Final recommendation stays **NOT READY**.
## Current final-integration gate — 2026-12-22 15:27 UTC

**Recommendation: NOT READY for final M07–M14 owner acceptance.** Manager 4.14.11-1 is active and isolated Manager-local genuine FIM-to-`cyberlab_test` evidence remains valid. Current-source Browser UAT role/session checks and the post-login fix pass. Remaining gates are not software passes: Windows Agent installation/connection (elevation, guest sudo, 1514/1515), a separately approved genuine production event, spoken Narrator verification, selected-VM lifecycle approval and owner acceptance. Production database was not written, migrated, or populated from UAT.

## Read-only final gate refresh — 2026-12-22 15:44 UTC

- **PASS:** one Wazuh guest remains running; pinned SSH verifies Ubuntu Server 24.04.5, Manager `4.14.11-1`, active API gateway, 2 vCPU, about 3.1 GiB available guest RAM and about 44 GiB free on `/var/ossec`. Manager 1514 and gateway 55000 bind only to the host-only guest interface; enrollment 1515 is absent. NAT remains the default route.
- **PASS:** UAT current-source UI/API/OpenAPI and versioned health endpoint return HTTP 200. Read-only database checks confirm `cyberlab_test` / `m12_test_164f760d21a644baa506437ee4b6ab8a` at `20261221_03`, using separate non-superuser runtime and migration identities. No production database statement was issued.
- **BLOCKED:** Windows Agent is not installed; valid Wazuh, Inc Authenticode signature verified, but no elevated Administrator token is available. Enabling host-only enrollment and allowing the exact host-only transport requires owner approval and guest sudo.
- **NOT RUN:** no production event, spoken screen-reader assertion or real VM lifecycle action was performed. VMware's exclusive lock is explained by the already-running headless Manager VM and is not a guest failure.
- No VM, guest service, firewall, database, Collector setting or Git history was changed by this refresh. **Final recommendation remains NOT READY** pending the live and owner acceptance gates above.

## Agent enrollment preparation — 2026-12-22 16:00 UTC

The owner approved a single host-only Windows Agent deployment scope. A guest operator script and pure configuration helper were staged under the Ubuntu user's private home directory. The first invocation found a legitimate multi-root Wazuh XML format and stopped before firewall mutation or service restart; the Manager remains active and enrollment 1515 remains absent. The parser was fixed, the same scoped script was revalidated and its updated helper digest matches the guest staging copy. **40/40 provisioning/security helper tests pass.** The next owner action is to rerun the staged SSH command with an interactive Ubuntu sudo prompt; after the Manager and firewall verify, the signed MSI can be installed from elevated PowerShell. This approval does not authorize production event ingestion, a live VM action or owner acceptance. Recommendation remains **NOT READY**.
## Wazuh endpoint gate refresh — 2026-12-22 16:29 UTC

The approved Manager enrollment step is complete and host-only port connectivity is verified. The Windows Agent installation/configuration script and local tests are ready, but no Agent service exists because this process lacks Administrator elevation. Production event ingestion remains unperformed; final recommendation stays NOT READY.

## Final integration refresh — 2026-12-22 17:05 UTC

**Recommendation remains NOT READY for M07–M14 owner acceptance.** A read-only DB query confirms production `cyberlab.public` at `20261221_03`. The Manager/gateway remain active on the already-running Wazuh guest; host-only 1514/1515 and NAT-side failure probes are verified. The corrected Windows Agent installer passes route regression and certificate checks, but `WazuhSvc` is absent because the previous owner attempt stopped before MSI. The exact elevated retry is in `OWNER-UAT.md`.

Current-source UAT `5175/8012` responds HTTP 200 and is guarded to the previously verified `cyberlab_test` schema. Notification keyboard/focus checks pass without modifying unread state. Narrator speech is still NOT RUN because the available system-audio tool cannot capture audio for this model session. Production Collector is disabled; no production event or real VM lifecycle action was run. Host RAM is 3.28 GiB; no new VM was started. Git remains at baseline HEAD with 54 uncommitted paths and zero staged; no commit/push or owner acceptance is claimed.

## Current Windows Agent status — 2026-12-22 17:30 UTC

- The owner ran the approved Windows MSI from elevated PowerShell. Its verbose installer log records Wazuh Agent 4.14.11 installation success and return code 0. The subsequent workflow failed on a script assumption that per-daemon Linux validator executables exist in the Windows package. Actual package inventory contains `wazuh-agent.exe`; `WazuhSvc` is installed but Stopped and `client.keys` is empty. No connected heartbeat, production event or FIM event is claimed.
- Updated source adds guarded recovery and does not rerun MSI. It requires stopped service, the exact Agent executable path/version, an empty client key and unchanged installer-created config baseline. Focused regression and PowerShell parsing pass. Protected config baseline verification and service start remain NOT RUN.
- The assistant process is medium integrity and could not read protected `ossec.conf`; the available desktop automation inventory did not expose the owner’s Administrator PowerShell window. The owner may rerun the same documented wrapper from the open elevated terminal. Final recommendation remains **NOT READY**; M07–M14 are not owner-accepted.

## Verification checkpoint — 2026-12-22 17:33 UTC

- **PASS:** Agent recovery regression, four-file PowerShell parsing, `git diff --check`, read-only Agent state (`WazuhSvc` Stopped, `wazuh-agent.exe` present, `client.keys` empty, FIM test directory empty), and high-confidence secret-pattern scan across 55 changed paths. Nothing is staged.
- **NOT RUN:** privileged recovery, Agent heartbeat, production Collector ingest, live VM lifecycle and spoken Narrator evidence. The current assistant process is medium-integrity; the available automation surface does not expose the owner’s elevated PowerShell window and tool elevation is unavailable under the active execution policy.
- **Recommendation:** **NOT READY**. M07–M14 owner acceptance remains pending; no production database write, VM power change, Git publication or M15 work occurred.


## Current Wazuh endpoint checkpoint — 2026-12-22 17:38 UTC

The signed Agent MSI succeeded earlier, but the service remains stopped and unenrolled. The code and targeted recovery regression now address the missing-Windows-validator assumption. The elevated recovery was not run because no Administrator PowerShell surface is available to this process; the owner plans to inspect tomorrow. Read-only API access passed for the internal Manager agent; pinned SFTP reached an empty alert directory. Production Collector remains disabled. The Wazuh endpoint heartbeat, production event chain, live VM lifecycle, spoken Narrator verification and owner acceptance remain NOT RUN/BLOCKED as applicable. **Recommendation remains NOT READY.**


## Runtime guard follow-up — 2026-12-22 17:47 UTC

Current-source UAT is reachable on loopback `5175/8012`, health is HTTP 200 and OpenAPI exposes 78 paths. The read-only guard confirms `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a` at revision `20261221_03`; runtime and migration roles are separate, non-superuser, and the runtime is denied migration-table access. Existing alert rows/checkpoint are historical UAT state, not a fresh live event; current SFTP alert directory is empty. Production app ports remain closed, and its local config would enable VM job and metrics workers, so default startup was avoided. Final recommendation remains **NOT READY**.

## Current continuation status — 2026-12-23 05:43 UTC

- **Targeted PASS:** Wazuh parser suite 30 tests; frontend API/route suite 13 tests. Current UAT API `127.0.0.1:8012/api/v1/health` returned 200. This did not repeat the DB guard, which was last verified against the isolated `cyberlab_test` schema at `20261221_03`.
- **Infrastructure:** exact approved `dedicated Wazuh VM` VM passed a no-action preflight with 6.43/6.43/6.45 GiB available host RAM. `VMAuthdService` is Stopped and no VM is running. The Windows Agent service is Stopped. Owner ACL evidence rules out a missing SYSTEM Full Control grant, but the Agent's XML error `(1226)` remains undiagnosed.
- **Browser:** an attempted fresh Computer Use activation failed twice; no UI action occurred. Prior browser evidence remains unchanged, and screen-reader speech remains NOT RUN.
- **Open gates:** elevated read-only Agent config/log diagnostic, supported Manager/Agent live recovery, genuine production event chain, approved real-VM lifecycle assertion, remaining Browser UAT, and explicit owner acceptance. Production database was not written; no VM/service state, migration, Git history or owner acceptance changed. **Recommendation: NOT READY.**

## Guarded PostgreSQL regression — 2026-12-23 05:49 UTC

- `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_m07_security_postgres.py --tb=short --maxfail=1` completed against the test module's loopback `cyberlab_test` guard and per-run disposable schema: **29 passed**, one Starlette/httpx deprecation warning. Fixture teardown completed; no production database was targeted.
- Together with the focused suites from 05:42 UTC, current targeted results are **72 passed** (30 Wazuh parser, 29 PostgreSQL security integration, 13 frontend API/route). These software checks do not replace real endpoint heartbeat, production event, VM lifecycle, browser/Narrator, or owner acceptance evidence. Recommendation remains **NOT READY**.

## Current live gate update — 2026-12-23 06:21 UTC

- The Windows Wazuh Agent MSI is installed, but `WazuhSvc` remains Stopped. Read-only Windows service inspection confirms LocalSystem identity; the Agent directory and `ossec.conf` grant SYSTEM/Administrators Full Control. The native `(1226)` XML-load error remains unresolved. The elevated diagnostic is still required; no Agent start or reinstall occurred.
- A read-only System/Application Event Log query found only service-registration/MSI informational records associated with Wazuh and no matching SCM failure/start record in the queried window. The cause of `(1226)` remains undetermined.
- The dedicated Wazuh Manager VM remains stopped after a no-action preflight. No new guest startup was attempted.
- Isolated UAT `127.0.0.1:5176/8013` returns HTTP 200. The target was previously guarded to `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, with workers disabled. Browser window activation failed twice; no new interactive assertion is claimed.
- Focused Windows Agent config and diagnostic regression scripts both passed. Production Collector remains disabled; no production event, production DB write, VM lifecycle action, Git operation, or owner acceptance occurred.
- **Final recommendation: NOT READY.** Connected external Agent, production event chain, remaining interactive Browser UAT, Narrator speech, live VM lifecycle and owner acceptance remain open.

## VMware host-service gate — 2026-12-23 06:31 UTC

- `VMAuthdService` is Stopped with exit code 1067 after two recorded crashes. WER identifies `vmware-authd.exe` 26.0.0 build 25388281 faulting in `ntdll.dll` with `0xc0000006`. The VMware executables/DLLs inspected are version-consistent and Broadcom-signed; D: and its SSD report Healthy. Root cause is not proven, so no repair, service restart, or VM start was attempted.
- The Manager guest remains stopped. Start only through the guarded helper after the owner runs it elevated; M07–M14 remain **NOT READY**.

## Sửa lỗi danh tính chứng thư Wazuh Agent — 2026-12-23 09:11 UTC

- **Nguyên nhân:** CA pin khớp nhưng IP identity check thất bại; cert Manager cũ là CN=Wazuh, không SAN, trong khi Agent dùng IP <WAZUH_MANAGER_HOST_ONLY_IP>.
- **Source và kiểm tra local:** đã chuẩn bị helper xoay cert/rollback trong phạm vi hẹp và recovery partial-install an toàn. Bash syntax/self-test, PowerShell regression, parser, secret scan, whitespace và git diff check PASS.
- **Nghiệm thu live vẫn NOT READY:** bản sửa chưa xoay cert hoặc restart Agent live. Chủ dự án cần chạy bước sudo đã duyệt, sau đó chạy wrapper Windows nâng quyền; heartbeat Manager API chưa được xác minh. NAT default route của guest và các gate production-event, Browser/Narrator, VM lifecycle, owner acceptance vẫn giữ nguyên.

## Manager TLS identity live recheck — 2026-12-23 09:25 UTC

- **PASS:** active TCP/1515 cert has CN and IP SAN <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint, TLS 1.3 and verified hostname/IP handshake. Manager/API gateway active.
- **SAFE STOP:** cert rotation runner refused because the current Manager cert no longer matches the old pinned baseline; no Manager file/service mutation occurred. Do not repeat rotation.
- **NOT READY:** Windows still stages the previous cert; the Agent wrapper must run elevated with the verified new SHA-256 pin, followed by Manager API heartbeat evidence. Production event, Narrator, live VM lifecycle and owner acceptance remain open.

## Windows Agent Manager heartbeat — 2026-12-23 09:32 UTC

- **PASS:** owner-run recovery wrapper confirms Wazuh Agent 4.14.11-1 Running and `connected`, with approved FIM-only scope. No MSI reinstall or FIM test file was created.
- **PASS:** independent HTTPS Manager API call, verified with configured CA, lists `<registered-windows-agent>` as `active` on Wazuh 4.14.11. Strict pinned SSH/SFTP key authentication succeeds.
- **NOT RUN/BLOCKED:** production Collector is disabled; `alerts.json` is absent pending a genuine FIM event. The owner has not yet approved the separate production event/write gate. Do not mark the end-to-end event chain PASS.
- **Still NOT READY for final acceptance:** production event chain, Narrator speech, live VM lifecycle through CyberLab, and owner acceptance remain open. No production database write, synthetic alert, VM action, or Git action occurred in this checkpoint.

## Collector pre-event source handling — 2026-12-23 09:37 UTC

- **PASS:** repaired the source adapter so a missing initial `alerts.json` creates an empty checkpoint candidate; the first later file starts at offset zero and does not become a false gap. Missing file after an established cursor remains an error.
- **PASS:** parser/SFTP unit regression 32/32. Current Wazuh API confirms Manager 4.14.11 and the Windows Agent active. Read-only SFTP preflight returns no-file/offset-zero without returning alert payload.
- **NOT RUN:** production Collector, database checkpoint/alert writes and genuine FIM event remain behind a separate owner approval. End-to-end production event chain remains unproven.

## Production policy gate — 2026-12-23 09:37 UTC

- Read-only DB target verification: `cyberlab` on loopback, Alembic `20261221_03`; no production checkpoint for `local-manager` and no security policies exist.
- A real Wazuh FIM file-added alert is rule 554 / level 5 in the installed 4.14.11 ruleset. The application policy model only filters by minimum rule level; a level-5 auto-incident policy would also apply to every other source alert at level 5 or higher.
- **BLOCKED by owner decision:** do not create a global policy, enable the production Collector, restart the production backend, or create a live FIM event until the owner approves this exact behavior.
- **PASS — least-privilege review:** runtime `cyberlab_app` has column-level Agent sync UPDATE only, no broad Agent UPDATE/DELETE; audit remains immutable to UPDATE/DELETE. Relevant PostgreSQL Agent/RBAC workflow passed 1/1 in an isolated test schema.
- Browser control was retried once through the returned Edge window; it was minimized and showed a user PDF, and activation failed after a fresh handle. No UI input occurred. Do not repeat attempts; Narrator speech remains an owner manual check.

## Continuation update — 2026-12-23 10:07 UTC

- A fresh CA-verified read-only Manager API call confirms two agents, including `<registered-windows-agent>=active` on Wazuh 4.14.11. Owner-run elevated wrapper confirms Agent `4.14.11-1` connected and still restricted to the approved FIM test directory. No event has been created.
- The current-source Browser UAT smoke passed Admin login, persisted dashboard render and logout against the guarded `cyberlab_test` schema; existing UAT rows are not genuine Wazuh evidence. The 5176/8013 owner UAT endpoints remain HTTP 200.
- Host available RAM is 2.65 GiB; guest has Ubuntu 24.04.5, 2 vCPU and ~46.5 GB free on `/var/ossec`, but still has a NAT default route and UFW rules were not verified. Complete network isolation is not claimed.
- Final recommendation remains **NOT READY**: production Collector/policy/event, actual Narrator speech, live VM lifecycle, release/Git review and explicit owner acceptance remain incomplete. No production database write, VM power action, migration, Git commit/push or upgrade occurred.

## Resource and hypervisor refresh — 2026-12-23 10:08 UTC

- Host has 2.94 GiB available RAM. VMware Authorization Service is Running; `vmrun list` shows only `dedicated Wazuh VM`, and VirtualBox has no running VM. No power action was issued; no additional guest was started due to the current headroom.

## Read-only recheck — 2026-12-23 10:20 UTC

- Wazuh API still reports the external Windows Agent active; UAT UI/API still return HTTP 200. Only the Wazuh guest is running. Host has 3.07 GiB free, below the 4 GiB gate for another VM. This recheck made no production write or VM/service change; overall acceptance remains **NOT READY**.

## Updated live evidence — 2026-12-23 10:24 UTC

- **PASS:** owner-run Windows Agent wrapper reports `4.14.11-1`, WazuhSvc Running and `connected`; Agent name is `<registered-windows-agent>`, with FIM limited to the approved test folder. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. MSI was not rerun and no test file/event was created.
- **PASS:** independent CA-verified Manager API query reports two agents and `<registered-windows-agent>=active` on Manager `Wazuh v4.14.11`.
- **PASS:** a read-only PostgreSQL transaction confirms production target `cyberlab`/`public`, zero `security_policies`, zero `local-manager` checkpoints and disabled production Collector configuration. No production data changed. UAT UI/API on loopback `5176/8013` return HTTP 200.
- Host memory sample is 3.12 GiB available with 36% instantaneous CPU load. No extra VM started. Manager guest default route is NAT and exact UFW policy remains unverified; full egress isolation is not claimed.
- **NOT READY:** one genuine production FIM event and its Collector → Dashboard → Notification → Incident → Audit → CSV chain remain blocked pending owner approval of a level-5 policy that affects all alerts at/above that threshold. Narrator spoken-output and live VM lifecycle remain NOT RUN. Git changes remain uncommitted/unpublished; owner acceptance is pending.

## Production service readiness update — 2026-12-23 10:33 UTC

- Current source UI/API are live at `127.0.0.1:5173/8000`; health, Swagger and the UI API proxy return 200, and OpenAPI contains 78 paths. Listeners are loopback-only.
- Production was started with VM-job, inventory-sync, resource metrics and Wazuh Collector workers all disabled in the process environment. `.env` was unchanged. Startup's role/target guard and read-only revision check passed at `20261221_03`; no migration or application-data write occurred.
- Available host RAM is 2.77 GiB. The Wazuh guest remains the only running VM. This enables production UI access but does not satisfy the outstanding event-chain, Narrator, VM lifecycle or owner-acceptance requirements.

## UFW and isolated UAT verification — 2026-12-23 16:31 UTC

- **PASS:** owner-provided live UFW output confirms active firewall, inbound default deny, routed traffic disabled, and host-only source <WINDOWS_HOST_ONLY_IP> limited to guest <WAZUH_MANAGER_HOST_ONLY_IP> on TCP 22, 55000, 1514 and 1515. Outbound remains allowed; NAT egress isolation is not claimed.
- **PASS:** production 127.0.0.1:5173/8000 and isolated UAT 127.0.0.1:5177/8014 return HTTP 200. The UAT process guard names cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, revision 20261221_03; no login or database write was part of this check.
- 5175/8012 were also observed listening, but their target could not be proven; they were not used or stopped. Owner reports the Wazuh VM is the only running VM. No VM operation or new RAM measurement occurred.
- **NOT READY:** production Collector remains disabled; no genuine production event was created. Narrator speech and safe live VM lifecycle evidence remain NOT RUN. No production migration/write or Git action occurred; owner acceptance is pending.

## Final live gate refresh — 2026-12-23 16:51 UTC

- **PASS:** read-only Wazuh API verification using the local CA-verified Collector configuration returned two active agents. The pinned-host-key SFTP metadata check succeeded and found no `/var/ossec/logs/alerts/alerts.json`; it read zero alert bytes. The Collector worker stayed disabled and no application database write occurred.
- **PASS:** production UI/API (`127.0.0.1:5173/8000`) and isolated UAT UI/API (`127.0.0.1:5177/8014`) returned HTTP 200. This availability check did not log in or mutate UAT.
- **PASS:** Git review check reports `git diff --check` clean, no staged files, and `backend/.env` present but ignored and untracked. Two broad secret-pattern matches were reviewed and are isolated test literals in security/Wazuh tests; no credential was found. No Git commit or push occurred.
- **NOT RUN / BLOCKED:** one genuine production FIM alert and downstream Collector → PostgreSQL → Dashboard → Notification → Incident → Audit → CSV evidence. Owner approval is required before enabling production ingestion and a policy with `min_rule_level=5`; that enabled policy would affect every new alert at level 5 or higher, not only the test file. No policy or Collector was enabled.
- **NOT RUN:** Narrator speech/focus observation and a selected safe app-mediated real-VM lifecycle action. The latest recorded host memory sample is 0.93 GiB available; no other VM was started.
- **Recommendation:** **NOT READY FOR OWNER ACCEPTANCE**. M07–M14 remain unaccepted, no M15 work began, and no production database migration/data write or Git publication occurred in this refresh.

## Owner-approved Wazuh gate — blocked execution, 2026-12-23 16:53 UTC

- Owner approved production Collector activation, a temporary global `min_rule_level=5` auto-incident policy, and one benign FIM marker followed by chain verification. The documented scope includes all new alerts level 5 and above during the policy window.
- The execution environment rejected the controlled production-backend stop/start command with a policy denial before execution. No alternate process-control route was used.
- **Verified unchanged:** local Collector flag remains false; production API stays healthy with its existing single listener; no policy, marker file or production database event was created. No schema or network changed.
- **Awaiting owner action:** Admin sign-in to the already-open production `/login` tab is required because browser authentication cannot be automated. The sign-in form has not been submitted and no credential was entered.
- **Status:** event-chain acceptance remains BLOCKED pending the tool-policy stop/start restriction and authenticated policy creation; M07–M14 remains NOT READY.

## Production Admin access verified — 2026-12-23 17:09 UTC

- **PASS:** production Admin session reached `/policies`; the authorized UI exposes policy management and currently shows zero policies. No policy form submission or DB mutation occurred.
- **BLOCKED:** the approved Collector restart remains rejected by the execution policy. Collector is still disabled; no policy or FIM marker has been created. Creating an enabled global level-5 policy before the Collector restart can be completed would leave an unnecessary active production policy, so the approved sequence has not been split.

## Guarded restart path — 2026-12-23 17:17 UTC

- Created `scripts/enable-production-wazuh-collector.ps1` after the controlled restart action was rejected by the tool policy. The helper targets only the tracked backend on port 8000, checks the exact production DB/runtime role and loopback server in a read-only transaction, keeps the frontend untouched, and has rollback for the environment flag and backend startup.
- **PASS:** PowerShell 5.1 parser accepted the helper. Its `-Enable -WhatIf` run verified `cyberlab/public`, `cyberlab_app`, non-superuser loopback and the project backend, then returned `NO_CHANGE`.
- The helper was not run in live mode. Collector stays disabled; the production policy count is still zero; no FIM marker or event was created. The Admin policy page is authenticated. The owner must run the command in the report only because agent-managed process control was blocked by execution policy.
## Regression and public-source checkpoint — 2026-12-23 18:00 UTC

- **PASS:** PowerShell Agent-config and diagnostic regressions, changed PowerShell syntax checks, isolated Bash certificate self-test, and 40 Wazuh helper tests.
- **PASS:** Wazuh backend parser/SFTP 32 tests and PostgreSQL security/RBAC integration 29 tests on the guarded test database. The only warning was the existing Starlette/httpx deprecation notice.
- **PASS:** Frontend 62 tests, lint, full typecheck and production build.
- Source preflight confirms the feature branch still points to its expected remote checkpoint and has no rewrite. `main` is one commit ahead of the common ancestor; no merge is included. The source checkpoint will be published only to the feature branch after staged-diff and secret review.
- The genuine FIM event remains **FAIL/not observed** and all event-backed application assertions remain **NOT RUN**. M07–M14 remains **NOT READY FOR OWNER ACCEPTANCE**.

## Alert writer and Collector source recheck — 2026-12-23 18:17 UTC

- Owner's Manager output confirms JSON alert writing is enabled (`jsonout_output=yes`) with minimum logged rule level 3. Root metadata shows `alerts.json` and `alerts.log` are present; the matching marker has not yet been verified.
- The restricted pinned SFTP adapter still sees the source as missing/zero bytes. Read-only production DB checks confirm revision `20261221_03`, 0 Wazuh alerts, one healthy `cyberlab-wazuh` checkpoint at offset/file-size 0, one disabled temporary policy, and 32 audit rows. No DB write was made.
- **Next diagnosis:** inspect the actual alert directory against the SFTP chroot bind mount and SFTP user's read permission using the pending owner-run read-only command. No mount/ACL/service changes or second FIM event are authorized by this evidence.
- Production/UAT loopback health GETs pass, but Chrome activation failed twice and no Browser UAT action occurred. Prior dated browser results remain. Narrator speech and exact app-mediated VM lifecycle remain NOT RUN.
- The latest source checkpoint is commit `96a369e72ff64e73a7beffaaac36c32b80b0bc39` on `feature/final-live-integration`; this does not represent owner acceptance. Final recommendation remains **NOT READY**.

## Revalidated live acceptance gates — 2026-12-23 18:32 UTC

- Production Alembic remains `20261221_03`; the sole local head is also `20261221_03`. The production DB target guard passed on `cyberlab/public` with loopback connections. No migration or production-row write was performed during this verification.
- Guest/Manager/Agent runtime checks pass, but genuine alert ingestion remains **FAIL/not verified**: the restricted SFTP reader cannot see the guest-root alert file, the production Wazuh alert count is zero, and the Manager output `alerts.json` exists according to owner metadata. The Collector cursor still has its missing-source sentinel at byte zero, so a path repair could backfill existing history. No mount, cursor, policy, or event change was made.
- **NOT RUN:** event-backed Dashboard, Notification, Incident, Audit and CSV assertions; Narrator spoken output; exact owner-selected app-mediated VM lifecycle. M03–M06 remain accepted; M07–M14 remains **NOT READY**.

## Access refresh — 2026-12-23 18:41 UTC

- **PASS:** branch checkpoint `52f6155a3fc7990135bc2b5f8e028f0f0b81f60f` is pushed, clean and matches origin. Production/UAT UI and documented API health endpoints return HTTP 200.
- **BLOCKED:** `sudo -n` cannot run the guest read-only source/chroot/marker inspection because interactive sudo authentication is required. No guest mutation occurred.
- **BLOCKED:** Windows desktop was locked during the fresh Chrome observation. Browser interaction stopped without navigation or login.
- Genuine alert ingestion remains **FAIL/not verified**; downstream event assertions, Narrator speech and exact app-mediated VM lifecycle remain **NOT RUN**. Final recommendation remains **NOT READY**.

## Collector cursor safety finding — 2026-12-23 18:46 UTC

- Source and regression-test review verifies that the first file appearing after the missing-source sentinel is read starting at byte zero. With the existing Manager file reported as ~2.64 MB, restoring SFTP visibility can ingest historical alert records into production. This confirms the reason the end-to-end event gate remains closed pending a scoped backfill/cursor decision.
- No production cursor, database, Collector configuration, guest mount or service was changed. The live event is still **FAIL/not verified**, and downstream event-backed assertions remain **NOT RUN**.

## Current Wazuh source recheck — 2026-12-24 08:15 UTC

- At the time of verification, `feature/final-live-integration` HEAD `c3c1554585bb5749aedff3c0e16c90c517811dbd` matched origin; the report-only changes in this checkpoint are not yet committed. The only running VM is `CyberLab-Wazuh`; host-side TCP probes to 22, 1514 and 1515 pass.
- Owner-provided Manager output confirms `jsonout_output=yes` and guest-root alert files are present. The current pinned SFTP reader still sees no file (`file_size=0`, `bytes_returned=0`, `source_missing=true`). The read-only cursor preflight is blocked; no cursor/database write, mount activation, or payload read occurred.
- The history-skip decision and fresh genuine event remain live gates. M07–M14 remains **NOT READY**; event-backed Dashboard, Notification, Incident, Audit and CSV are **NOT RUN**. Narrator and app-mediated VM lifecycle are also **NOT RUN**. M03–M06 remain accepted and unchanged.

## Isolated UAT runtime refresh — 2026-12-24 08:22 UTC

- Guarded startup restored only the isolated UAT API/UI on `127.0.0.1:8014/5177`. The read-only target guard passed for `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, and non-superuser runtime; Collector was disabled. Health, login page and Vite API proxy returned HTTP 200.
- No application assertion was repeated and no production data was touched. Previously recorded Browser PASS items stand as dated evidence; actual Narrator speech remains **NOT RUN**. The overall recommendation remains **NOT READY**.

## Production runtime and cursor recheck — 2026-12-24 08:28 UTC

- Guarded startup restored production UI/API on loopback `5173/8000`, with VM job, inventory, Wazuh Collector and metrics workers disabled by process-only overrides. Health/UI return 200 and OpenAPI has 78 paths. No migration was run.
- Read-only production DB checks confirm `cyberlab/public`, `cyberlab_app`, loopback, revision `20261221_03`, 0 Wazuh alerts/linked incidents/linked notifications, and checkpoint `sftp-v3:source-not-created` at offset/file-size 0 with `degraded/source_unavailable`, last updated at 06:30 UTC. The current direct SFTP metadata probe succeeds but cannot see the file in the restricted view; the Collector is disabled in the current process, so the checkpoint error is stored historical state. No database row was changed.
- The read-only Manager API reports two active agents. SFTP visibility, approved history-skip baseline, a fresh genuine event, downstream event-backed UI checks, Narrator speech and app-mediated VM lifecycle remain incomplete. M07–M14 remains **NOT READY**.

## Tiếp tục live integration — 2026-12-24 17:24 UTC

- **PASS — Windows Agent chẩn đoán chỉ đọc:** wrapper elevated báo `WazuhSvc=Running`, state file tồn tại, `client.keys` dài 106 byte, Agent 4.14.11; XML/config và FIM scope đều PASS. Nội dung key không được đọc/in ra, không restart service hoặc đổi cấu hình. Manager API vẫn báo Agent ID 001 disconnected.
- **PENDING — đối chiếu key:** helper HMAC ban đầu gặp lỗi quote trước khi đọc key Manager. Đã sửa và xác minh lệnh SSH bằng file công khai cùng ID giả; chưa chạy đối chiếu key thật. Không bật force, xóa registration hoặc enroll lại Agent.
- **PASS — UAT cô lập:** database guard chỉ đọc xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, runtime không-superuser; Collector/jobs/metrics tắt. UI/API trên loopback `5177/8014` trả HTTP 200.
- **BLOCKED — Browser:** Computer Use không kích hoạt được cửa sổ Chrome sau một lần refresh/retry; không điều hướng, đăng nhập hoặc gửi thao tác. Assertion UAT mới và Narrator chưa thực hiện trong lượt này. Các PASS Browser cũ vẫn là bằng chứng có ngày, không được mở rộng thành kiểm thử mới.
- **PASS — production read-only:** PostgreSQL ở `cyberlab/public`, runtime `cyberlab_app`; 347 alert, 0 incident, 0 notification và 0 policy bật. Cursor khỏe/no-gap, `initial_history_skipped=true`, offset 19,218,693; source size 19,222,528. Phần đuôi 3,835 byte chưa phải JSON hoàn chỉnh. Không sửa DB/source/cursor, không tạo marker.
- **Còn mở:** heartbeat Wazuh Agent; tail source chưa hoàn chỉnh và event thật mới; kiểm tra incident/notification sau event; Narrator; lifecycle VM qua app với VM/action được owner chọn; các assertion Browser tương tác; nghiệm thu M07–M14. Không mở M15.
- **Khuyến nghị cuối:** **NOT READY**; không tự nghiệm thu.

## Recheck hạ tầng guest — 2026-12-24 17:31 UTC

- Strict host-key-pinned SSH xác nhận guest Ubuntu Server 24.04.5, 2 vCPU, disk 60 GiB và root LV 55 GiB còn khoảng 46.5 GB; Wazuh Manager active. Chỉ VM `CyberLab-Wazuh` đang chạy, không có power action.
- Guest có NAT trên `ens161`, host-only trên `ens193`, default route vẫn qua NAT. Manager 1514 và API 55000 bind host-only; 1515 và SSH 22 bind `0.0.0.0`; Windows host-only probes tới cả bốn cổng thành công. Full egress isolation không được xác nhận. Kiểm tra UFW hiện tại cần sudo tương tác; quy tắc UFW trong báo cáo vẫn là evidence owner-provided trước đó.
- Host có TCP session do `wazuh-agent` mở tới Manager/1514, trong khi Manager API vẫn báo Agent disconnected. Chưa có heartbeat được xác nhận; key-match check còn pending. Không ghi production DB/source/cursor hoặc thay firewall.

## Đối chiếu TCP Agent — 2026-12-24 17:33 UTC

- Bảng socket read-only phía host và guest xác nhận cùng một TCP/1514 session thuộc tiến trình Windows `wazuh-agent`. Manager API vẫn báo endpoint disconnected; transport reachability chưa chứng minh xác thực Agent/heartbeat. Chưa đọc Manager log hay key material, không thay service/cấu hình. Tiếp tục bằng đối chiếu HMAC trước khi chọn recovery.

## NUL-tail correction and live deployment — 2026-12-24 17:55–18:10 UTC

- **PASS — root cause and code correction:** two guarded pinned-SFTP reads returned the same 3,835-byte EOF tail, all NUL with no newline. The JSONL parser previously held this impossible JSON fragment indefinitely. It now records only a `nul_byte_in_record` reason, exact range and digest in the existing quarantine transaction, advances past the observed bytes, and still leaves ordinary partial JSON pending.
- **PASS — software verification:** parser + PostgreSQL integration tests ran against isolated `cyberlab_test`: **71 passed**, one existing Starlette/httpx deprecation warning. Targeted Ruff and Mypy passed.
- **PASS — production deployment and integrity:** the guarded backend helper verified `cyberlab/public`, runtime `cyberlab_app`, loopback and the tracked port-8000 process, then restarted only that backend. Health returned OK; frontend was not restarted. One quarantine row covers `19,218,693–19,222,528`, matching the captured digest; cursor is healthy/no-gap at EOF `19,222,528`, with zero pending bytes. A read-only SFTP reread confirmed the original 3,835 NUL bytes and file size are unchanged. Production alert/incidents/notifications/enabled-policy counts remain `347/0/0/0`.
- **PASS — UAT anonymous guard:** production and isolated UAT health/UI returned HTTP 200; unauthenticated UAT Users API returned HTTP 401. No credentials or UAT records were submitted.
- **BLOCKED — new real endpoint event:** Wazuh Manager API still reports Windows Agent 001 disconnected. No new FIM marker, incident or notification was created. The authorized event chain cannot pass until the endpoint has an authenticated heartbeat.
- **NOT RUN in this refresh:** prior dated isolated Admin/Analyst/Operator/Viewer, safeguards, CSV endpoint/download, notification-empty-state, simulation and responsive assertions remain PASS and were not repeated. Remaining gates are the event-specific production UI/CSV chain and local export-file confirmation, Narrator speech, and app-mediated lifecycle on an owner-approved VM. Overall recommendation remains **NOT READY**; no owner acceptance is implied.
- **Git:** `e2b32168dcf14825cf0e609e56d959ed7f1a3891` and `1ac050bda0cefa4f9a8b60636210b2483903477f` are pushed to `origin/feature/final-live-integration`; local and remote feature HEAD match and working tree is clean. `origin/main` is one commit ahead of the common ancestor; it was not merged or rewritten.

## Read-only continuation — 2026-12-24 18:19 UTC

- Rechecked the already-running exact Wazuh VM without power actions, production/UAT loopback health, strict pinned SSH guest facts, Manager state, read-only source mount, and production cursor. The cursor is at verified EOF with zero newly available SFTP bytes; production remains 347 alerts, 0 incidents, 0 notifications, and 0 enabled policies.
- The Windows Agent remains disconnected. No new event was created, and the prior one-event approval was not reused. The current shell is not elevated; a live HMAC key comparison and any subsequent identity repair remain unverified.
- The current Chrome window could not be activated after one refreshed-handle retry. No new Browser UAT assertion was made. Prior dated UAT results remain as previously evidenced.
- Targeted HMAC verifier and elevated-diagnostic PowerShell regressions pass. M07–M14 remains **NOT READY**; Narrator, local CSV file-save verification, incident/notification event effects, and app-mediated VM lifecycle remain open. No data, network, VM, policy, or registration mutation occurred.

## Phát hiện về thời điểm policy — 2026-12-24 18:31 UTC

- Audit production có guard và chỉ đọc giải thích vì sao số incident/notification bằng 0: policy ngưỡng 5 số 1 đã bị tắt lúc 2026-12-23 17:28:15 UTC. Alert endpoint thật rule 554, level 5 đến và được tiếp nhận lúc 2026-12-24 09:23:34.963 / 09:23:37.103759 UTC, sau lần cập nhật đó. Alert không liên kết với incident tự động.
- Nội dung trước đây có thể hiểu rằng policy bị tắt sau alert này đã được thay thế. Trạng thái downstream trống không xác lập lỗi ứng dụng hay collector.
- Agent 001 vẫn mất kết nối và không tạo sự kiện mới. Một lượt event/policy production khác cần phê duyệt mới của owner hoặc thay đổi policy có phạm vi đã được duyệt; phê duyệt một sự kiện trước đó đã dùng. Không thay đổi dữ liệu database hoặc Wazuh.

## Bằng chứng kết nối Agent mới nhất

- Host read-only cho thấy `WazuhSvc` đang chạy, cấu hình XML hợp lệ và đúng phạm vi FIM. TCP/1515 tới Manager mở; TCP/1514 không kết nối được. Log Agent gần nhất ghi từ chối enrollment do IP trùng và không kết nối được server.
- Guest SSH chỉ đọc cho thấy Manager service active, process `wazuh-remoted` tồn tại và listener 1514; probe loopback tới 1514 thất bại. Chưa có sudo nên chưa thể lấy `wazuh-control status` hoặc log root. Không restart hay sửa registration.
- **Kết luận nghiệm thu:** kết nối Agent chưa đạt. Cần kiểm tra bằng sudo trên guest và PowerShell Administrator để chẩn đoán listener/firewall/identity; sau đó xác minh heartbeat thật. Chưa đủ bằng chứng để kết luận nguyên nhân duy nhất.

## Browser acceptance runner

- Kiểm tra `frontend/package.json` xác nhận test hiện có dùng Node built-in runner; không có dependency/script Playwright, Cypress hoặc Selenium. Browser runner chưa được cài.
- **NOT RUN:** Browser UAT trên source hiện tại. CUA activation thất bại ở lượt trước; không tạo test session mới và không cài package. UAT API/UI process đang listen không chứng minh tương tác trình duyệt đạt.
- Giữ nguyên các Browser UAT PASS đã có evidence trước đó. Các assertion mới còn thiếu chưa được nghiệm thu.

## Đính chính verifier HMAC Agent

- Kết quả `KEY_MATCH=BLOCKED reason=manager_key_read` do lệch argv trong helper: Base64 payload đến verifier như nonce, khiến validation thất bại trước khi đọc Manager `client.keys`. Đây không phải bằng chứng file bị từ chối đọc hoặc key mismatch.
- Helper hiện bỏ transport payload khỏi `sys.argv` trước khi chạy verifier và báo riêng challenge không hợp lệ. Targeted regression test **PASS**.
- **PASS:** owner chạy lại helper đã sửa và nhận `KEY_MATCH=PASS`; Agent ID/name/key khớp Manager record. Không thay key hoặc registration.
- **BLOCKED:** Agent vẫn disconnected và TCP/1514 thất bại. Cần sudo guest để xem trạng thái `wazuh-remoted`, socket, UFW và log; chưa restart/chỉnh dịch vụ.
- **PASS — giữ least privilege:** role Collector nhận HTTP 403 cho `GET /manager/status`; không mở thêm quyền API. Manager daemon state vẫn cần kiểm tra guest bằng sudo.

## Tiếp tục xác minh — 2026-12-24 23:46 UTC

- **PASS — Agent identity:** owner rerun verifier đã sửa trả `KEY_MATCH=PASS`; ID/name/key khớp Manager record. Không thay key, registration, service hay cấu hình.
- **PASS — least privilege:** Collector role nhận HTTP 403 cho `GET /manager/status`; không mở thêm quyền. Cần guest sudo để đọc daemon/UFW/log.
- **BLOCKED — Agent transport:** bằng chứng mới nhất trước lượt này vẫn là Agent disconnected, TCP/1514 fail và TCP/1515 pass. HMAC match không xác nhận heartbeat hoặc khắc phục transport.
- **NOT RUN — Browser UAT mới:** UAT tab hiển thị `/login`; chưa gửi credential hoặc thực hiện assertion tương tác. Cần owner đăng nhập vào tài khoản UAT để tiếp tục.
- **PASS — hạ tầng đã chạy:** UAT API/UI listen trên loopback `127.0.0.1:8014/5177`. Một snapshot host ghi 5.69 GiB RAM khả dụng, CPU load 32%, ổ D còn 111.44 GiB. VM `CyberLab-Wazuh` đã chạy sẵn, không có lệnh start/stop.
- **Khuyến nghị cuối:** **NOT READY**; event thật mới, downstream incident/notification/CSV, Browser UAT còn mở, Narrator và app-mediated VM lifecycle chưa hoàn thành.

## Read-only transport snapshot — 2026-12-24 23:51 UTC

- `WazuhSvc=Running`; host TCP/1514 fails, TCP/1515 succeeds; pinned SSH reports `wazuh-manager=active`.
- Listener queue output reports 1514 Recv-Q 129 / Send-Q 128, with zero sockets in the filtered established and SYN-RECV counts; `wazuh-remoted` process exists. This is not a root-cause determination.
- Awaiting a bounded guest-sudo read-only unit/socket/recent-log snapshot. No Manager restart, firewall or configuration change, key change, new event, database mutation, or VM operation occurred.

## Production source/cursor verification — 2026-12-24 23:55 UTC

- **PASS:** read-only backend script verified production DB `cyberlab/public`, runtime `cyberlab_app`, and loopback server binding. Counts: 347 alerts, 0 incidents, 0 notifications, 0 enabled policies.
- **PASS:** cursor healthy at generation-matched EOF `19,222,528`, initial history skipped, no gap or pending bytes; pinned SFTP returned zero new bytes.
- **NOT RUN:** no new FIM event or downstream event-specific incident/notification/CSV was available. No DB, cursor, or source writes occurred.

## Interactive Browser UAT — 2026-12-25 01:56 UTC

- **PASS — UAT target:** startup guard read-only verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, and non-superuser runtime. API/UI run on loopback with Collector/workers disabled.
- **PASS — Admin UI/notifications:** Admin Dashboard rendered. Notification Center reports live updates connected and one unread Medium notification; closing the panel preserved unread status.
- **PASS — UAT export:** browser saved `cyberlab-alerts.csv`; Audit Logs show successful `report.export` for alerts, row count `2408`, no filter names.
- **Evidence boundary:** all 2,408 rows are from the isolated UAT schema and are not genuine production Wazuh evidence. Production still has no new post-cursor alert, incident or notification; no production write occurred.

## Latest live continuation — 2026-12-25 02:29 UTC

- **PASS — VM readiness:** the owner-run guarded script started only `CyberLab-Wazuh`; RAM samples were 5.30/5.27/5.28 GiB. Strict pinned SSH works.
- **FAIL — Wazuh Agent transport:** Manager API still reports Windows Agent 001 disconnected. Host TCP/1514 fails; guest listener queue is `129/128`, and the Windows Agent socket is `SYN_SENT`. Manager service and `wazuh-remoted` are present. Root-only Manager status/log output is pending an interactive sudo read-only check; no restart or configuration change was made.
- **PASS — production state integrity:** read-only SQL confirms `cyberlab/public`, `cyberlab_app`, 347 alerts, zero incidents/notifications/enabled policies, and a healthy history-skipped cursor exactly at EOF `19,222,528`. Pinned SFTP returned zero new bytes. No database/source/cursor write occurred.
- **PASS — UAT availability only:** isolated UAT health/OpenAPI/UI return HTTP 200 on loopback. Prior Admin Dashboard/Notification/CSV assertions remain PASS for `cyberlab_test`, not production evidence.
- **Recommendation remains NOT READY:** no post-cursor genuine event or downstream production workflow, Narrator speech, app-mediated lifecycle, or final owner acceptance has been completed.

## Owner-run Wazuh transport diagnosis — 2026-12-25 04:31 UTC

- Manager status confirms the required daemons are running and the warning/error journal has no entries. Root-readable Manager log reports repeated `Duplicate IP` enrollment requests for existing Agent 001 and says force replacement is disabled. TCP/1514 remains bound to the host-only address with a full `129/128` accept queue; TCP/1515 is listening.
- Owner-run Windows elevated diagnostics show `WazuhSvc=Running`, Agent state disconnected, approved configuration scope PASS, and prior HMAC key identity PASS. The local Agent log records duplicate-IP enrollment and TCP/1514 timeouts.
- **FAIL:** Agent transport is not accepted. **BLOCKED:** the available read-only output does not identify why `wazuh-remoted` is not draining the accept queue. The internal Wazuh remote message queue and the kernel TCP accept backlog are distinct; no tuning was performed. No registration deletion, force re-enrollment, key change, service restart, network/firewall change, database/source/cursor write or new event occurred.
- Final recommendation remains **NOT READY**. A connected Agent heartbeat, genuine post-cursor event chain, remaining Browser UAT/Narrator, app-mediated VM lifecycle and owner acceptance remain outstanding.
## Latest continuation — Collector integrity guard — 2026-12-25 09:13 UTC

- **FAIL:** source-generation change previously allowed 7,989 authentic Wazuh records to be ingested from the new file generation before cursor baseline. Production alert total was 8,336 at the read-only snapshot (347 tied to the previous generation). No data was removed; this is a real data-integrity defect, not fabricated evidence.
- **PASS:** local fix now fails closed on a generation gap, holds the prior cursor, blocks source reads while a gap is persisted, and rejects gap batches. Isolated PostgreSQL targeted regression: 18 passed, 22 deselected; Ruff and diff check PASS.
- **BLOCKED:** cursor apply guard rejects the non-empty production state. No reset, deletion, rebaseline, new event, policy, migration, VM lifecycle or network change was performed. Host RAM was below the 4 GiB guest-start threshold, and the guest was already running.
- The isolated UAT browser tab was observed at the sign-in page; no authenticated UAT assertion ran during this continuation. Prior dated UAT PASS evidence remains separate and unchanged.
- **Recommendation: NOT READY FOR ACCEPTANCE.** Remaining gates: owner-reviewed non-destructive cursor recovery; a fresh genuine FIM event and event-specific downstream verification; remaining authenticated UAT/Narrator assertions; one owner-selected app-mediated VM lifecycle action; and project-owner acceptance. M03–M06 remain accepted; M15 remains unopened.
## Collector pause and guarded recovery readiness — 2026-12-25 09:25 UTC

- **PASS:** guarded helper disabled the production Collector and restarted only the tracked backend after confirming cyberlab/public, cyberlab_app and loopback. API health is HTTP 200.
- **PASS:** read-only gap-rebaseline preflight reported 8,336 preserved alerts, 2 preserved quarantine rows and a stable two-read EOF of 7,512,427 for that run. The source advanced from EOF 7,505,012 observed in the earlier run.
- **NOT RUN:** no checkpoint apply. It remains gated on a fresh verified backup, owner approval, and a fresh stable source metadata read while holding the Collector lock. Existing alerts/quarantine remain untouched.
- Prior M07–M14 recommendation remains **NOT READY FOR ACCEPTANCE**.
- **PASS — regression:** complete M07 PostgreSQL test file 43/43 passed in the isolated test environment, with one existing Starlette/httpx deprecation warning. Ruff and Mypy passed on the changed backend modules; diff check passed.


## Live revalidation — 2026-12-25 09:37 UTC

- **PASS — UAT target and Dashboard:** separate read-only runtime/migration checks confirm the isolated `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic revision `20261221_03`, non-superuser role separation and loopback. The owner is signed in and the Dashboard renders. This is UAT-only evidence.
- **PASS — Wazuh Agent connectivity:** the pinned, CA-verified read-only Manager API reports the Windows Agent active. No enrollment, key, service, firewall or network changes occurred.
- **PASS — rebaseline preparation:** production Collector remains disabled; read-only preflight reports the expected gap state and preserves all 8,336 alerts / 2 quarantine rows, with EOF 7,540,972 for that run. Fresh custom-format backup passed archive-list verification (387 entries, 1,000,855 bytes; checksum in `LIVE-INTEGRATION-RESULTS.md`).
- **NOT RUN — checkpoint apply:** no owner approval has been received. Apply must redo stable-EOF/source/checkpoint guards under the advisory lock; backup creation alone does not authorize the write.
- **Final recommendation: NOT READY FOR ACCEPTANCE.** A genuine post-rebaseline event and full production evidence chain, remaining Browser UAT/Narrator checks, one owner-selected app-mediated VM lifecycle action and owner acceptance are still outstanding. No merge or M15.


## Production VM inventory — 2026-12-25 09:45 UTC

- **PASS — inventory and asset links:** guarded read-only production query confirmed five VMs, five links and observed states of one running, three stopped and one suspended; no observation is stale.
- **NOT RUN — lifecycle acceptance:** no power action was submitted. The inventory result does not stand in for an app-mediated lifecycle test.

## UAT notification and remaining acceptance gates — 2026-12-25 09:49 UTC

- **PASS — isolated notification center:** authenticated UAT Admin at `127.0.0.1:5177/dashboard` opened and closed Notifications; the panel showed `Live updates connected` and one UAT notification. The item was not marked read. This is not production Wazuh event evidence.
- **NOT RUN — Narrator speech:** no targetable Narrator window was exposed. A native-window activation attempt resolved to an unrelated Chrome window and failed before sending input. No action was sent to that page. Manual speech verification is still required.
- **NOT RUN — production alert chain after a clean checkpoint:** Collector remains disabled and cursor remains gap-marked. The backup is verified, but checkpoint-only EOF rebaseline still awaits explicit owner approval. No cursor apply or production record change occurred.
- **BLOCKED — real VM lifecycle:** inventory/link checks are read-only; no VM action was submitted. An exact VM/action is not selected, and the current UAT Dashboard reports one sample of 2.6 GB host RAM available—below the goal's 4 GiB stable-availability requirement. No new guest was started.
- **Final recommendation remains NOT READY FOR ACCEPTANCE.** No owner acceptance is inferred; M15 remains unopened.
- **Wazuh version note:** the live Manager and Windows Agent are 4.14.11-1. Official 4.14 release notes list 4.14.12 as released 2026-12-21, so the live build is one patch behind; no upgrade was authorized or attempted. The official 4.14 guide supports Ubuntu 24.04 and lists 2 GB/2 cores minimum (4 GB/8 cores recommended) plus 20 GB free on the `/var/ossec` volume before first start. The current guest meets the minimum and first-start disk threshold, but not recommended CPU sizing; sustained throughput is unverified. Public release notes do not state a per-patch end-of-support date.

## Active-goal revalidation — 2026-12-25 11:14 UTC

- **PASS — production state:** guarded target `cyberlab/public`, runtime role `cyberlab_app`, PostgreSQL/Alembic head `20261221_03`; 8,967 alerts, 1 incident, 1 notification and 0 enabled policies. API/UI and isolated UAT API/UI returned HTTP 200. No migration or data write occurred.
- **PASS — live telemetry readiness:** Manager API reports Windows Agent 001 active at `2026-12-25T11:11:20Z`. Cursor is healthy/no-gap/history-skipped at EOF `8,150,949`, with no pending bytes and no newer source bytes. The prior genuine event-chain evidence remains valid; no duplicate marker was created.
- **PASS — host/guest read-only:** pinned SSH verified Ubuntu 24.04.5 amd64, 2 vCPU, 3.8 GiB RAM, 55 GiB root LV / about 43 GiB free and Manager 4.14.11-1. UFW screenshot evidence confirms default-deny inbound and host-only scoped ports; NAT remains the default route, so full egress isolation is not proven.
- **PASS — Browser UAT additions:** 390px no-overflow and notification Escape/focus return PASS; no notification state changed. **NOT RUN:** real Narrator speech, since no targetable Narrator window/audio capture was available.
- **BLOCKED — app-mediated VM lifecycle:** no exact VM/action is selected. A single host sample showed 2.58 GiB available, below the active goal's ≥4 GiB across three stable samples required before guest start. No VM action or new guest start occurred.
- **Version/support:** the [4.x release index](https://documentation.wazuh.com/current/release-notes/index-4x.html) lists Wazuh 4.14.12 after the installed 4.14.11-1; the [5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) list 5.0.0 separately. The existing 4.14 installation and prior signature verification are retained; no package/repository changes occurred. Current [5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) specify 8 GB/4 cores, which this guest does not meet. Public references reviewed do not establish a specific 4.14 end-of-support date.
- **Recommendation:** still **NOT READY FOR ACCEPTANCE** until remaining lifecycle and Narrator/owner acceptance gates are resolved. M15 remains unopened.

### Latest state check — 2026-12-25 11:23 UTC

- **PASS — guarded reads:** PostgreSQL target `cyberlab/public`, loopback, runtime `cyberlab_app`; 8,979 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor is healthy/no-gap/history-skipped at EOF `8,161,940`, pending 0; source has no bytes after the cursor.
- **PASS — Agent/API:** the CA-verified API lists Agent 001 active at `11:23:00Z`; the pinned guest read confirms Manager `4.14.11-1` active and read-only alerts mount.
- **At 11:23 UTC:** the 12-record aggregate increase had not yet been classified as FIM. The 11:24 metadata follow-up below found no `syscheck` in the latest 12 alerts. No marker/policy was created. VM lifecycle remains unrun; host RAM sample is 2.71 GiB, below the ≥4 GiB/three-sample start gate. Narrator spoken output remains unverified.
- **Resource alternative:** host snapshot is 15.19 GiB visible RAM, 2.71 GiB available, 43% CPU load and D: 111.04 GiB free. The 8 GiB/4-core Wazuh 5.0 Manager minimum cannot be started with current RAM headroom; use a different higher-headroom host or wait for an owner-controlled resource window. This is planning evidence only; no service was deployed.

### Collector and alert classification refresh — 2026-12-25 11:24 UTC

- **PASS — Collector catch-up:** the read-only cursor probe observed two complete source records after EOF; after five seconds the production checkpoint had advanced, alert count increased from 8,982 to 8,985 and pending bytes returned to zero. This demonstrates the existing Collector is running against the real source.
- **PASS — safe metadata review:** the latest 12 alerts are Wazuh Manager agent 000 status rules `5501`, `5502`, `5715`; none has `syscheck`. Do not count these rows as the required FIM event. The previously approved genuine FIM event chain remains the event acceptance evidence.
- No collector restart/enable, production marker or policy change was performed. The already-running Collector wrote three genuine Manager-status alerts while catching up; no direct DB write was issued by the verifier.

### Latest read-only revalidation — 2026-12-25 11:35 UTC

- **PASS:** guarded production read reports 8,991 alerts, one incident, one notification, zero enabled policies; cursor healthy/no-gap/history-skipped at EOF `8,173,112`, pending bytes 0. Agent 001 is active by the CA-verified Manager API; the latest observed keepalive is `11:34:59Z`.
- **PASS with exposure note:** Manager is active; 1514 and 55000 bind host-only. Port 1515 binds all IPv4 addresses, while the owner-provided UFW evidence limits inbound enrollment to the host-only interface/address under default-deny inbound. No listener/firewall change was made.
- **PASS:** production and UAT API health plus both UI roots return HTTP 200. Chrome activation failed twice, so no new Browser UAT assertion ran.
- **Still NOT READY:** Narrator spoken output, app-mediated VM lifecycle and owner acceptance remain open. The active lifecycle start gate remains three stable host samples at or above 4 GiB and an exact owner-selected safe VM/action. M15 remains unopened.

### Alert metadata and cursor follow-up — 2026-12-25 11:42 UTC

- **PASS — safe classification:** a read-only, target-guarded query inspected metadata for 12 alerts since the prior review. All are low-severity Manager status rules `5501/5502/5715`; none contains a `syscheck` key. No raw payload or description was selected, and these rows are not counted as FIM evidence.
- **PASS — cursor:** the production cursor remains healthy/no-gap/history-skipped at EOF `8,175,928`, with no pending bytes or source tail. Current aggregates are 8,994 alerts / 1 incident / 1 notification / 0 enabled policies.
- No production write, policy change, marker, cursor apply, Wazuh change, or VM action occurred. The existing event-chain evidence remains separate; acceptance is still **NOT READY** pending Narrator, lifecycle and owner gates.

### Current Wazuh ingestion and FIM-chain check — 2026-12-25 17:29 UTC

- **PASS — current ingestion:** target-guarded read-only checks observed four complete source records and then a healthy cursor at EOF `8,184,283`, with no remaining bytes. Alert totals moved from 8,997 to 9,003 as the existing Collector processed real source records.
- The latest six alert rows are Manager status rules `5501/5502/5715`, level 3/low, all `syscheck=false`; they are not FIM evidence.
- **PASS — persisted genuine FIM chain:** alert `8521` is from the real Windows Agent/SFTP source, rule `554`, medium/level 5, with a `syscheck` record. Read-only joins show one incident, one linked notification and one successful auto-create audit. One successful filtered alerts CSV audit records 39 rows; the prior browser/download evidence confirms alert `8521` appeared once in that CSV.
- No new event, policy, export, database write, cursor apply, Wazuh change or VM operation was issued. Final owner gates remain Narrator speech, an owner-selected safe VM/action with required host resources, and explicit owner acceptance. M07–M14 remains **NOT READY**.

### Owner-provided Manager/UFW and isolated UAT refresh — 2026-12-25 17:34 UTC

- **PASS — screenshot evidence:** owner-provided guest console shows Manager active after restart, host-only TCP/1514 listening with accept queue `0/128`, and UFW active with default deny inbound, allow outbound, forwarding disabled, and only the approved host-only inbound rules for TCP/22, 55000, 1514 and 1515 on `ens193`. No listener or firewall configuration was changed during this refresh.
- **PASS — UAT read:** the authenticated isolated Dashboard at `127.0.0.1:5177` shows five VMs (1 running, 3 stopped, 1 suspended) and five linked assets. These rows are from `cyberlab_test`; they do not establish production inventory state.
- **OPEN / NOT READY:** Narrator spoken output, app-mediated lifecycle with one exact owner-selected safe VM/action, and owner acceptance. No new event, export, policy, production write, cursor apply, or VM operation was performed. M15 is unopened.

### Pinned guest and Agent status — 2026-12-25 17:38 UTC

- **PASS — guest identity/resources:** strict SSH host-key verification succeeded; Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, and 43 GiB free on the shared 54 GiB `/var/ossec` volume.
- **PASS — Wazuh runtime:** Manager is active with zero restarts. TCP/1514 and API/55000 bind to host-only; enrollment/SSH listeners bind wildcard, with the owner-verified UFW rule set restricting inbound traffic to the host-only source. Alerts SFTP mount is read-only.
- **PASS — Agent:** CA-configured read-only Manager API reports Windows Agent 001 active on 4.14.11, last seen at 17:38:10 UTC.
- **GAP:** NAT remains the default route and outbound is allowed, so full egress isolation is not established. **OPEN:** Narrator speech, an exact owner-approved VM/action for app-mediated lifecycle, and owner acceptance. No live state was mutated; M07–M14 remains **NOT READY**.
- The current-goal guest-start gate is three consecutive host readings with at least 4 GiB available. The one UAT Dashboard reading (~2.6 GB) is insufficient; no new sampling or guest start was performed.

### Wazuh release/support and authd cipher review — 2026-12-25 17:43 UTC

- Official [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html) list 4.14.12 (21 Dec) after the installed 4.14.11 (25 Nov). The current Manager/Agent are one patch behind; no update was applied. The public release page does not give a 4.14 EOL date, and commercial support eligibility is not claimed.
- Wazuh [5.0.0 notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) describe a new Indexer-backed architecture and migration from 4.14 as a new deployment. The [Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) list minimum 8 GB RAM/4 CPU cores and require Indexer credentials/certificates before Manager startup. The existing guest has 3.8 GiB/2 vCPU, so 5.0 is not a viable local alternative without new resources and an approved Indexer topology.
- **OPEN — cipher evidence:** 4.14.12 removes static-RSA key exchange from the default authd cipher list, but existing configs retain their previous value. Pinned SSH with `sudo -n` confirmed that interactive sudo is needed; current `<ciphers>` was not read. No Wazuh configuration change was made. The owner-run read-only inspection is outstanding.

### Host resource/lifecycle recheck — 2026-12-25 17:56 UTC

- **PASS — read-only:** three available-RAM samples at five-second intervals were `1.26 / 1.21 / 1.18 GiB`; CPU load was `42 / 50 / 68%`; D: free was `110.9 GiB`. VMware reports only the already-running `CyberLab-Wazuh`; VirtualBox reports no running VMs.
- **NOT READY — live VM lifecycle:** all RAM samples are below the active 4 GiB guest-start gate. No VM action or lifecycle job was issued. Owner still needs to select an exact safe VM/action, and any guest start waits for a later qualifying sample set.
- Browser automation was interrupted before the UAT URL loaded. UAT endpoint/DB guards passed, but no new browser assertion ran. Narrator speech and M07–M14 owner acceptance remain outstanding; M15 remains unopened.

### Production/Wazuh live status — 2026-12-25 18:00 UTC

- **PASS — production state, read-only:** DB guard confirms `cyberlab/public`, revision `20261221_03`, loopback and non-superuser migration role. Production UI/API root/health return HTTP 200 on loopback.
- **PASS — Wazuh API:** CA-verified read-only lookup reports Agent 001 active at 17:59:31 UTC on 4.14.11; two active agents total.
- **PASS — source/cursor:** 9,013 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor is healthy, no-gap, history-skipped at EOF `8,193,660`, no pending bytes; the pinned source read found no new bytes.
- No new event or production mutation was made. The previous genuine FIM chain remains the event evidence; Narrator, app-mediated lifecycle and owner acceptance remain open. M07–M14 is still **NOT READY**; M15 remains unopened.

### App/resource recheck — 2026-12-25 18:04 UTC

- **PASS — availability:** both production and isolated UAT UI/API remain loopback-bound and returned HTTP 200 for root/health.
- **NOT READY — lifecycle:** available RAM samples were 0.88/1.02/1.02 GiB, below the active ≥4 GiB guest-start gate. No guest or lifecycle job was operated. Narrator speech and owner acceptance remain outstanding; M15 remains unopened.

### Owner-run Narrator evidence — 2026-12-25 18:10 UTC

- **PASS — owner-reported speech/focus:** Narrator spoke a label; Escape returned focus to Notifications on the isolated UAT Dashboard.
- **NOT VERIFIED:** exact spoken page/button/panel/live-update labels are not recorded. Live VM lifecycle remains blocked by the unmet resource gate and the missing exact owner-selected VM/action. M07–M14 remains **NOT READY**; owner acceptance is pending.

### Manager cipher verification — 2026-12-25 18:12 UTC

- **BLOCKED — read-only ACL:** pinned SSH as the ordinary guest user received `Permission denied` for the Manager configuration file. The requested `<ciphers>` value is **NOT VERIFIED** pending interactive sudo. No configuration or permissions were changed.

## Incremental integration addendum — 2027-01-02 02:48 UTC

- **PASS — software integration:** added the permission-gated Alert-to-Incident creation path, using existing `alert_id` API support. The isolated PostgreSQL regression verifies exact alert association and `security.incident.create` audit. Frontend 67/67, ESLint, strict typecheck, Vite build (1,622 modules), and touched-file Ruff pass.
- **PASS — isolated Admin browser assertion:** started UAT only after verifying loopback `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, separated non-superuser roles; Collector remained disabled. Admin created Incident #2 from Alert #2408, saw the exact alert link and successful audit; read-only DB confirmed the association and one audit. No production write. Viewer browser role assertion remains NOT RUN.
- **Still not ready for final acceptance:** the real Kali-to-target path lacks a verified shared isolated network and a genuine target event; exact screen-reader speech and project-owner acceptance remain open. M03–M06 stay ACCEPTED. M07–M14 remains NOT READY; M15 is not started.
- Source checkpoint `56b063f75194d868156297b5440a25d524e65965` is pushed to `feature/final-live-integration`; no merge to `main` was performed.

## Wazuh guest availability recheck — 2027-01-02 03:03 UTC

- **PASS — read-only observation:** `D:\VMware\vmrun.exe list` showed only `D:\Ubuntu\Ubuntu 64-bit.vmx`; `CyberLab-Wazuh` was not running. Host TCP/22 and TCP/1514 checks to the configured Wazuh guest address both returned unreachable.
- **BLOCKED — approved guest start:** invoking `logs/uat/start-wazuh-manager-vm.ps1 -IgnoreRamGate` from the current non-elevated process returned `VM_START=BLOCKED reason=Administrator_required` before any VM action. No guest, service, network, database or configuration was changed.
- **Next exact prerequisite:** run that existing helper from PowerShell **Run as Administrator**. It verifies the registered VMX, expected NAT + VMnet1 NICs and VMware signatures, and starts only `CyberLab-Wazuh`; after its output is available, recheck SSH, Manager TCP/1514, Agent heartbeat and production collector health. M07–M14 remains **NOT READY** until live acceptance evidence and owner acceptance are complete; M15 is not started.

## Wazuh recovery and SFTP cursor preflight — 2027-01-02 03:12 UTC

- **PASS — approved VM/Agent recovery:** started only `CyberLab-Wazuh` in VMware Workstation. Read-only `vmrun list` showed that guest plus the already-running Ubuntu guest. Host-only TCP/22, 1514, 1515 and 55000 became reachable. CA-configured Wazuh API read-only lookup reports Windows Agent 001 active on 4.14.11, last seen `2027-01-02T03:08:12Z`.
- **PASS — Collector paused safely:** the production Collector helper passed its read-only database guard (`cyberlab/public`, `cyberlab_app`, loopback), restarted only the tracked backend, set the Collector flag false, and verified API health `ok`. Frontend was not restarted.
- **BLOCKED — read-only source preflight:** production DB cursor showed offset `75048`, `observed_file_size=0`, `gap=true`, `initial_history_skipped=true`. SFTP stat/read returned `FileNotFoundError`; guest read-only inspection found the approved alerts bind mount `inactive` and `disabled`, with the target path on the root volume rather than a mounted read-only source.
- **No data change:** no cursor `--apply`, migration, alert/incident insertion, source-file change, Collector re-enable, or additional policy was performed. Existing production rows remain untouched by this step.
- **Exact owner prerequisite:** from a PowerShell host session, run the following and enter the Ubuntu sudo password only at the interactive prompt:

```powershell
$key = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
ssh.exe -i $key -o IdentitiesOnly=yes -o "UserKnownHostsFile=$knownHosts" -o HostKeyAlias=cyberlab-wazuh -o StrictHostKeyChecking=yes -tt hungpham@192.168.184.130 "sudo /bin/systemctl start 'var-lib-cyberlab\x2dwazuh\x2dsftp-var-ossec-logs-alerts.mount' && sudo /bin/systemctl show 'var-lib-cyberlab\x2dwazuh\x2dsftp-var-ossec-logs-alerts.mount' -p ActiveState -p UnitFileState --no-pager && sudo /usr/bin/findmnt -no TARGET,SOURCE,FSTYPE,OPTIONS --target /var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts"
```

- After that output, verify the SFTP file and rerun read-only cursor preflight. Apply only if every previously approved cursor guard passes; then restore the Collector and perform the single benign FIM event chain. M07–M14 remains **NOT READY**; M15 is not started.

## Final software regression — 2027-01-02 05:26 UTC

- Backend full suite from `backend`: `.venv\Scripts\python.exe -B -m pytest -q --tb=short` — **PASS**, 212 passed, 0 failed, 13 subtests passed in 78.96 seconds. One existing Starlette/httpx TestClient deprecation warning remains. The PostgreSQL integration tests require `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL` to identify `cyberlab_test` and distinct roles; production `cyberlab` is rejected by the test guards.
- Backend quality: `.venv\Scripts\ruff.exe check app tests` — **PASS**; `.venv\Scripts\mypy.exe app` — **PASS**, 96 source files.
- Frontend from repository root: `npm.cmd test --prefix frontend` — **PASS**, 70/70; `npm.cmd run lint --prefix frontend` — **PASS**; `npm.cmd run typecheck --prefix frontend` — **PASS**; `npm.cmd run build --prefix frontend` — **PASS**, Vite 6.4.6 transformed 1,622 modules.
- The run produced no tracked-file changes; generated frontend build/dependency and test caches remain Git-ignored.
- **Live result unchanged:** owner output confirms the Manager source file exists but the SFTP bind target is currently unmounted. A non-interactive start attempt stopped at `sudo: a password is required`; no guest state changed. Cursor preflight/apply and downstream live verification remain pending the owner-run approved mount activation. M07–M14 is still **NOT READY**; M03–M06 remain accepted; M15 has not started.

## Live Collector and downstream FIM chain — 2027-01-02 21:36 +07

- **PASS — guarded source recovery:** owner enabled the approved SFTP bind mount in read-only mode. Cursor preflight returned `READY`; apply rechecked target, source generation, EOF, advisory lock and preserved production alert/quarantine rows. Historical source records were skipped, not imported. Collector enable helper verified `cyberlab/public`, runtime `cyberlab_app`, loopback and health `ok`.
- **PASS — genuine event:** one benign FIM marker generated Alert **9095** from `cyberlab-windows-host`, Wazuh rule `554`, level `5`. Production Alerts UI shows the matching event and healthy source.
- **PASS — downstream:** temporary global level-5 policy was active only around the approved single event, then disabled. Incident **#3** is auto-created and links to Alert **#9095**; the notification panel shows a new unread incident notice; Audit shows successful `security.incident.auto_create` and `report.export`; Dashboard shows 9,095 persisted events, healthy source and 3 incidents.
- **PASS — exports:** filtered production alerts CSV contains Alert 9095 in 43 rows and excludes raw JSON. Incidents CSV contains Incident #3; its current export format omits the alert-link ID, so the relationship is verified in Incident detail.
- **Still NOT READY:** a FIM event is not a Kali-to-target Simulation. Kali/Metasploitable2 shared isolation and genuine target event correlation are not verified; exact Narrator speech text and owner acceptance remain open. M03–M06 remain ACCEPTED, M07–M14 remain unaccepted, and M15 is not started. Detailed evidence: [`../m11-m14/E-PROD-FIM-CHAIN-2027-01-02.md`](../m11-m14/E-PROD-FIM-CHAIN-2027-01-02.md).

## Alert triage and notification follow-up — 2027-01-03

- A production triage request returned 503 because the PostgreSQL `FOR UPDATE` clause covered a nullable eager-loaded Agent join. The repository now locks only the alert row. A PostgreSQL integration regression verifies successful triage, duplicate conflict, persisted status and audit on `cyberlab_test`.
- The authenticated notification socket reported connected. The latest standalone alert has no incident link or notification record, consistent with the current incident-triggered notification contract. A frontend race that could drop a refresh request during an in-flight REST load is fixed and tested; the panel now explains why an alert without an incident does not create a notification.
- Backend integration 50/50; frontend 71/71; Ruff, MyPy, ESLint, typecheck and Vite build pass. The direct production backend restart command was blocked by automatic command review before execution; no runtime process or production data changed. Live triage after restart remains **NOT RUN**, so the running API is not yet verified against the fix.
