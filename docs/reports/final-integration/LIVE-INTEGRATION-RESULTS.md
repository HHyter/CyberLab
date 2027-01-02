# Kết quả tích hợp hạ tầng live

## Giao diện production và làm mới provider — 2027-01-02 04:49 UTC

- **PASS — Dashboard đã đăng nhập:** Admin production thấy 9.083 security event, 4 Wazuh status và 0 unclassified (tổng 9.087). Chọn “View Security events” mở `/alerts?event_category=security_event` và khôi phục filter.
- **PASS — Alert 9081 và CSV:** chi tiết Alerts hiển thị rule 554, medium/level 5, `security_event`, “File added to the system.” CSV Security alerts lọc security-event + medium có 42 dòng, gồm Alert 9081. Audit PostgreSQL ghi `report.export` với `result=success`, `row_count=42`.
- **HẠN CHẾ — downstream theo từng alert:** Alert 9081 chưa có incident link hay notification trực tiếp. Full chain thật đã xác minh cho Alert 8521 là riêng; lần này không tạo policy/incident. Badge Notifications có 2 unread nhưng không chứng minh liên quan Alert 9081.
- **PASS — inventory provider hiện tại:** UI `Refresh providers` do owner cho phép hoàn tất lúc 11:49:46 giờ local. Có 5 VM và 5 asset links; 1 VM running (`CyberLab-Wazuh`), 4 stopped; VMware/VirtualBox đều available. Không đổi power state.
- **BLOCKED — thu thập Wazuh mới:** Collector được pause bằng helper có DB guard (`cyberlab/public`, `cyberlab_app`). Manager API báo Wazuh 4.14.11 và Windows Agent active. Guest root xác nhận source file `alerts.json` 104.202 byte; SFTP target hiện không mounted và không có file. Checkpoint production `degraded/source_unavailable`, `gap=false`. Không `--apply`, bật Collector, policy hay event mới.
- **Cập nhật root/mount:** guest root metadata-only output xác nhận Manager `alerts.json` tồn tại, 104.202 byte, mode 640, `wazuh:wazuh`; SFTP target metadata không thấy file và `findmnt --target` ở snapshot mới nhất trả filesystem `/`. Production checkpoint vẫn `degraded/source_unavailable`, offset/observed 72.459, gap false, không partial; production có 9.087 alerts, 2 quarantine, 2 incidents, 2 notifications, 0 enabled policy.
- **Sửa công cụ:** thêm preflight/apply mode `--rebaseline-after-source-unavailable`. Nó chỉ nhận checkpoint unavailable không gap/partial, xác minh DB `cyberlab/public` + `cyberlab_app` + loopback, khóa Collector, hai EOF metadata đọc ổn định; khi apply kiểm tra lại checkpoint và counts rồi giữ nguyên records. PostgreSQL M07 security suite 49/49, Ruff và targeted MyPy PASS trên môi trường test; production apply chưa chạy.
- **Còn chờ:** bind mount `ro` hiện đang không gắn dù đã từng báo active ở snapshot trước. Phải xác minh mount và SFTP target trước khi live preflight; không ingest lịch sử, không apply cursor hoặc bật Collector trước khi guard đạt.

## Đính chính phân loại rule Wazuh — 2027-01-02

Các mục cũ bên dưới gọi rule `5501/5502/5715` là Manager status; cách gọi đó sai. Metadata rule nhận diện đây là PAM/SSH authentication hoặc session events. Chúng không phải Wazuh service status và không phải FIM. Rule `554` với nhóm `syscheck` là FIM evidence. Ghi chú này đính chính các mục lịch sử nhưng không thay đổi dữ liệu/evidence gốc. Bộ phân loại API/UI đã qua PostgreSQL/frontend regression và production browser click-through ngày 2027-01-02.

## Owner-provided UFW and post-restart recheck — 2026-12-25 11:01 UTC

- **PASS — Manager/firewall evidence:** ảnh console owner gửi sau lần restart hiển thị `wazuh-manager` active và listener TCP/1514 trên địa chỉ host-only của guest với hàng đợi `0/128`. UFW đang active, mặc định deny inbound, allow outbound, không forward. Bốn luật inbound được liệt kê chỉ cho nguồn host-only Windows vào guest trên `ens193`, TCP/22, 55000, 1514 và 1515.
- **PASS — production data-plane recheck:** truy vấn chỉ đọc xác nhận `cyberlab/public`, role `cyberlab_app`, loopback. Alembic head gần nhất đã xác minh là `20261221_03`; không chạy migration. Wazuh Agent 001 (`cyberlab-windows-host`) active, version 4.14.11, keepalive `2026-12-25T11:01:00Z`. Cursor `healthy`, `gap=false`, lịch sử ban đầu đã bỏ qua, offset khớp EOF `8,142,684`, pending `0`; lần đọc source tại offset không có byte mới.
- **PASS — app liveness:** production UI/API và isolated UAT UI/API trả HTTP 200; UAT vẫn dùng `cyberlab_test`. DB hiện có 8,958 alert, 1 incident, 1 notification và 0 policy bật. Con số alert tăng 9 so với quiet-window snapshot 10:52; do đó snapshot mới này không được mô tả là quiet. Chẩn đoán hiện tại không ghi DB hoặc đổi policy.
- **PARTIAL — egress isolation:** UFW cho phép outbound và guest vẫn có default route qua VMware NAT. Inbound host-only đã được xác nhận, nhưng không chứng minh full egress isolation. Không đổi firewall, route, listener hoặc VM configuration.
- **Còn mở:** Narrator speech thực tế; một thao tác lifecycle qua ứng dụng cho VM và action cụ thể do owner chọn; owner acceptance. Theo chỉ đạo mới nhất của owner, không dùng phép đo RAM làm gate. Chưa gửi lifecycle job, không cài/nâng Wazuh, không migrate DB, không mở M15. M07–M14 vẫn **NOT READY**.

## Production DB/Collector quiet-window recheck — 2026-12-25 10:52 UTC

- **PASS — target and migration history:** a read-only runtime query confirms `cyberlab/public`, role `cyberlab_app`, loopback; `db_migrate --target app --verify-head` confirms supported head `20261221_03`. No migration was run.
- **PASS — Agent and cursor:** Windows Agent `001` is `active`; checkpoint is `healthy`, no gap, history-skipped, offset equals observed size `8,134,494`, pending bytes `0`.
- **PASS — quiet-window observation:** production alert count `8,949` and latest ingest timestamp remained unchanged across two read-only PostgreSQL snapshots 35 seconds apart. No new alert row appeared during that interval.
- The verification commands were read-only; no manual source request, migration, policy change, VM action, or network/firewall change was initiated. The Collector remained enabled under its existing configuration. Existing Narrator, owner-selected lifecycle, current UFW-rule inspection, full egress-isolation and owner-acceptance gates remain open.

## Guest/network read-only recheck — 2026-12-25 10:47 UTC

- **PASS — SSH identity and guest facts:** connected with pinned `known_hosts`/`HostKeyAlias`; the ED25519 host-key fingerprint matched the previously reviewed identity. Guest reports Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, 55 GiB root LV and 43 GiB available on `/var/ossec`; `wazuh-manager` is active.
- **PASS — current listener/inbound probes:** Manager 1514 and API gateway 55000 bind to the host-only interface; enrollment 1515 and SSH 22 bind wildcard. Windows host-only TCP probes to 22/1514/1515/55000 all succeeded; the same probes against the guest VMware NAT address all failed. Alert-source bind mount is active and `ro`.
- **PARTIAL / NOT VERIFIED — firewall and isolation:** readable UFW defaults are input `DROP`, output `ACCEPT`, forward `DROP`. Exact live UFW rules and active status were not readable without interactive sudo (`sudo -n` returned “a password is required”). Guest default route still uses VMware NAT, so full outbound isolation is not established. No firewall, route, or VM configuration was changed.
- **BLOCKED — another guest start:** host has 2.54 GiB available in the latest one-shot preflight, below the active goal's stable ≥4 GiB start gate. No VM job or power action was submitted.

## Genuine production FIM chain và Collector session reuse — 2026-12-25 10:32 UTC

- **PASS — apply đã phê duyệt:** trước apply, backup custom-format `logs/backups/cyberlab_pre_wazuh_gap_rebaseline_20261225T093729Z.dump` đã được kiểm tra (387 TOC entries, 1,000,855 bytes, SHA-256 `d9a02df60aa931470d9f1ca19e05f82dab24c15da418afc0d0291ab0c438eea0`). Cursor tool kiểm tra exact `cyberlab/public`, sentinel/gap state, source generation/EOF, advisory lock và dữ liệu hiện có. Apply chỉ cập nhật checkpoint; số alert/quarantine tồn tại lúc apply (`8,336`/`2`) được giữ nguyên, không import hoặc xoá source/data.
- **PASS — cursor and Agent:** read-only follow-up thấy `cyberlab/public`, `cyberlab_app`, loopback, Alembic `20261221_03`; checkpoint healthy/no-gap, history skipped, offset/observed size `8,125,234`, pending `0`; Wazuh API báo Windows Agent `cyberlab-windows-host` active. Backend `127.0.0.1:8000/api/v1/health` trả `ok`.
- **PASS — real FIM downstream persisted:** genuine syscheck alert `8521` (rule 554, level 5, `added`, Windows Agent) được incident `1` liên kết, có notification match và audit `security.incident.auto_create` success. Policy acceptance tạm `id=1` được disable sau event; hiện không có enabled policy. Marker vô hại được giữ lại để tránh tạo alert xóa.
- **FIX/PASS — SSH/PAM telemetry rate:** Collector trước đây mở một SSH/SFTP session mới mỗi vòng poll; worker nay reuse một session SFTP read-only có `RejectPolicy` + known-host pin. Transport failure đóng session và retry ở lượt sau; settings change, source gap, shutdown đều cleanup. Sau guarded `-Disable`/`-Enable` backend restarts, target/health guard pass. Two read-only snapshots 35 giây cách nhau đều ghi 8,939 alert; snapshot sau không có record trong cửa sổ 45 giây. Không có lệnh SSH/SFTP mới được gửi trong khoảng so sánh.
- **Verification:** `pytest tests/test_wazuh_parser.py -q` 37 passed; `pytest tests/test_m07_security_postgres.py -q` 43 passed trong isolated `cyberlab_test`; Ruff and Mypy on changed Wazuh/Collector/test modules PASS. Một deprecation warning hiện hữu từ Starlette/httpx.
- **PASS — authenticated production browser/export:** Dashboard has 8,939 alerts/1 incident; filtering Alert ID shows #8521; detail confirms medium/rule554/Windows Agent/“File added”; Incident #1 links Alert #8521; Notification Center shows the matching unread Medium message; Audit shows `security.incident.auto_create` success with structured `alert id=8521`. Medium CSV downloaded locally: 39 rows, one row `id=8521`, 5,763 bytes, SHA-256 `816513DDAF302D4ABC10BA0D37630037B0EE1C7132129031E15CA48C7C84BCA8`; database confirms one successful `report.export` audit. Notification was not marked read.
- **Still open:** actual Narrator speech, app-mediated lifecycle for a VM/action selected by the owner and owner acceptance. UAT `5177` remains isolated test. M07–M14 remains **NOT READY**. No migration, Wazuh install/upgrade, network/firewall or VM power change.

## Provider sync and production asset link — 2026-12-25 08:47 UTC

- **PASS — stale runtime configuration resolved:** the tracked production backend had started before the ignored `CYBERLAB_VMX_ROOTS` setting included the CyberLab-Wazuh directory. Restarted only the tracked API/frontend with `scripts\stop.ps1` and `scripts\start.ps1`; backend health returned `ok` and the frontend returned HTTP 200. This did not restart or operate a VM.
- **PASS — live discovery and sync:** authenticated API discovery is complete with four VMware records and one VirtualBox record. The Admin refreshed `/vms`; the UI then displayed five persisted VM records: CyberLab-Wazuh running, three VMware lab VMs stopped, and Kali suspended.
- **PASS — asset creation/link:** the Admin used the visible **Create asset** flow for the unlinked CyberLab-Wazuh row. The asset detail page at `/assets/5` confirms it links to the observed VMware VM in `running` state. No guest hostname or IP was inferred; both remain unknown. The app selected type `server` and criticality `unknown`.
- **PASS — read-only post-check:** target is `cyberlab/public`, runtime `cyberlab_app`, server `127.0.0.1`; counts are 5 VM rows, 5 assets, and 5 one-to-one VM-asset links. Audit confirms successful `inventory.sync`, `assets.create_from_vm` for asset 5, and `inventory.vm_asset.link` for VM 5.
- No VM lifecycle command or migration was run. The pre-restart read-only job guard showed no queued/running job and one existing `uncertain` job; the uncertain record was not retried or changed. No Wazuh configuration or network setting was changed. The backend restarted with its existing local settings; this VM check did not revalidate background Collector activity or cursor state.
- This resolves the production 4/5 inventory/asset-link gap only. M07–M14 remains **NOT READY** while the event-specific Wazuh downstream chain, production CSV local save, actual Narrator speech, owner-selected app-mediated lifecycle and owner acceptance remain incomplete. M03–M06 remain accepted; M15 is unopened.

## Read-only provider and production inventory comparison — 2026-12-25 08:31 UTC

- **PASS — provider discovery:** the live VMware adapter reports complete inventory with four records, including running `CyberLab-Wazuh` and three stopped VMware VMs. The VirtualBox adapter reports one complete record, Kali suspended. Total discovered VMs: five. No lifecycle CLI was called.
- **PASS — production DB target/read-only:** the guard confirms `cyberlab/public`, runtime `cyberlab_app` and loopback. Production still contains four non-archived VM records, all four linked to assets.
- **GAP — fifth VM not synchronized:** the provider-observed `CyberLab-Wazuh` record is absent from production `virtual_machines`, so no fifth VM-to-asset association exists yet. This pass did not run `/api/v1/inventory/sync`, create an asset, or write production data. The next route is an Admin-authenticated provider sync followed by asset creation/link through the normal API/audit path.
- Wazuh agent rows are separate from VM/asset associations; both agent records remain unlinked. No ambiguous agent-to-asset mapping was inferred.

## Revalidation — persisted Wazuh FIM and cursor guard — 2026-12-25 08:23 UTC

- **PASS — production/read-only target:** `cyberlab/public`, runtime `cyberlab_app`, loopback. The guarded snapshot contains 6,401 alerts, 0 incidents, 0 notifications and 0 enabled policies. Backend health is `ok`; frontend root returns HTTP 200. Manager API reports two active agents; Windows Agent 001 last seen `2026-12-25T08:17:14Z`.
- **PASS — genuine FIM alerts persisted:** read-only PostgreSQL checks confirm alert IDs 145 and 146 belong to `cyberlab-windows-host`, carry Wazuh syscheck evidence, and match the approved benign marker. They are rule 554/level 5 and rule 550/level 7 at `2026-12-24T09:23:34.963Z` and `09:23:35.004Z`. This is evidence of upstream alert persistence only.
- **BLOCKED — cursor integrity remains visible:** checkpoint generation matches the bounded source read, but persisted status is `gap`, `gap_detected=true`, and `initial_history_skipped=true`; offset/observed size is 5,675,906. Source currently has 2,819 bytes after that offset, comprising three complete valid JSON records with no malformed or partial tail. Read-only `wazuh_cursor.py --skip-existing-history` returned `BLOCKED reason=source_or_state_guard_failed` because the database no longer has the empty checkpoint/alert sentinel required for baseline initialization. No `--apply`, cursor reset, source alteration, history import, or Collector control was performed.
- The ignored local environment flag is `CYBERLAB_SECURITY_COLLECTOR_ENABLED=true`; this setting alone is not reported as proof of worker state. Current DB/source snapshots are recorded above without exposing credentials or alert payloads.
- **NOT RUN / still open:** event-specific incident/notification/audit and CSV UI proof, local CSV save, actual Narrator speech, app-mediated lifecycle for an owner-selected VM/action, and owner acceptance. No production policy or new marker was created in this checkpoint. M07–M14 remains **NOT READY**; M03–M06 stay accepted and M15 is unopened.

## Production VM-to-asset links — 2026-12-25 08:10 UTC

- **PASS — target guard:** the pre-write check confirmed `cyberlab/public`, runtime role `cyberlab_app`, loopback, 4 active VMs, 0 active assets and 0 links.
- **PASS — real application workflow:** authenticated as Admin and used the RBAC/CSRF-protected create-and-link API for the four existing production inventory records (CentOS 8 64-bit, Metasploitable2-Linux, Ubuntu 64-bit, Kali VirtualBox). Names came from observed inventory; type is `other`, criticality is `unknown`, and unverified hostname/IP fields remain null.
- **PASS — verification:** the API and a read-only database query confirm 4 assets/4 one-to-one links. Audit contains four successful `assets.create_from_vm` and four `inventory.vm_asset.link` events by Admin. The session was logged out. No VM power, provider sync, migration, Wazuh, cursor, policy or network operation occurred.
- CyberLab-Wazuh was not a production inventory record and was left untouched. Existing five UAT links remain in isolated `cyberlab_test`.
- M07–M14 remains **NOT READY**: event-specific production incident/notification/CSV, local CSV save, actual Narrator speech, owner-selected app-mediated lifecycle and owner acceptance remain open.

## Production source recheck — 2026-12-25 08:01 UTC

- Read-only preflight guarded `cyberlab/public` as `cyberlab_app` on loopback. Counts: 5,411 alerts, 0 incidents, 0 notifications, 0 enabled policies.
- Cursor generation matches the read, with offset/observed size `4,745,952`, persistent `gap=true`, `initial_history_skipped=true`, and 0 pending line bytes. The bounded read returned 2,813 bytes with 3 complete valid JSON records and no invalid or partial lines. Raw payloads were not printed.
- No cursor apply, Collector control, production write, migration, policy change, FIM marker or Wazuh/VM/network change occurred. The prior one-event/policy authorization was already used; a new event-specific run requires a fresh scoped approval.
- Computer Use app/window inventory did not expose Narrator; spoken output remains **NOT RUN**. M07–M14 remains **NOT READY**.

## Browser UAT follow-up — 2026-12-25 07:51 UTC

- **PASS — VM asset association:** guarded UAT UI shows all five provider-observed VM records linked to one asset each. The link writes were completed in the earlier `07:32 UTC` UAT checkpoint; this follow-up made no additional asset or production DB writes.
- **FIX/PASS — keyboard focus:** `LifecycleControls` passes the original Start trigger into the shared dialog because the trigger becomes disabled while the dialog is open. Browser UAT confirmed Escape and Cancel both close the dialog and restore focus to Start. `Queue Start` was not activated and no VM lifecycle job/power change occurred.
- **Regression:** frontend test suite 62/62 PASS; ESLint, `tsc --noEmit`, and Vite production build PASS.
- **Still open:** production Wazuh event chain while preserving the recorded cursor gap, local production CSV file-save proof, actual Narrator speech, app-mediated lifecycle for an owner-selected VM/action, and owner acceptance. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 is unopened.

## UAT asset links — 2026-12-25 07:32 UTC

- Owner requested linking assets while the isolated UAT VM page was open. Before submission, read-only target guards verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback, distinct non-superuser runtime/migration roles. No production URL or credential was used in the UI.
- Through the UAT application, created one asset from each of the five discovered VM records and confirmed the detail page showed its linked VM. Only observed VM names were used; hostname/IP were left blank; asset type is `other`, criticality is `unknown`.
- Post-action read-only verification confirms 5 assets, 5 VM links, and five successful audit entries each for `assets.create_from_vm` and `inventory.vm_asset.link`. This is UAT acceptance evidence only; production `cyberlab` remains unchanged. No source tests were rerun because only isolated UAT records and documentation changed.

## Revalidation — 2026-12-25 07:22 UTC

- **PASS — Wazuh transport:** owner-run read-only snapshot shows `wazuh-manager` active, `wazuh-remoted` at 27 threads with `NRestarts=0`, TCP/1514 queue `0/128`, and one established host-only connection from the Windows endpoint. CA-verified API reports Agent 001 active with a heartbeat at `2026-12-25T07:18:52Z`. This supersedes the earlier disconnected/full-queue snapshot as current state; it does not explain the historical saturation. No service, enrollment, key, firewall or network change occurred.
- **PASS — production target and bounded source read:** read-only SQL target is `cyberlab/public`, runtime `cyberlab_app`, loopback. Cursor offset and observed size match at `3,125,122`, source generation matches, and `initial_history_skipped=true`; the persistent status remains `gap` / `gap_detected=true`. SFTP returned 2,819 bytes after the offset, containing three valid complete records, all level 3 from the Manager-local agent, rule IDs `5715`, `5501`, `5502`, with zero `syscheck` records. The current SFTP read itself reports no newly observed gap. No raw alert payload was printed.
- **Guard decision:** no `wazuh_cursor.py --apply` was run. The checkpoint is no longer an empty/missing-source sentinel and production alert data already exists, so its one-time initializer is not eligible; the persisted gap must remain visible. No history was imported, source file altered, or cursor changed. No Collector start/stop command was issued during this check.
- **PASS — UAT inventory view:** the existing `http://127.0.0.1:5177/vms` page displayed three stopped VMware entries with Start, `CyberLab-Wazuh` running, and Kali suspended with Resume. All five are shown unlinked. This verifies current observation/action availability only; no lifecycle action was clicked and the view is isolated UAT, not proof that a real job was executed.
- **Still open:** a new genuine Windows FIM event and event-specific production Dashboard/Notification/Incident/Audit/CSV chain; a locally saved production CSV; actual Narrator speech; an app-mediated lifecycle action for an owner-selected VM; and owner acceptance. Do not enable the global threshold policy or skip/clear the cursor gap. M07–M14 is **NOT READY**; M03–M06 remain **ACCEPTED**; M15 is unopened.

## Revalidation — 2026-12-25 07:10 UTC

- **PASS — provider discovery chỉ đọc:** cấu hình local-only VMX roots đã được làm mới; smoke ghi nhận VMware inventory complete gồm `CyberLab-Wazuh` running và 3 VMware stopped, VirtualBox inventory complete với Kali suspended. Không gọi lifecycle command.
- **PASS — current-source UAT:** sau DB/schema guard, restart chỉ API UAT `8014` trên `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; Collector/job worker tắt. UI `5177/vms` refresh hiển thị trạng thái và Start/Resume đúng cho các VM unlinked. Chỉ UAT provider observation/audit thay đổi.
- **FIX/PASS — socket transaction:** notification WebSocket trước đây giữ read transaction trong thời gian chờ; đã rollback transaction sau mỗi lần xác thực. PostgreSQL WebSocket test 2/2 PASS; hypervisor regression 43/43 PASS; sau restart không còn kết nối UAT idle-in-transaction.
- **NOT RUN / OPEN:** không gửi Start/Resume/Shutdown/Suspend trên VM thật. Production FIM event và event-specific Dashboard/Notification/Incident/Audit/CSV vẫn cần gate riêng; Narrator speech và local CSV save còn mở. Owner chưa nghiệm thu M07–M14.
- Production database/cursor/policy và production API không bị thay đổi trong lần này; M03–M06 vẫn ACCEPTED, M15 chưa mở.

## Revalidation — 2026-12-25 06:52 UTC

- **PASS — Agent/Manager:** CA-verified Manager API reports Agent 001 active on Wazuh 4.14.11, last keepalive `2026-12-25T06:52:29Z`. Owner-provided read-only guest output reports `wazuh-manager` active, `NRestarts=0`, 27 `wazuh-remoted` threads, TCP/1514 accept queue `0/128`, and one established host-only TCP connection. This supersedes earlier transport snapshots only; it does not explain the prior queue saturation.
- **PASS — target/schema and reachability:** production guard verifies `cyberlab/public`, runtime `cyberlab_app`, loopback; migration-role `db_migrate --verify-head` confirms `20261221_03`. Production and isolated UAT API/UI endpoints all return HTTP 200.
- **PASS with integrity warning — production ingestion:** read-only snapshot reports 2,450 alerts, 0 incidents, 0 notifications, and 0 enabled policies. Cursor offset is `1,964,105`; current source size observed by the bounded SFTP read is `1,968,994`. Source generation matches, but stored cursor state remains `gap=true` and history-skipped. Five complete JSON records after the cursor parsed successfully; 0 quarantined, 0 pending, and 0 records from Windows Agent 001 or FIM. No raw payload was printed.
- **PASS — isolated Browser UAT observation:** the already-authenticated UAT Audit page on `127.0.0.1:5177` rendered 85 records. No form or write control was used; UAT data is not production evidence.
- **NOT RUN / OPEN:** no new genuine Windows FIM event; no event-specific production Dashboard/Notification/Incident/Audit/CSV path or local CSV save. Policy remains disabled because the schema supports only global minimum-rule-level matching. Actual Narrator speech and app-mediated lifecycle for an exact selected VM/action remain NOT RUN. M07–M14 is still **NOT READY**.
- `db_migrate --verify-head` passed with the migration role. An auxiliary read-only query for `alembic_version` through `cyberlab_app` was denied as intended by least privilege; no write occurred. No application migration, event, policy, cursor, service, network or VM power change was made. Source tests were not rerun because source code did not change.

## Read-only recheck — 2026-12-25 06:34 UTC

- Wazuh API trả Agent 001 `cyberlab-windows-host` active, version 4.14.11, last keepalive `2026-12-25T06:33:47Z`. Owner-provided Manager snapshot: unit active, `NRestarts=0`, `wazuh-remoted` 27 threads, TCP/1514 queue `0/128`, một kết nối host-only established. Không có operational mutation trong lượt này.
- Read-only production guard xác nhận `cyberlab/public`, runtime `cyberlab_app`, `127.0.0.1`; migration role xác nhận revision `20261221_03`. Production API/UI và isolated UAT API/UI đều HTTP 200.
- Snapshot production: 1,613 alert, 0 incident, 0 notification, 0 enabled policy. Cursor đang theo generation `sftp-v3:first-line-sha256:705250d20c0cefb68bae7bff3fcf1895866d1d5e329e6f24d0cc1b57071d98c0`, offset/observed `1,178,500`, status `gap`, `gap_detected=true`, `initial_history_skipped=true`, pending 0. SFTP sample cùng generation đọc 2,813 byte gồm 3 JSON record hợp lệ, 0 invalid; source-level read báo `gap=false`. Cờ gap đã lưu vẫn được giữ nguyên.
- Tám alert mới nhất đã lưu và ba record nguồn trong sample chỉ thuộc local Manager (`5501/5502/5715`, level 3); không có syscheck. Đây không phải bằng chứng FIM từ Windows Agent. Không có incident/notification mới vì hiện 0 policy bật.
- Trang Audit UAT reload thành công, hiển thị 85 record; Dashboard UAT hiển thị dữ liệu cách ly. Không có thao tác ghi trên production hay UAT trong browser.
- **NOT RUN:** genuine post-cursor Windows FIM event và event-specific production Dashboard/Notification/Incident/Audit/CSV; Narrator speech (CUA audio capture yêu cầu model hỗ trợ audio input); app-mediated VM lifecycle. M07–M14 vẫn **NOT READY**.

## Collector đã bắt kịp source hiện tại — 2026-12-25 06:11 UTC

- **PASS — runtime restart có guard:** xác minh PID/start-time đúng của production backend/frontend rồi restart cặp loopback. Runtime-only override bật Collector; VM-job, inventory-sync và metrics workers vẫn tắt. Database/least-privilege guard, API health, OpenAPI và UI root đều PASS. UAT 8014/5177 không bị dừng.
- **PASS — Agent/source live:** Manager API báo Agent 001 `active`, lần cuối thấy lúc `2026-12-25T06:07:36Z`. Cursor thật tiến trong generation hiện tại và vẫn `gap=true`; số đọc chỉ đọc mới nhất là 625 cảnh báo, 0 incident, 0 notification, 0 policy bật. Snapshot source 263.466 byte / cursor 259.370 có bốn JSON alert hoàn chỉnh và 209 byte dở dang sau cursor.
- Metadata-only tail classification ghi nhận rule IDs `5501`, `5502`, `5715`, level 3; không có field/group `syscheck` trong mẫu đó. Không tạo FIM marker hoặc policy. Không xóa, reset hay rebase cursor.
- **NOT RUN — chuỗi trình duyệt có xác thực:** tab production chuyển tới `/login`; chưa có phiên Admin và không nhập credential. Dashboard/Notification/Incident/Audit/CSV live, lưu CSV cục bộ, Narrator và lifecycle qua ứng dụng chưa được nghiệm thu. M07–M14 **NOT READY**.
- **Ghi chú bằng chứng:** `.env` vốn đã có cờ Collector `true`; lần restart truyền rõ `true` cho Collector và `false`/rỗng cho worker khác. DB/cursor tiến sau restart; không dùng dữ liệu fixture.

## Đính chính cursor và dữ liệu production — 2026-12-25 06:01 UTC

- **PASS — guard DB chỉ đọc:** `cyberlab/public`, role `cyberlab_app`, loopback. Số liệu: 394 cảnh báo, 0 incident, 0 notification, 0 policy bật. Số cảnh báo tăng 47 so với checkpoint 05:41.
- **PASS — snapshot source/cursor chỉ đọc:** source generation hiện tại khớp cursor, offset byte 43.560, trạng thái vẫn `gap=true` / `source_status=gap`. Source 47.130 byte; còn 3.570 byte, phân tích được thành bốn JSON hoàn chỉnh, không có đuôi dở dang. Không in raw payload và lần kiểm tra này không phân loại bản ghi là FIM.
- **Đính chính:** `backend/.env` hiện đặt `CYBERLAB_SECURITY_COLLECTOR_ENABLED=true`. Chưa xác định môi trường hiệu lực của backend đang chạy hoặc tiến trình/hành động đã đẩy cursor và thêm hàng. Vì vậy nhận định trước đó rằng Collector đang tắt không còn đáng tin cho runtime hiện tại. Các lệnh chỉ đọc trong lần tiếp tục này không ghi production/cursor; không dừng hoặc restart service.
- Source/cursor production không còn ở EOF của generation cũ đã ghi trước đó; không rebase/reset. Incident/notification, Dashboard/Audit/CSV theo sự kiện, lưu CSV cục bộ, Narrator và VM lifecycle qua ứng dụng chưa xác minh. M07–M14 **NOT READY**.

## Wazuh transport và source-generation regression — 2026-12-25 05:52 UTC

- **PASS — read-only guest snapshot:** `wazuh-manager` active, `NRestarts=0`; `wazuh-remoted` has 27 threads and about 16.4 MiB RSS. TCP/1514 showed `Recv-Q=0`, `Send-Q=128`, and one established host-only session. This confirms the earlier full queue is no longer present in this snapshot; it does not identify why it filled previously. No service, firewall or network setting was changed.
- **PASS — isolated regressions:** parser/SFTP suite **36/36**; PostgreSQL Collector tests **2/2** in `cyberlab_test` disposable schemas; targeted Ruff **PASS**. One existing Starlette/httpx deprecation warning was emitted by the PostgreSQL test.
- The new tests verify that a missing previous SFTP generation starts the current source at offset zero with a visible gap, and that batch persistence keeps `source_status=gap`, `error_code=source_gap`, and `gap_detected=true` after ingesting a low-level fixture alert.
- **BLOCKED — production ingestion:** the real source generation still differs from the production cursor generation. Collector remains disabled. No cursor apply, real alert ingestion, FIM marker, policy mutation, production write, or VM operation occurred. M07–M14 remains **NOT READY**.

## Tóm tắt trạng thái mới nhất — 2026-12-25 02:29 UTC

M07–M14 vẫn **NOT READY**. Owner-run guarded start xác nhận VM `CyberLab-Wazuh` chạy; ba RAM mẫu là 5.30, 5.27, 5.28 GiB. Strict pinned SSH hoạt động. Wazuh Manager API tiếp tục báo Agent 001 `disconnected` (last seen `2026-12-24T15:49:46Z`); Agent key identity match trước đó là `KEY_MATCH=PASS`. Listener 1514 có hàng đợi `129/128`, host Agent ở `SYN_SENT`, và host probes cho 1514 thất bại trong khi 22/1515/55000 thành công. Kernel-wide counters là 3,318 ListenOverflows/ListenDrops; chưa quy toàn bộ counters đó cho Wazuh. Root-only `ossec.log` và `wazuh-control status` cần sudo tương tác; chưa restart hay sửa service/firewall. Production DB/cursor vẫn read-only tại EOF, không bytes mới. UAT API/UI còn HTTP 200, chỉ trên loopback/test database. Event chain production, Narrator và app-mediated VM lifecycle còn mở.

## Sửa lỗi verifier key Agent — 2026-12-24 23:34 UTC

- Owner chạy verifier và nhận `KEY_MATCH=BLOCKED reason=manager_key_read`. Rà soát source chứng minh remote wrapper đưa Base64 source ở `sys.argv[1]`, trong khi embedded verifier đọc vị trí này như nonce. `bytes.fromhex` thất bại trước khi đọc `/var/ossec/etc/client.keys`; thông báo cũ gán nhầm nguyên nhân.
- Đã sửa transport để bỏ Base64 argv trước `exec`, kiểm tra kích thước challenge và tách lỗi input khỏi lỗi đọc key. Regression fixture xác nhận nonce/proof/ID/name đến đúng vị trí: **PASS**.
- Owner đã chạy lại helper sau fix và nhận **`KEY_MATCH=PASS`**: local Agent ID/name/key khớp Manager record. Không thay key hoặc registration.
- Agent vẫn disconnected; TCP/1514 chưa kết nối được, trong khi TCP/1515 reachable. Cần chẩn đoán Manager daemon/socket/UFW/log bằng sudo; không restart hoặc chỉnh cấu hình trước khi có kết quả.
- Read-only Wazuh API `GET /manager/status` trả **HTTP 403** với role Collector hiện tại; không nâng role để chẩn đoán. Output body không được in.

## Owner HMAC confirmation and Browser UAT handoff — 2026-12-24 23:46 UTC

- **PASS — live identity check:** owner reran the corrected strict-SSH HMAC verifier and returned `KEY_MATCH=PASS`. Agent ID/name/key match the Manager record; no key, registration, service, or configuration was changed.
- **PASS — least privilege:** Collector identity receives HTTP 403 for read-only `GET /manager/status`. No API permission was broadened; daemon/UFW/log diagnosis still requires guest sudo.
- **PASS — runtime/resources snapshot:** production and isolated UAT processes are listening on loopback, including UAT API/UI `127.0.0.1:8014/5177`. Host snapshot: 5.69 GiB RAM available, 32% CPU load, 111.44 GiB free on D:. `CyberLab-Wazuh` was already running; no VM power operation was issued. This is a single host snapshot and is not a stability claim.
- **NOT RUN — new Browser UAT assertions:** current UAT tab is visibly at `/login`; no credentials or forms were submitted. Owner sign-in is needed before authenticated assertions can continue. Earlier dated UAT PASS evidence remains unchanged.
- **BLOCKED — live Agent/event chain:** key identity matches, but the latest verified Manager state remains disconnected and host TCP/1514 fails while TCP/1515 succeeds. No new FIM marker or production policy change was made. The prior one-event authorization is not reused.
- **Conclusion:** M07–M14 remains **NOT READY**. Production database, cursor, policy, Wazuh source, network, firewall, Agent service and VM state were not changed in this continuation.

## Agent transport queue observation — 2026-12-24 23:51 UTC

- **PASS — read-only host/guest state:** Windows `WazuhSvc=Running`; host-only TCP/1514 fails and TCP/1515 succeeds. Strict pinned SSH reports `wazuh-manager=active`.
- Guest `ss -lnt` reported the 1514 listener at Recv-Q 129 / Send-Q 128. The same unprivileged state-filtered query reported zero established and zero SYN-RECV sockets; `wazuh-remoted` process was present. These values are a diagnostic clue only; they do not establish the cause.
- A sudo read-only snapshot of unit state, socket/process details, and filtered recent Manager logs is requested. No restart, firewall/config edit, enrollment change, FIM marker, or production DB write occurred.

## Production cursor read-only recheck — 2026-12-24 23:55 UTC

- **PASS — target guard:** `logs/uat/read-live-wazuh-cursor.py` ran from the backend virtual environment in a read-only transaction and reported `cyberlab/public`, `cyberlab_app`, server `127.0.0.1/32`.
- **PASS — data/cursor integrity:** 347 alerts, 0 incidents, 0 notifications, 0 enabled policies. Cursor is healthy at offset and observed file size `19,222,528`, generation matches, `initial_history_skipped=true`, no gap and zero pending bytes. Pinned SFTP returned zero bytes at EOF.
- **NOT RUN — new event:** no alert bytes arrived; no marker, policy, incident, notification or CSV event chain was created. No DB, cursor, or source mutation occurred.

## Interactive Browser UAT continuation — 2026-12-25 01:56 UTC

- **PASS — isolated target and startup:** UAT launcher guard confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, non-superuser and read-only guard. API/UI were restarted with collector and job workers disabled; no migration ran.
- **PASS — Admin browser workflow:** owner signed into the current UAT UI and Dashboard loaded. The Notification Center opened with “Live updates connected” and one unread Medium notification; closing the panel left the unread badge unchanged.
- **PASS — local UAT CSV and audit:** `Download Security alerts CSV` produced local `cyberlab-alerts.csv`. UAT Audit Logs show a successful `report.export` for alerts with structured row count `2408` and no filter names.
- **Scope:** these are isolated UAT database records; they do not prove a genuine production Wazuh event or the production downstream chain. No production database, cursor, policy, source, service, or VM state was changed.

### Owner SFTP diagnostic and browser focus correction — 2026-12-24 09:02 UTC

- **PASS — owner-provided read-only guest evidence:** the alert bind-mount unit is `disabled` and `inactive`; `mount=not-mounted`. Manager-side source metadata reports `alerts.json` at **18,852,518 bytes**, mode `640`, owner/group `wazuh:wazuh`. The restricted SFTP view reports the file missing; directory traversal passes but file read fails.
- **BLOCKED — source visibility:** the Collector cannot read the existing Manager alert history through its restricted SFTP view. No mount, Collector, cursor, policy or database state was changed from this diagnostic. A source-visible identity/EOF preflight and the owner-approved history-skip decision are required before an apply or new event.
- **PASS — isolated UAT focus indicator:** current `cyberlab_test` login keyboard focus is visible with solid `rgb(36, 78, 183)` outline; calculated white-background contrast **7.37:1**. Frontend test 62/62, lint and build passed after the CSS change. This does not imply Narrator speech PASS.
- **NOT RUN:** actual Narrator speech; alert-backed production Dashboard/Notification/Incident/Audit/CSV; app-mediated live VM lifecycle. M07–M14 remains **NOT READY** and not owner-accepted.

### Cursor recovery guard và owner Manager output — 2026-12-24 08:42 UTC

- **PASS — Manager-side evidence:** ảnh owner gửi cho thấy các Manager process cần thiết đang chạy, `jsonout_output=yes`, `log_alert_level=3`; `alerts.json` và `alerts.log` tồn tại. Không hiển thị hoặc đọc raw alert payload trong lần này.
- **PASS — bounded diagnosis:** strict host-key-pinned SSH chỉ đọc xác nhận target bind mount `/var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts` chưa được mount. SFTP metadata adapter trả `source_missing=true`, 0 bytes; không đọc payload.
- **PASS — DB read-only guard:** đúng `cyberlab/public`, `cyberlab_app`, loopback, revision `20261221_03`; production alerts/quarantine đều 0. Cursor vẫn `sftp-v3:source-not-created`, offset/file-size 0, `degraded/source_unavailable`.
- **Software fix:** cursor guard giờ nhận đúng sentinel rỗng với `healthy/no error` hoặc `degraded/source_unavailable`; vẫn yêu cầu offset và observed size 0, không gap/history skip/pending line, không alert/quarantine. M07 PostgreSQL security/Collector suite **36/36 PASS**, targeted Ruff/Mypy **PASS**.
- **BLOCKED — live preflight:** database checkpoint guard mới **PASS** trong giao dịch chỉ đọc; full cursor preflight còn `BLOCKED` do SFTP source chưa hiện ra. Không dùng `--apply`, không gắn mount, không bật Collector/policy và không tạo marker.
- **Next owner evidence:** chạy lệnh chỉ đọc trong `OWNER-UAT.md`/chat để xác minh mount và quyền SFTP. Việc đặt cursor production tới EOF để bỏ qua lịch sử vẫn chờ owner phê duyệt. Event chain, Narrator, app-mediated VM lifecycle và M07–M14 owner acceptance vẫn chưa đạt.

### SFTP mount ordering and Manager-side FIM source — 2026-12-23 19:22 UTC

- **PASS — Manager source evidence:** owner-provided output confirms `jsonout_output=yes`, `log_alert_level=3`, and existing `alerts.json`/`alerts.log`. Privileged read-only metadata and filtered queries found 6,743 valid JSON lines and five records referencing the approved Windows FIM directory; four filtered records report Wazuh rule `5402`. Raw alert content was not printed or copied.
- **PASS — scoped mount repair:** the known bind-mount unit failed to load correctly because of a systemd dependency cycle. The reviewed repair was applied over strict host-key-pinned SSH after the unit matched the known baseline. It added `DefaultDependencies=no` and explicit local-filesystem/Manager ordering, verified the unit, disabled automatic activation and reloaded systemd. Read-only follow-up confirms `disabled`/`inactive`, `bind,ro`, and an unmounted target. The mount was not started.
- **PASS — production remains untouched:** a read-only PostgreSQL transaction confirmed `cyberlab/public`, loopback, runtime role `cyberlab_app`, zero alerts/incidents/notifications and one checkpoint still at `sftp-v3:source-not-created`, offset/file-size 0. No source payload was ingested and no production DB row was changed.
- **Open ingestion gate:** exposing this file while the Collector is enabled would cause the persisted missing-file sentinel to read from byte zero. The file contains thousands of pre-existing alert rows, including the approved FIM-path matches. Do not start the mount until an exact, guarded cursor-baseline strategy and handling of existing history have owner approval. A genuine Manager-side FIM record is not yet an application-side alert.
- **Isolated Browser UAT:** current-source `cyberlab_test` UAT (`m12_test_164f760d21a644baa506437ee4b6ab8a`, `20261221_03`, UI/API `5177/8014`) passed Admin login, Dashboard rendering and keyboard navigation to the Roles matrix. No permission mutation occurred; UAT records are not production evidence.

### Guarded cursor-baseline tooling — 2026-12-23 19:35 UTC

- Implemented a one-time operator CLI that defaults to read-only preflight and writes only with explicit `--apply`. It checks the exact `cyberlab/public` / `cyberlab_app` / loopback target, the untouched missing-source sentinel, zero existing alerts/quarantine, pinned SFTP generation/EOF metadata, and the Collector singleton advisory lock. It cannot start the mount, enable policy, create a marker or migrate schema.
- PostgreSQL collector/security regression file: **32 passed**. Ruff and Mypy passed. CLI help/parser passed. No production apply was run.
- Read-only preflight returned `BLOCKED` because the guarded SFTP target is intentionally unmounted. Production checkpoint remains at offset 0; no production alert or downstream record was written. A live apply remains behind an owner approval for the history-skip effect and follow-on event.

### Runtime and final acceptance refresh — 2026-12-23 19:50 UTC

- **PASS — current health only:** production API `127.0.0.1:8000/api/v1/health`, isolated UAT API `127.0.0.1:8014/api/v1/health`, and UAT UI `127.0.0.1:5177/` returned HTTP 200. PID/start-time records matched the project tracker; no process was stopped or restarted.
- **PASS — Git checkpoint:** branch `feature/final-live-integration` is clean and remote-synchronized at `939be02373bcdd73dcd0124778c49c16325213fb`. The cursor guard and reports were reviewed and secret-scanned; no merge occurred.
- **NOT RUN/BLOCKED:** no cursor apply, SFTP mount start, production event ingestion, downstream Dashboard/Notification/Incident/Audit/CSV event assertion, Narrator speech, or live VM lifecycle was performed. M07–M14 remain NOT READY and not owner-accepted.

### Fail-closed source identity check — 2026-12-23 19:54 UTC

- Initial cursor inspection now rechecks alert file size, mtime, and first-line generation; if those values change during inspection, the SFTP source raises an error instead of recording a potentially stale EOF baseline.
- **PASS:** fake-SFTP rotation regression; parser/SFTP suite **33/33**; PostgreSQL Collector/security suite **32/32**; targeted Ruff and Mypy. No live DB write or source mount occurred.
- The pending owner approval and live event, Narrator and safe VM lifecycle acceptance remain outstanding. Overall status remains **NOT READY**.

### Xác minh UFW hiệu lực và reachability — 2026-12-23 16:15 UTC

- **PASS — cấu hình inbound do owner cung cấp:** UFW `active`, mặc định `deny (incoming)`, `allow (outgoing)`, routed forwarding disabled. Bốn rule chỉ cho phép nguồn host-only `<WINDOWS_HOST_ONLY_IP>` vào `<WAZUH_MANAGER_HOST_ONLY_IP>` trên `ens193`: TCP/22, 55000, 1514 và 1515.
- **PASS — đối chiếu từ Windows:** `<WINDOWS_HOST_ONLY_IP>/24` thuộc VMware Network Adapter VMnet1. TCP/22, 1514, 1515, 55000 tới guest host-only đều kết nối được; cùng các cổng tới guest NAT `<WAZUH_GUEST_NAT_IP>` đều không kết nối được.
- **Giới hạn isolation:** guest vẫn có default route qua NAT `<NAT_GATEWAY_IP>` và UFW cho phép outbound. Inbound được giới hạn vào host-only; không tuyên bố guest bị cô lập egress hoàn toàn.
- **Không có mutation:** chỉ đọc rule/reachability; không đổi firewall, route, dịch vụ, VM, database hoặc Collector. Không tạo FIM event.

### Revalidation after owner VM listing — 2026-12-23 16:06 UTC

- Owner output confirms `vmrun list` contains exactly `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx`. Independent strict host-key-pinned SSH succeeds and confirms Ubuntu 24.04 amd64 with Wazuh Manager service active.
- Fresh CA-verified Manager API verification returns Wazuh `4.14.11`, two agents and Windows endpoint `001 / <registered-windows-agent> / active`. Windows Agent and VMware Authorization services are Running.
- Fresh host-key-pinned SFTP metadata read confirms `alerts.json` is absent and 0 bytes were transferred. No FIM event exists and production Collector remains disabled.
- Production and isolated UAT app/API health checks return HTTP 200 on loopback. No database, firewall or network change occurred; no RAM check was made.

### Current Wazuh/guest and topology refresh — 2026-12-23 16:00 UTC

- **PASS — guest and pinned identity:** current `vmrun list` shows `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx` running. Strict SSH with the stored host-key alias and `StrictHostKeyChecking=yes` succeeds. Guest reports Ubuntu 24.04 amd64; the Wazuh Manager service is active.
- **PASS — live Agent heartbeat:** current CA-verified read-only `WazuhManagerAPI.list_agents()` returns Wazuh `4.14.11`, two agents, and Windows agent `001 / <registered-windows-agent> / active`. Owner wrapper reports Agent `4.14.11-1`, Windows service Running and FIM only under the approved test directory; no event was created.
- **PASS — host-only reachability:** Windows can reach guest host-only ports 22, 1514, 1515 and 55000. All four probes to NAT address `<WAZUH_GUEST_NAT_IP>` are blocked. Guest addresses are host-only `<WAZUH_MANAGER_HOST_ONLY_IP>/24` and NAT `<WAZUH_GUEST_NAT_IP>/24`; default route still goes through NAT.
- **Topology limitation:** guest listeners show 1514 and 55000 bound to `<WAZUH_MANAGER_HOST_ONLY_IP>`; 22 and enrollment 1515 bind `0.0.0.0`. `sudo -n ufw status verbose` failed with “a password is required”; exact UFW policy/effective isolation is unverified. No firewall or network change was made.
- **PASS — collector source metadata only:** pinned SFTP reports `/var/ossec/logs/alerts/alerts.json` does not exist and returns zero payload bytes. Collector remains disabled; no event, checkpoint or production DB write occurred.
- **PASS — disk:** guest root LV is 55 GiB with about 46.5 GB available; the virtual disk is 60 GiB. RAM was not measured, per owner instruction.
- Production and isolated UAT UI/API remain HTTP 200 on loopback. Narrator speech, app-mediated VM lifecycle and production event chain remain open; M07–M14 are not owner-accepted.

### Recheck sau owner-run Windows Agent wrapper — 2026-12-23 15:45 UTC

- **PASS — owner-run Agent configuration:** owner output from `stage-and-install-wazuh-windows-agent.ps1` reports Wazuh Agent `4.14.11-1`, service `Running`, connection `connected`, approved Manager/enrollment ports, and FIM limited to `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. The verified partial install was reused; MSI was not rerun and no FIM event was created.
- **Current Manager status is not verified:** a subsequent host read-only check reports `vmrun list` with zero running VMs and strict pinned SSH to `<WAZUH_MANAGER_HOST_ONLY_IP>:22` timed out. `VMAuthdService` is Stopped. A start request for the approved exact VMX returned `vmrun: Unknown error`; starting the service from the non-elevated process was denied before VM state changed. The VM's `.vmss` file was preserved. Therefore the wrapper's `connected` result is historical/last-known, not a current independent heartbeat.
- Post-attempt inspection found no `vmware-vmx.exe` for this guest and no `.lck` directory. The VMX and `.vmss` timestamps remain at their prior values; no cleanup or state-file edit was performed.
- **PASS — app availability:** production API/UI `127.0.0.1:8000/5173` and isolated UAT API/UI `127.0.0.1:8012/5175` each return HTTP 200. All listeners are loopback-only. UAT uses the existing guarded `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, with Collector disabled.
- Owner explicitly instructed to skip RAM measurement. No additional RAM check was used as a gate. Production database and records, network, firewall, and all VM configuration remained unchanged; production Collector was not enabled and no alert/event was created.
- **Next required owner action:** in an Administrator PowerShell, start `VMAuthdService` and run `configured vmrun.exe path -T ws start <VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx nogui`; then provide only the non-secret output so Manager and Agent can be reverified. Do not remove suspend/lock files or edit VMX settings.
- M07–M14 remain **NOT READY**. Genuine production FIM ingestion still requires the previously requested explicit approval for the policy/Collector/one-event scope. Narrator speech and application-mediated VM lifecycle acceptance remain open.

## Windows Agent xác nhận kết nối — 2026-12-23 09:54 UTC

- Owner-run elevated wrapper báo Agent `4.14.11-1`, service `Running/Automatic`, kết nối `connected`; Manager address/enrollment ports match the approved host-only deployment. FIM scope remains the approved local test directory; Windows Event Logs, Syscollector, SCA, rootcheck and Active Response are disabled.
- Independent read-only `WazuhManagerAPI.list_agents()` verification returned Manager `4.14.11`, two agents, and the named Windows endpoint `active`.
- No event was created. `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`; no production checkpoint, policy, alert or downstream record was written. The genuine-event chain remains blocked on the pending scoped production approval.
- The dedicated Wazuh guest remains the active VM. Its NAT default route is still present; complete egress isolation is not claimed. No VM power state or network setting changed in this check.

**Cập nhật cuối:** 2026-12-23 08:42 UTC
**Kết luận:** Wazuh Manager 4.14.11-1 và genuine benign FIM→Collector flow đã PASS trước đó trong schema cô lập `cyberlab_test`; đây không phải production ingestion. VM Wazuh hiện đang chạy, Manager/API gateway active. Windows `WazuhSvc` đang Running nhưng Wazuh Manager API chỉ liệt kê agent nội bộ `000`; Windows Agent heartbeat chưa PASS. Wrapper từ chối recovery khi service Running; cần Admin diagnostic chỉ đọc trước khi sửa. Production `cyberlab` chỉ được truy vấn read-only ở revision `20261221_03`, không nhận event mới. Production event chain, live VM lifecycle, spoken screen-reader và M07–M14 owner acceptance vẫn BLOCKED/NOT RUN. M03–M06 giữ ACCEPTED; không mở M15.

## Kết quả xác minh

### Recheck chỉ đọc — 2026-12-21 08:05 UTC

- Lần tạo dump đầu tiên dừng trước khi lưu archive vì helper SQLAlchemy đã mở transaction trước lệnh đặt chế độ read-only. No database write occurred; chuyển sang Psycopg trực tiếp và exported snapshot. Kết quả phục hồi được ghi trong [RECOVERY-LOG.md](../m11-m14/RECOVERY-LOG.md).

- PostgreSQL 18.7 service `postgresql-x64-18` đang Running/Automatic. Target guard xác nhận `cyberlab`, role `cyberlab_migrator`, `127.0.0.1:5432`; revision thực tế `20261219_02`, local head `20261221_03`. Bảy relation còn thiếu; `assets.group_id` chưa có. Query read-only xác nhận production vẫn giới hạn action VM theo schema cũ.
- Đã đếm chính xác 32 bảng và xác minh quyền mà không đọc row payload. Snapshot local `logs/reviews/prod-pre-migration-20261221-074838Z.json` có SHA-256 `f22702dd396ba55fc5f6ea3f2ca98f47139e4dadb8456a0bbc7d79aa923b0248`; file nằm trong Git-ignored `logs` và không đưa row counts vào repo. Runtime role không có superuser flags, memberships, object ownership, schema CREATE hoặc audit UPDATE/DELETE.
- Host còn 4.31/15.19 GiB RAM; C: 22.67 GiB/D: 127.62 GiB. Chưa đạt guest-start gate 6 GiB. Listener UI/API/database chỉ bind loopback. `pg_dump`/`pg_restore` 18.7 có sẵn.
- Production backup đã hoàn tất trong thư mục riêng `%LOCALAPPDATA%\CyberLab\backups`, ACL chỉ current account/SYSTEM/Administrators. Archive 128,583 bytes, SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`; `pg_restore --list` 320 entries và data-only stream-to-NUL exit 0. Backup dùng cùng exported snapshot với read-only count baseline (32 tables, 125 rows). Backup cũ được giữ, không overwrite.
- Không dùng `logs\backups` vì ACL BUILTIN Users đọc/ghi. Chưa restore, migrate, ghi production data hoặc restart service. Backend/frontend 8000/5173 khớp PID tracker; UAT 8011/5174 được giữ.
- Git baseline `feature/final-live-integration` / `2829c978` = `origin/main`; 93 working-tree paths, 0 staged. Remote chưa có branch `feature/final-live-integration`; HEAD ahead 5 commits so với nhánh M07 do main merge history. `git diff --check` và high-confidence secret scan PASS; no commit/push.
- Regression evidence gần nhất: backend 167 passed + 13 subtests, frontend 60/60, typecheck/lint/build/Ruff/Mypy và isolated Alembic migration PASS tại 2026-12-20 22:39 UTC. Không có source/test code edits sau thời điểm đó; recheck hiện tại chỉ đọc và cập nhật report.

### Recheck chỉ đọc — 2026-12-21 07:37 UTC

- Host còn 5.70/15.19 GiB RAM; C: 22.71 GiB/D: 127.62 GiB. PostgreSQL `postgresql-x64-18` Running/Automatic; Wazuh service không có; VMware báo 0 running VM và VirtualBox list rỗng. Không bật guest.
- UI login 5173/5174 và API health 8000/8011 đều 200; listeners 5173/5174/8000/8011/5432 chỉ bind loopback. OpenAPI 8000 và 8011 đều 66 paths; networks/history/reset routes hiện trong source chưa có trong runtime. Runtime source parity: **FAIL**.
- `db_migrate --verify-head` trả exit 1. Kiểm tra follow-up đặt transaction read-only và rollback trên đúng local `cyberlab` xác nhận revision `20261219_02`; local head `20261221_03`. Production schema parity: **FAIL**; không có ghi/migration production.
- RC r17: 411 source files + `MANIFEST.sha256` (412 entries), 411/411 hash PASS, 0 custom high-confidence secret match; SHA-256 `9b1f51ae760a77826724381f78704be09805eebd80bd5068fc5d95b43f5aaa3e`. Tạo cục bộ trong ignored `logs/releases`, không deploy/publish. Nội dung báo cáo được bổ sung sau snapshot, code/config không đổi.

### Runtime và origin preflight chỉ đọc — 2026-12-20 22:56 UTC

- GET `/login` trên 5173/5174 và GET `/api/v1/health` trên 8000/8011 đều trả HTTP 200. Cả hai OpenAPI có 66 paths, vẫn thiếu Admin reset-password, `/api/v1/networks` và `/api/v1/monitoring/history`; runtime source parity FAIL.
- OPTIONS preflight từ `http://127.0.0.1:5174` tới UAT backend 8011 trả 200 và cho phép đúng origin. Đây không phải login/CSRF acceptance; không gửi POST, credentials hoặc browser input.
- Bốn listener app đều bind `127.0.0.1`. PostgreSQL 18 service Running; VMware/VirtualBox running lists rỗng; không có Windows Wazuh service.
- RAM host 5.91/15.19 GiB tại 22:52 UTC, dưới guest-start threshold 6 GiB. Không khởi động VM hoặc đổi host/service/network.

### Regression và Alembic trong test database — 2026-12-20 22:39 UTC

- `backend\.venv\Scripts\python.exe -B -m pytest -q --maxfail=1`: 167 passed, 13 subtests passed, exit 0; một cảnh báo Starlette/httpx.
- Frontend: `npm test`, `npm run typecheck`, `npm run lint`, `npm run build` đều exit 0; 60/60 tests và 1,619 Vite modules.
- Ruff PASS; `mypy app` PASS trên 94 source files.
- `python -B -m app.tools.db_migrate --target test` nâng một schema tạm trong loopback `cyberlab_test` từ revision gốc tới head `20261221_03`; công cụ cleanup đúng schema tạm. Không ghi vào production `cyberlab`.
- `compileall` mặc định bị WinError 5 khi Windows thay bytecode trong `__pycache__`; cùng source compile thành công với `-X pycache_prefix=.cache\python-bytecode`. Không đổi ACL.

### Host/provider refresh chỉ đọc — 2026-12-20 21:51:25 UTC

- RAM trống 5.50/15.19 GiB; ba CPU mẫu là 10.5%, 5.9%, 0.9% (mean 5.8%); ổ D: còn 127.63 GiB.
- VMware CLI `vmrun -T ws list`: 0 VM đang chạy. VirtualBox CLI `VBoxManage list runningvms`: 0 VM đang chạy. Không có Windows service `Wazuh*`.
- Guest-start preflight yêu cầu ít nhất 6 GiB RAM trống và hiện chưa đạt; không bật guest. Không gửi power command, không thao tác service, package, database hay network.
- Chữ ký APT Wazuh vẫn NOT RUN. Gpg4win 5.1.2 chỉ được tra metadata Winget; chưa cài verifier và không tải package Wazuh.
- Git read-only: `feature/final-live-integration` tại `2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`; working tree 93 path-diffs (70 tracked modifications, 23 untracked), 0 staged. Exact 17-file/two-commit approval is already present on `origin/feature/m07-wazuh` (`5e837f3`, `406a802`); tree matches HEAD. Current working-tree content differs from the approved patch (some filenames overlap). HEAD includes five merge commits already on `origin/main`, so no push of HEAD was attempted.

| ID | Kiểm tra | Kết quả thực tế | Evidence / lệnh | Trạng thái |
|---|---|---|---|---|
| LIVE-01 | PostgreSQL Windows service | `postgresql-x64-18` đang Running | `Get-Service postgresql-x64-18` | PASS |
| LIVE-02 | Kết nối production DB chỉ đọc | `cyberlab`, PostgreSQL 18.7, server `127.0.0.1/32`, `cyberlab_migrator`; revision `20261219_02` | SQLAlchemy transaction `READ ONLY`; chỉ in DB, role, địa chỉ, phiên bản và revision; xác minh lại 21:50 UTC | PASS |
| LIVE-03 | Runtime least privilege | `cyberlab_app`: không superuser/CREATEDB/CREATEROLE, không CREATE trên `public`, không UPDATE/DELETE `audit_logs` | SQL read-only qua `DATABASE_URL`, gồm role flags và `has_*_privilege` | PASS |
| LIVE-04 | Schema parity | Production `20261219_02`; local graph có head `20261221_03` (`20261221_02` parent); bảy relation mới absent trong `public` | SQL `version_num`/`to_regclass`; Alembic `heads --verbose`, `history --verbose`; verified 21:50 UTC | BLOCKED — không chạy migration production |
| LIVE-05 | UI/API reachability | `5173/5174` login và `8000/8011` health đều HTTP 200 | Loopback GET, rechecked 22:56 UTC | PASS — chỉ chứng minh process trả lời |
| LIVE-06 | Source parity | Cả 8000 và 8011 có 66 OpenAPI paths; thiếu Admin `/api/v1/users/{user_id}/reset-password`, `/api/v1/monitoring/history` và `/api/v1/networks` | GET `/openapi.json`, exact path membership, rechecked 22:56 UTC | FAIL đối với parity; chưa restart/deploy process |
| LIVE-06B | UAT allowed-origin preflight | `http://127.0.0.1:5174` được backend 8011 cho phép qua OPTIONS preflight HTTP 200 | `OPTIONS /api/v1/auth/login`; no POST/credentials | PASS cho CORS preflight; login/CSRF UI chưa retest |
| LIVE-06A | UAT task-owned process cleanup | Pre-existing 5174/8011 listeners còn hoạt động và được giữ nguyên. Hai process của current-source role retest trên 5175/8012 đã dừng; schema `m14_test_c9f2094f6e4e415988fe7b43e4b964c9` ở `cyberlab_test`, revision `20261221_02`, đã xóa sau guard. | `Get-NetTCPConnection` read-only; dừng đúng process session; SQL guard xác minh test DB, loopback, migration role/owner/revision trước `DROP SCHEMA`; xác minh schema absent | PASS — chỉ tài nguyên tạm do agent tạo; database và listener cũ được bảo toàn |
| LIVE-07 | HBA/listener | PostgreSQL service `postgresql-x64-18` Running; server báo `127.0.0.1,::1:5432`; `pg_hba.conf` có 4 active host rules, không `trust`, non-loopback/unresolved rule hay include | Service command line/data directory từ CIM; đọc trực tiếp `pg_hba.conf`; transaction read-only settings query | PASS; không thay config/restart |
| LIVE-08 | Wazuh hiện diện trên host | Không có Windows Wazuh service | `Get-Service` filter tên Wazuh, rechecked 22:55 UTC | PASS — kết quả xác nhận chưa cài |
| LIVE-09 | Hypervisor availability/state | VMware `vmrun -T ws list` 0 running VMs; VirtualBox `VBoxManage list runningvms` rỗng | Absolute CLI paths, read-only, 22:55 UTC | PASS — không thay đổi VM |
| LIVE-10 | Headroom trước guest | RAM trống 5.91/15.19 GiB; C: 22.74 GiB free; D: 127.62 GiB free tại 22:52 UTC. CPU sample mới không lấy được | CIM/drive read-only snapshot | BLOCKED — RAM dưới ngưỡng preflight 6 GiB cho guest 4 GiB; không khởi động guest |
| LIVE-11 | Manager/Agent/Collector workflow | Không có guest facts/SSH host-key acceptance/Manager API hoặc alert source đã xác minh | Không cài package, không SSH, không đọc guest | BLOCKED |
| LIVE-12 | Genuine event chain | Không có event thật để theo dõi từ agent đến notification/incident/report | Không tạo fixture trong production và không ghi alert giả | NOT RUN / BLOCKED bởi Wazuh source và phê duyệt live |
| LIVE-13 | CyberLab lifecycle job với VM thật | Chưa gửi Start/Stop/Resume/Restart job | Không có thao tác power state | NOT RUN — chờ target/owner live gate |
| LIVE-14 | Release package integrity | r15-final historical; r17 local: `logs/releases/cyberlab-m00-m14-final-integration-rc-20261221-r17-final.zip` | r17 has 411 project files + `MANIFEST.sha256` (412 entries); safe path/exclusion guard, 411/411 archive hashes and custom high-confidence secret scan PASS. SHA-256 `9b1f51ae760a77826724381f78704be09805eebd80bd5068fc5d95b43f5aaa3e`. Four final-integration reports and the M07–M14 owner UAT checklist were edited after packaging; no source code/config changed. Not deployed or published. | PASS — package integrity at build snapshot; exact current-docs archive NOT VERIFIED |
| LIVE-15 | Isolated current-source Browser UAT — network inventory | Trên loopback `5175/8012`, Admin đăng nhập vào schema ngẫu nhiên trong `cyberlab_test`; tạo network, link VM interface, gán IP, cập nhật network; Delete bị hủy và record còn nguyên. Audit API trả các event network/interface/IP. | Browser automation và PostgreSQL-backed API; cleanup guard buộc đúng DB, loopback, migration role và schema. Sau đó dừng đúng hai process tạm, xóa đúng schema; ports 5175/8012 không còn listen. | PASS cho Admin network slice; role matrix current-source chưa đầy đủ |
| LIVE-16 | Isolated current-source Browser UAT — Analyst/Operator/Viewer authorization | Analyst sampled route checks đã PASS trong lượt trước. Retest Operator/Viewer trên schema head `20261221_02` không vào được Chrome vì Windows desktop đang khóa; không có login/API mutation. | Trước dừng: API health 200 trên `8012`; Computer Use gặp Chrome profile picker và activation failure. Sau đó hai process tạm dừng và exact schema xóa có target guard. | Analyst sampled routes PASS; Operator/Viewer current-source, User CRUD và current-source accessibility NOT RUN — cần desktop unlock để chạy UI |

## Wazuh compatibility review

### Refresh chỉ đọc — 2026-12-20 23:01 UTC

- PostgreSQL Windows service `postgresql-x64-18` đang Running/Automatic. UI `/login` trên 5173 và 5174, API `/api/v1/health` trên 8000 và 8011 đều HTTP 200; các listener này cùng PostgreSQL 5432 chỉ bind loopback.
- Host còn 5.90/15.19 GiB RAM; C: còn 22.50 GiB và D: 127.62 GiB. Mức RAM thấp hơn ngưỡng guest-start 6 GiB; ba CPU samples một giây lúc 23:03 UTC là 3.7%, 3.1%, 4.5% (mean 3.8%). Không bật guest.
- VMware CLI đọc được danh sách `0` VM đang chạy; VirtualBox running list rỗng. Không có Windows Wazuh service. Không có thao tác power state hay cài đặt.
- Đối chiếu docs Wazuh hiện hành: Manager 5.0 riêng lẻ yêu cầu tối thiểu 4 CPU core/8 GB RAM; Quickstart all-in-one 1–25 agent là 4 vCPU/8 GB/120 GB. Guest 4 GiB không đạt yêu cầu công bố của Manager 5.0. Wazuh 4.14.11 vẫn là ứng viên 4.x nhưng sizing riêng cho Manager-only và hạn cuối hỗ trợ không được công bố; không đánh dấu topology phù hợp trước khi xác minh guest và topology thực tế.
- Sources: [Wazuh Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Quickstart](https://documentation.wazuh.com/current/quickstart.html), [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html).

Recheck tài nguyên/liveness lúc 23:12 UTC: 5.87/15.19 GiB RAM trống, CPU 2.6% mean qua ba mẫu một giây, C: 22.50 GiB/D: 127.62 GiB; PostgreSQL Running; 5173/5174 UI và 8000/8011 health đều HTTP 200. Guest-start gate 6 GiB chưa đạt.

### Đối chiếu tài liệu chính thức hiện hành — 2026-12-20 22:07 UTC

- Wazuh 4.14.11 là bản vá 4.x mới nhất được liệt kê. Adapter CyberLab nhận nhánh 4.x và giới hạn SFTP vào `/var/ossec/logs/alerts/alerts.json`; chưa xác minh contract path/protocol cho 5.x.
- Wazuh 5.0 yêu cầu Indexer credentials/certificates để Manager khởi động và dùng kiến trúc Manager kết nối trực tiếp Indexer. Do scope hiện tại không có Indexer, 5.0 không phải bản thay thế trực tiếp cho collector.
- Hướng dẫn cài Wazuh 4.14 mô tả server gồm Manager + Filebeat. Có hướng dẫn tắt Manager Indexer connector khi không dùng vulnerability detection, nhưng chưa xác nhận Manager + Agent không Filebeat lẫn Indexer là topology server được hỗ trợ. Trạng thái này giữ `BLOCKED` cho đến khi guest-isolated smoke test chứng minh service start, alert output cục bộ và API.
- Quickstart 4.14 đưa ra cấu hình 4 vCPU/8 GiB/50 GB cho 1–25 agents khi triển khai all-in-one; đây không phải mức tối thiểu Manager-only và không chứng minh guest 4 GiB/2 vCPU đủ tài nguyên.
- Tài liệu chính thức: [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [4.14 server guide](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html), [4.14 Indexer integration](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), [4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html).

### Host preflight mới nhất — 2026-12-20 22:11 UTC

- RAM trống 5.62/15.19 GiB, CPU 3 mẫu 2.2%, 10.5%, 4.7% (mean 5.8%), D: còn 127.62 GiB; VMware và VirtualBox cùng báo 0 VM đang chạy, không có Windows Wazuh service.
- RAM thấp hơn ngưỡng guest-start 6 GiB. Không bật guest, cài package, cấu hình SSH, thay network/service hoặc tạo alert thật. Không có package/signature verification mới.

### Runtime/PostgreSQL/Browser recheck — 2026-12-20 22:30 UTC

- GET UI `5173/5174` trả 200. OpenAPI API `8000/8011` mỗi bên có 66 routes; cả hai thiếu Admin reset-password, `/api/v1/networks` và `/api/v1/monitoring/history`. Không restart/deploy.
- `db_migrate --target app --verify-head` trả exit 1 vì production chưa ở head. Guarded read-only query xác nhận `cyberlab`, `cyberlab_migrator`, `127.0.0.1/32:5432`, revision `20261219_02`; bảy relation mới và `assets.group_id` đều chưa có. Không migration/data write.
- Host 22:28:40 UTC: RAM trống 5.43 GiB, dưới guest gate; không VM running, Wazuh service 0.
- Computer Use không kích hoạt được Chrome window; retry sau refresh cũng trả `failed to activate captured window`. Không gửi browser input; current-source UAT vẫn NOT RUN. Lỗi này không chứng minh desktop đang khóa.

- Tại ngày rà soát, Wazuh 4.14.11 là bản 4.x mới nhất được liệt kê, phát hành ngày 25-11-2026. Đây là candidate để kiểm tra tiếp vì CyberLab collector hiện tương thích contract 4.x; vẫn cần xác minh OS/architecture trong guest và package provenance/signature trước cài đặt. [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html)
- Quickstart 4.14 cho 1–25 agents đề xuất 4 vCPU, 8 GiB RAM, 50 GB cho triển khai chung Manager + Indexer + Dashboard. Con số đó không đại diện mức tối thiểu của Manager-only. Hiện chưa có sizing floor chính thức được xác minh cho Manager-only trong lab này; VM khai báo 4 GiB vì vậy chưa được coi là đủ.
- Wazuh 5.0.0 phát hành ngày 15-12-2026 và là major architecture change: WCS, detection chuyển sang Indexer và Manager-to-Indexer connector; hướng dẫn Manager 5.0 nói Manager không start nếu thiếu Indexer credentials/certificates. Vì yêu cầu hiện tại loại trừ Indexer và collector target là contract 4.x, 5.0 chưa phù hợp nếu không thay kiến trúc/adapter. [Wazuh 4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [Wazuh 5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Wazuh 5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html)
- Không cài Manager/Agent trong lần rà soát; chưa xác minh guest OS, free disk, package signature hoặc tài nguyên sau khi boot.

### Xác minh tài liệu đúng version và host snapshot mới nhất — 2026-12-20 21:07 UTC

- Tài liệu Wazuh 4.14 cho phép cài riêng package `wazuh-manager`; Filebeat là thành phần gửi alert/event sang Indexer; phần kết nối Indexer có thể bỏ qua nếu không dùng vulnerability detection; cấu hình Manager Indexer connector chấp nhận `yes` hoặc `no`. Điều này xác nhận cấu hình thành phần dự kiến cho local-file Collector mà không cần cài Indexer/Dashboard, nhưng không xác nhận dung lượng hoạt động đủ trên VM cụ thể.
- Giới hạn tài liệu: hướng dẫn gọi Wazuh Server là Manager + Filebeat. Mặc dù hai package được cài riêng và Filebeat chỉ chuyển dữ liệu sang Indexer, nguồn chính thức không nói rõ bỏ Filebeat là topology được hỗ trợ. Vì vậy Manager-without-Filebeat vẫn là giả thuyết cần live smoke test cô lập, chưa được xem là PASS.
- Quickstart 4.14 chỉ công bố khuyến nghị all-in-one 1–25 agent là 4 vCPU/8 GiB/50 GB; không tìm thấy sizing chính thức đã kiểm chứng cho Manager-only ở guest này. VMX đang ghi 4 GiB/2 vCPU, nhưng guest OS, free RAM/disk, processes và listeners bên trong guest vẫn chưa được đọc.
- Metadata repository được tải qua HTTPS vào bộ nhớ cho package amd64 `wazuh-manager=4.14.11-1`: 642,427,378 byte, SHA-256 field `73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167`. Không tải `.deb`; vì host không có GPG verifier, signed `InRelease` và checksum package chưa xác minh, không đánh dấu provenance PASS.
- Host read-only snapshot: RAM tổng 15.19 GiB, free 5.79 GiB; CPU 3 mẫu 2.85%, 3.48%, 0.91%; D: còn 127.63 GiB; không có Windows service khớp `Wazuh*`. Do RAM dưới ngưỡng guest-start 6 GiB, không khởi động VM. Nguồn: [Wazuh 4.14 architecture](https://documentation.wazuh.com/4.14/getting-started/architecture.html), [step-by-step server installation](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html), [Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), [Quickstart sizing](https://documentation.wazuh.com/4.14/quickstart.html).

## Cổng tiếp tục

1. Chờ host có RAM trống ổn định ít nhất 6 GiB trước khi dùng phê duyệt read-only đã có để khởi động Ubuntu guest 4 GiB; không khởi động ở snapshot hiện tại.
2. Owner đăng nhập guest console hoặc cung cấp SSH host key qua kênh an toàn; sau đó chỉ đọc `/etc/os-release`, `uname -m`, `free -h`, `df -h`, interface/routes/listeners và trạng thái package/service.
3. Xác minh isolation từ guest, chọn Wazuh release/OS/footprint và cố định package provenance/hash/signature. Chỉ sau đó mới chuẩn bị gate cài Manager/Agent/Collector với rollback, ports, credentials và exact target.
4. Chỉ tạo genuine benign FIM event sau approval cụ thể; ghi source evidence, UTC timestamps, dedupe/checkpoint, latency và toàn tuyến UI/audit/report.

## Migration/deployment approval packet — chưa thực thi

Production snapshot read-only 2026-12-20 21:50 UTC: `cyberlab`, PostgreSQL 18.7, `127.0.0.1/32`, revision `20261219_02`. Local tested head là `20261221_03`: `20261221_01` tạo `resource_metrics` append-only; `20261221_02` thêm network/interface/IP và permission `networks:manage`; `20261221_03` thêm asset groups/tags, `assets.group_id` và constraint restart. Bảy relation mới, cột và constraint absent trong production. Test migration mới nhất lúc 22:39 đã chạy đủ tới `20261221_03` trong schema dùng một lần của `cyberlab_test` và tự cleanup. Không tạo backup mới cho migration này và không có migration/data write production.

Backup/resource preflight read-only lúc 22:52 UTC xác nhận PostgreSQL `pg_dump`/`pg_restore` client 18.7 có sẵn; production database gần 0.010 GiB, C: còn 22.74 GiB, D: còn 127.62 GiB. RAM host còn 5.91/15.19 GiB, thấp hơn guest-start gate 6 GiB; CPU-counter sample không lấy được nên không ghi nhận CPU mới. Đây chỉ là disk/tool readiness, chưa tạo/verify backup archive và không phải migration approval.

Quy trình đề xuất sau khi owner duyệt đúng source+DB target:

1. Xác nhận lại `MIGRATION_DATABASE_URL` trỏ đúng `cyberlab`/loopback và role `cyberlab_migrator`; ghi revision, row counts, schema/index/constraints, trạng thái permission `networks:manage`, action values hiện có trong `vm_jobs` và effective grants vào local evidence có ACL hạn chế. Dừng nếu revision/schema/owner khác baseline hoặc có action chưa được constraint mới cho phép.
2. Tạo backup custom-format bằng PostgreSQL 18 `pg_dump` tương thích, prompt `-W`, lưu ngoài repository dưới `%LOCALAPPDATA%\CyberLab\backups`; kiểm `pg_restore --list` và SHA-256. Không đưa password/URI vào command line, log hay Git.
3. Chạy lại test migration/full backend regression trên `cyberlab_test`; chỉ sau approval cụ thể cho source/DB target/backup mới chạy một lần `python -B -m app.tools.db_migrate --target app`. `transaction_per_migration=True`: nếu revision sau lỗi, dừng và đọc lại `alembic_version`; không retry mù. Nếu revision đã là `20261221_03`, chỉ verify head và bỏ qua upgrade.
4. Kiểm tra revision, table/index/check/FK constraints và runtime least-privilege. Row counts của bảng nghiệp vụ hiện có phải giữ nguyên; chấp nhận duy nhất các insert idempotent theo migration `20261221_02`: permission `networks:manage` tối đa +1 và các liên kết `admin`/`operator` tối đa +2, có đối chiếu giá trị trước/sau. Các bảng `resource_metrics`, `networks`, `network_interfaces`, `ip_addresses`, `asset_groups`, `asset_tags`, `asset_tag_links` phải bắt đầu rỗng; không nạp fixture. Sau đó mới controlled-deploy source, kiểm health/OpenAPI và xác nhận sampler vẫn tắt. Bật sampler là gate riêng.

Rollback: không chạy downgrade vì revision forward-only. PostgreSQL transactional DDL rollback revision đang chạy; các revision trước đã commit có thể vẫn còn. Nếu source/API không ổn, dừng writes theo maintenance runbook và chỉ quay lại binary/source trước đó nếu tương thích với schema additive; không xóa bảng. Không chạy `pg_restore --clean` hay restore đè production. Nếu cần phục hồi dữ liệu, restore backup vào database/schema riêng, đối chiếu revision/counts và đọc API trước khi lập cutover plan riêng. Cutover/restore lên production cần approval mới. Đây là phương án trình duyệt, không phải thao tác đã được phê duyệt/thi hành.

## Final verification refresh — 2026-12-20 21:51 UTC

- Production DB được query bằng migration role trong transaction `READ ONLY`; runtime role được xác nhận là non-superuser, không CREATEDB/CREATEROLE/CREATE schema và không UPDATE/DELETE `audit_logs`. Một lượt query trước bằng runtime role không thể đọc `alembic_version`; đây là đúng least-privilege boundary, không phải schema defect. Đã chuyển inspection sang migration role, không đổi quyền.
- Alembic `heads/history` PASS, một head `20261221_03`; production vẫn `20261219_02`. Không migration/write production.
- Runtime UI/API ports 5173/8000 và 5174/8011 đều trả 200. Hai backend cũ chưa expose Admin password reset, resource history hoặc network routes của working tree; không restart service đang dùng.
- Host: 5.50 GiB RAM trống, CPU mean 5.8%, D: 127.63 GiB free; VMware/VirtualBox running lists đều rỗng, Wazuh services 0. Guest chưa start do RAM dưới 6 GiB.
- Full source regression đã PASS: backend 167 + 13 subtests, frontend 60/60, strict typecheck, ESLint, Vite build 1,619 modules, Ruff, MyPy 94 files, compileall và migration drift check. Một deprecation warning còn lại.
- Custom secret scan trên 93 candidate paths: không tìm thấy high-confidence key, credential URL, provider token hoặc user/workspace-specific path. `git diff --check` PASS; package-lock không đổi. Không stage/commit/push working-tree paths vì chúng không thuộc exact 17-path approval.
- Browser UAT evidence trong LIVE-15/16 là historical; chưa lặp lại sau head `20261221_03`. Role/accessibility assertions còn mở, Wazuh/genuine event và owner acceptance chưa có bằng chứng live.
## Bổ sung xác minh live — 2026-12-21 11:39 UTC

Phần này thay thế các nhận định cũ về schema production và guest đang tắt ở các mục lịch sử phía trên. Đây không phải nghiệm thu M07–M14 của owner.

 - Kiểm tra PostgreSQL chỉ đọc trên production đã xác nhận database `cyberlab` ở Alembic revision `20261221_03`, có 39 bảng cơ sở trong schema `public` và đủ bảy relation M04–M14 (`resource_metrics`, bảng network và bảng asset group/tag). Hiện `resource_metrics` có 31 dòng; sáu bảng inventory mới có 0 dòng. Không sao chép fixture hoặc dòng UAT vào production.
 - API chính trên loopback cổng 8000 trả HTTP 200 cho health và OpenAPI; OpenAPI có 78 path, gồm network inventory, resource history và security agents. UI chính cổng 5173 trả HTTP 200. Cặp UAT 5174/8011 cũng trả HTTP 200, nhưng API chỉ có 66 path và thiếu network inventory/resource history; đây là process chạy source cũ, không phải bằng chứng UAT cho source hiện tại.
 - Git vẫn sạch trên `feature/final-live-integration`, tại `bcc9ca135613831267b81edbfb3e8b52105a03aa`.
 - Kiểm tra VMware chỉ đọc thấy đúng một guest đang chạy là `Ubuntu 64-bit`; VMX tồn tại, khai báo 4096 MiB, 2 vCPU, một adapter NAT và một adapter custom trên VMnet1. Đã ẩn VMX path và guest address. Adapter host VMnet1/VMnet8 đang Up. Console guest đang ở màn hình khóa yêu cầu PIN nên chưa xác minh được OS cài đặt, RAM/disk trống, route, listener và isolation thực tế.
 - Một snapshot host sau khi owner mở Ubuntu ghi nhận 15,19 GiB RAM tổng, 3,76 GiB còn trống, CPU 20%, ổ C: trống 22,3 GiB, ổ D: trống 123,6 GiB. Không mở thêm VM. Thử TCP/22 chỉ đọc tới địa chỉ VMware trả về cho guest cho kết quả đóng; không dùng credential SSH hoặc host key. Host có SSH client nhưng chưa xác minh SSH server trong guest.
 - Release notes chính thức liệt kê 5.0.0 (15-12-2026) là bản hiện hành và 4.14.11 (25-11-2026) là bản mới nhất của nhánh 4.x. Wazuh 5.0 Manager cần credential/trust của Indexer để khởi động; tài liệu công bố mức tối thiểu 8 GiB RAM và 4 CPU, cao hơn VM Ubuntu đang khai báo 4 GiB/2 vCPU. Tài liệu Wazuh 4.14 xác nhận alert mặc định được ghi vào `/var/ossec/logs/alerts/alerts.json` và có thể tắt Indexer connector; vì vậy 4.14.11 là ứng viên phù hợp với SFTP collector 4.x hiện tại. Tài liệu không xác lập mức tài nguyên tối thiểu có hỗ trợ cho Manager-only, cũng chưa chứng minh guest hiện tại chạy được. Không tải, cài hoặc khởi động package Wazuh.
 - Wazuh Manager API dùng cổng 55000/TCP; package manager hiện hành mặc định bind trên mọi interface nếu không giới hạn `host`. Kế hoạch an toàn nếu triển khai sau này là bind API vào đúng IP host-only VMnet1, xác minh certificate SAN/CA, và chỉ cho host collector truy cập. SSH/SFTP cũng chỉ được phép qua host-only với host key pinning, key riêng và account giới hạn đọc alert file. Hiện TCP/22 guest đóng; không có API/SSH/firewall change nào được thực hiện.
 - **Trạng thái:** đồng bộ database/source production PASS theo các phép kiểm trên; guest facts/isolation BLOCKED chờ owner đăng nhập và gửi console output đã khử IP; SSH trust/collector BLOCKED do TCP/22 đóng và chưa pin host key; sizing/topology Wazuh BLOCKED chờ OS/tài nguyên thực tế và approval theo phạm vi; pipeline FIM thật tới incident NOT RUN; owner acceptance NOT GRANTED.

Nguồn: [Wazuh release notes](https://documentation.wazuh.com/current/release-notes/), [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [Wazuh 4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html), [Wazuh 4.14 Indexer integration](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html) và [Wazuh 5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html).

## Current-source Browser UAT and host refresh — 2026-12-21 12:27 UTC

- Current-source UAT used a disposable schema in `cyberlab_test` at revision `20261221_03`, with services bound to loopback ports 8012/5175 and optional workers/collectors off. Browser evidence includes all four application roles and a direct post-fix Admin sign-in to Dashboard. The schema was not copied to `cyberlab`.
- A login state race was reproduced: login/profile API requests succeeded but the browser remained on `/login`. The auth-generation guard and session-probe 401 handling fix is now in source. Browser retest passed; automated frontend tests were 61/61, lint/typecheck/build PASS. See [Browser UAT](../m11-m14/BROWSER-UAT.md).
- Stopped only the task-owned UAT backend/frontend. `netstat` afterward showed production listeners on loopback 5173/8000 still present, and only TIME_WAIT entries for 5175/8012. Host memory then measured 3.34/15.19 GiB free; one VMware VM remained running under owner control. No guest power operation was issued.
- The guest’s VMware label and configured resources (4 GiB/2 vCPU, NAT plus VMnet1) are inventory metadata only. The console displays a Windows-style lock screen despite the `Ubuntu 64-bit` label; no terminal or `os-release` evidence was available. Actual OS, available guest RAM/disk, routes, listeners and isolation remain **BLOCKED**. SSH/22 was previously closed and no host key was pinned. Do not install or enable SSH without a scoped approval.
- Wazuh 5.0 remains the latest overall release, with Ubuntu 24.04/26.04, 8 GiB/4 CPU Manager minimum and Indexer trust requirements; this 4 GiB guest does not qualify for 5.0. The low-resource candidate 4.14.11 has different official requirements: Wazuh server minimum 2 GiB/2 CPU, recommended 4 GiB/8 CPU, and 20 GB free on the `/var/ossec` volume before first start. Its all-in-one Quickstart recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB. The guest metadata meets only the 4.14 Manager minimum; actual OS, free RAM/disk and isolation remain unknown. The 4.14 guide lists Ubuntu 16.04–24.04 and permits skipping Indexer connection setup when vulnerability detection is not used; default `alerts.json` is still written. A no-Indexer/no-Filebeat local alert-file topology is plausible but not live-tested. No package hash/signature was checked or package installed.
- **Remaining gate:** owner unlocks the already-running guest locally and supplies sanitized output of `cat /etc/os-release`, `nproc`, `free -h`, `df -h`, `ip -brief address`, `ip route`, and `ss -lntup`. No credential or unredacted address is needed. Then choose the exact supported Manager/Agent layout and seek scoped approval before installation. Collector trust must use a verified CA or pinned SSH host key and a read-only least-privilege account.
- Current official references: [Wazuh Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Wazuh packages list and checksum/signature procedure](https://documentation.wazuh.com/current/installation-guide/packages-list.html), [Wazuh installation assistant signature check](https://documentation.wazuh.com/current/user-manual/reference/installation-utilities/installation-assistant.html).
- Candidate-specific references: [Wazuh 4.14 Server requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html), [4.14 Quickstart sizing](https://documentation.wazuh.com/4.14/quickstart.html), [4.14 package list](https://documentation.wazuh.com/4.14/installation-guide/packages-list.html), [4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html), and [4.14 Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html).
- No Wazuh or real VM action was taken. Genuine FIM event → Collector → PostgreSQL → Dashboard → Notification → Incident → Audit → CSV remains **NOT RUN**; owner acceptance remains **PENDING**. M03/M04–M06 remain accepted. No migration, restart, commit, push, merge, or tag was performed in this refresh.

## Host/guest follow-up — 2026-12-21 12:41 UTC

- Read-only inventory now reports one VMware guest running under owner control and no running VirtualBox guest. Host RAM available in a point-in-time sample was 4.01/15.19 GiB. The guest was not started or stopped by the agent.
- Computer Use tried to select/activate the existing `Ubuntu 64-bit - VMware Workstation` window, refreshed app/window selection, and retried. Both activation attempts returned `failed to activate captured window`; no keyboard input was sent and no fresh guest-screen evidence was captured. The user's report that Ubuntu is open does not establish OS release, resources, routes, listeners or isolation.
- Candidate sizing correction: Wazuh 4.14 Manager-only minimum is 2 GiB/2 CPU, recommended 4 GiB/8 CPU; `/var/ossec` needs at least 20 GB free before the first Manager start. The 4.14 all-in-one Quickstart recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB. The VM metadata meets only the Manager-only floor. Package signature/hash and actual guest footprint remain NOT RUN.
- Evidence references: [4.14 Server requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html), [4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html). No install, SSH/firewall/network change, database change, real alert, or Git write occurred.
- Git remains at baseline `bcc9ca135613831267b81edbfb3e8b52105a03aa` on `feature/final-live-integration`: 12 changed files, 0 staged, `git diff --check` PASS, custom high-confidence secret scan 0 matches. No commit or push.

## Guest port recheck — 2026-12-21 12:51 UTC

- `vmrun getGuestIPAddress` succeeded for the running guest; its address was not printed or saved. Host-initiated TCP checks returned closed for SSH/22 and Wazuh Manager API/55000. This is a reachability observation only; it does not establish installed packages or exclude loopback-only services inside the guest.
- No credentials were tried and no SSH/Wazuh/firewall/VM/network/database setting was changed. The source Collector's host-key-pinned SFTP and CA-verified HTTPS paths remain correctly fail-closed until their respective trust and service prerequisites are established.

## Candidate package and current-source regression — 2026-12-21 13:06 UTC

- The versioned Wazuh 4.14 package list names the Ubuntu amd64 artifacts `wazuh-manager_4.14.11-1_amd64.deb` and `wazuh-agent_4.14.11-1_amd64.deb` and links a `.sha512` file for each. This establishes the intended artifact identity only. The package bytes, published digest comparison and package signature were not verified; **NOT RUN**. Do not treat documentation of the signing procedure as artifact verification. Actual verification is deferred until guest OS/architecture, free storage and the selected deployment path are confirmed.
- Current-source frontend regression after the auth-generation/401 race fix: `npm.cmd --prefix frontend test` 61/61 PASS; `npm.cmd --prefix frontend run typecheck` PASS; `npm.cmd --prefix frontend run lint` PASS; `npm.cmd --prefix frontend run build` PASS (1,619 modules). A single host sample immediately before build showed 4.11 GiB RAM available.
- No Wazuh package, SSH service, certificate, firewall/network setting or guest config was changed. Production PostgreSQL and running production app processes were untouched. Genuine FIM chain remains **NOT RUN**.
- Git remains on `feature/final-live-integration` at `bcc9ca135613831267b81edbfb3e8b52105a03aa`, equal to the remote branch. Current 14-path working diff is unstaged and has not been committed or pushed.

References: [Wazuh 4.14.11 package list](https://documentation.wazuh.com/4.14/installation-guide/packages-list.html), [Wazuh 4.14 Manager requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html), [Wazuh 4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html).

## Host reachability recheck after owner opened guest — 2026-12-21 13:05 UTC

- Read-only VMware CLI commands: running-VM inventory, `getGuestIPAddress`, and TCP probes to guest ports 22 and 55000. VMware still reports one running guest and a guest address; the address was neither printed nor saved. Both TCP ports remain closed. Host free memory was 3.95/15.19 GiB.
- The console was not controlled and no command/authentication was sent to the guest. The owner's statement that Ubuntu is open does not supply guest OS/release, free RAM/disk, route, listeners, package/service or isolation output. The only useful next action remains running the read-only console block documented in [OWNER-UAT.md](../m11-m14/OWNER-UAT.md).
- No VM power state, SSH/Wazuh service, firewall/network, production DB, application runtime or Git history was changed. Wazuh package signature and genuine event chain remain **NOT RUN**.

## Production loopback smoke — 2026-12-21 13:07 UTC

- Read-only GETs returned HTTP 200 for the production UI `http://127.0.0.1:5173/`, Health API `http://127.0.0.1:8000/api/v1/health`, and OpenAPI `http://127.0.0.1:8000/openapi.json`; OpenAPI exposes 78 paths. `Get-NetTCPConnection` showed listeners for 5173 and 8000 on `127.0.0.1` only.
- This confirms current loopback availability and documented API surface, not database connectivity, user workflows, collector connectivity, or Wazuh functionality. No write/migration was issued. The latest prior read-only production DB verification remains revision `20261221_03`.

## Wazuh 4.14.11 package integrity — 2026-12-21 13:14 UTC

- Downloaded the official Ubuntu amd64 Manager (`642,427,378` bytes) and Agent (`13,673,850` bytes) DEBs from `packages.wazuh.com` into `%TEMP%` only. `Get-FileHash -Algorithm SHA512` matched the corresponding HTTPS `.sha512` sidecar for both: **PASS — published digest match**. This verifies bytes against the fetched checksum files; it is not an independent package-signature verification.
- The Manager transfer was reset at `584,991,892` bytes. A read-only HEAD confirmed byte-range support and the transfer resumed to the expected full size; no partial file was installed or executed. Both public package files remain in `%TEMP%`, outside the repository, because the host policy rejected the cleanup command.
- `gpg` and `gpgv` are absent on the host. Embedded GPG/repository signature verification is therefore **NOT RUN**; no verifier was installed. Wazuh installation, guest-service changes, and real event generation remain gated on guest facts and scoped approval.

## Production Alembic head verification — 2026-12-21 13:18 UTC

- Executed `backend\.venv\Scripts\python.exe -B -m app.tools.db_migrate --verify-head`. Source inspection confirms this flag opens the configured migration connection, validates the explicitly named `cyberlab` database and supported schema head, and does not call Alembic upgrade. Output: `The cyberlab database is at the supported Alembic head 20261221_03.`
- **PASS — READ ONLY.** No migration, row write, service restart, or credential output occurred. The earlier live migration does not need to be repeated.

## Git checkpoint audit — 2026-12-21 13:22 UTC

- Branch: `feature/final-live-integration`. Local HEAD and `origin/feature/final-live-integration`: `bcc9ca135613831267b81edbfb3e8b52105a03aa`.
- Current diff: 19 modified paths, 0 staged. `git diff --check` PASS; high-confidence secret-pattern scan 0 matches. No commit or push was made. These 19 current paths are not the previously reviewed 93-path bundle, so the earlier exact-path authorization does not cover this working diff.

## Owner-opened Ubuntu host and VM metadata — 2026-12-21 13:25 UTC

- Read-only host sample: 15.19 GiB visible RAM, 3.87 GiB free. C: had 21.67 GiB free and D: had 123.61 GiB free. This is below the 4 GiB stable-free-RAM threshold for starting another guest; no guest was started or stopped by the agent.
- Read-only VMware CLI inventory reports exactly one running guest matching the selected `Ubuntu 64-bit` VM. VirtualBox reports no running guest. Local VMX metadata says 2 vCPU, 4096 MiB, one NAT NIC and one custom VMnet1 NIC; its host-local path is omitted from shared evidence. This confirms configured topology only, not the guest's live OS, free RAM/disk, routing, listeners or isolation.
- No host listener was found on Wazuh ports 1514, 1515 or 55000. This does not establish the service state inside Ubuntu.
- The owner reports Ubuntu is already open. No console input, guest authentication, SSH/configuration change, package installation, network/firewall change, database write or Git history change occurred. Guest-side read-only facts and host-key fingerprints are still needed before an installation target/topology can be approved. Genuine event chain remains **NOT RUN**.

## Wazuh package and Collector trust review — 2026-12-21 13:34 UTC

- Read-only source review: the CyberLab collector authenticates to Wazuh API over HTTPS using a configured CA bundle, calls only `POST /security/user/authenticate` and read-only `GET /manager/info` and `GET /agents`, and reads `alerts.json` via SFTP. SFTP loads only the configured known-hosts file, rejects unknown host keys, disables SSH-agent/default-key discovery and performs bounded reads. The collector worker is disabled by default and refuses incomplete trust settings. This is source evidence, not a live connection test.
- Offline Manager DEB inspection: the package archive contains a PGP clear-signed `_gpgbuilder` member. Its signature and signed archive-member digests have **NOT RUN**; the already recorded published SHA-512 matches remain a separate integrity check. The package was not executed or installed. Host has no GPG verifier in checked standard locations.
- Versioned Wazuh 4.14 API docs specify HTTPS by default on port 55000 and default `host: ['0.0.0.0', '::']`. Before any live start, the API must bind only to the verified host-only guest address; the presented API certificate must contain a matching SAN and the collector must trust its CA. Permit that API port only from the Windows host. Since the planned Agent is on the same guest, keep its Manager connection on loopback and do not expose 1514/1515 to other interfaces.
- Create a dedicated API identity limited to the exact manager-info/agent-read actions and verify its effective Wazuh RBAC policy. Use a separate SSH key-only account constrained to read-only SFTP (no shell or forwarding), with access only to active/rotated alert files; pin its host key in the collector's known-hosts file. Exact action names, effective permissions, file ACLs, bind and certificate SAN require live validation after guest facts and scoped approval.
- References: [Wazuh 4.14 API configuration](https://documentation.wazuh.com/4.14/user-manual/api/configuration.html), [Wazuh 4.14 API security](https://documentation.wazuh.com/4.14/user-manual/api/securing-api.html), [Wazuh 4.14 RBAC configuration](https://documentation.wazuh.com/4.14/user-manual/api/rbac/configuration.html), [package verification](https://documentation.wazuh.com/current/installation-guide/packages-list.html), and [offline DEB signature verification](https://documentation.wazuh.com/current/deployment-options/offline-installation/step-by-step.html).

## Guest reachability and local collector configuration — 2026-12-21 13:37 UTC

- Read-only VMware guest-IP lookup succeeded without printing or saving the address. Host TCP probes to guest 22 and 55000 both returned closed. This confirms the existing SSH/API prerequisite is not currently reachable from the host; it does not establish guest service state beyond those probes.
- The ignored local `backend/.env` was checked by variable name and non-empty state only. It has no Wazuh settings or explicit Collector enable flag; source defaults `CYBERLAB_SECURITY_COLLECTOR_ENABLED` to `false`. The running process environment was not inspected, so this is not claimed as a live worker-state check.
- No authentication, guest command, service/network/firewall/database mutation, or VM power operation occurred. Owner-provided guest facts remain pending.

## Runtime and production recheck — 2026-12-21 13:45 UTC

- PostgreSQL Windows service is Running. Production `--verify-head` returned `The cyberlab database is at the supported Alembic head 20261221_03` (**PASS, read-only**). No migration or row write occurred.
- GET checks returned HTTP 200 for UI/API pairs `5173/8000` and `5174/8011`. OpenAPI path counts are 78 on production API 8000 and 66 on the older UAT API 8011. All four listeners bind only to `127.0.0.1`; the 8011 process remains active and was left running.
- Host free RAM measured 3.78 GiB. No process or VM was stopped to change resource availability.
- The latest exact-target read-only UAT DB guard confirmed `cyberlab_test`, distinct non-superuser runtime/migration roles, and older UAT revision `20261219_02`. No UAT or production write occurred in this refresh.
- Wazuh, SSH, firewall/network, guest settings and VM power state were not changed. Guest-side facts and verified SSH host identity remain pending.

## Git/resource hygiene recheck — 2026-12-21 13:50 UTC

- Branch `feature/final-live-integration`, HEAD `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 19 modified paths, 0 staged. `git diff --check` and staged diff check PASS; high-confidence secret-pattern scan: 0 matches. No commit/push.
- Cleanup of the two exact task-created Wazuh DEBs in `%TEMP%` was rejected by host policy before execution. Both remain outside the repository (656,101,228 bytes total); no alternate deletion path was used.

## VMware console and verifier recheck — 2026-12-21 13:53 UTC

- Read-only Computer Use selected the already-open VMware window named `Ubuntu 64-bit - VMware Workstation`. The guest display showed a desktop background only; no terminal, OS release or guest-resource output was visible. No click, key, guest command, login or other VM input was sent. The VM label is not treated as OS evidence.
- Checked PATH and common GnuPG installation locations for `gpg`/`gpgv`; none were found. The CyberLab Python venv also has neither `pgpy` nor `openpgp`. No verifier was installed or downloaded. Package GPG signature remains NOT RUN; official SHA-512 sidecar comparisons remain PASS.
- Next evidence still requires the owner to run the documented read-only inventory block inside the guest terminal. Guest facts/SSH trust remain BLOCKED; no Wazuh, SSH, service, network, database or VM state was changed.

## PCIe boot recovery and Wazuh package verification — 2026-12-21 16:04 UTC

- Corrected the dedicated VM PCIe root-port/adapter-slot mapping after the owner-visible `No PCIe slot available for Ethernet0` failure. Settings and `vmware.log` confirm 4096 MiB, two vCPUs, NAT and VMnet1. The Workstation summary pane displays stale `1 GB`, while actual settings/log show 4096/4095 MiB.
- With three stable pre-boot samples 4.07/4.06/4.05 GiB and the owner's prior Power on attempt for this exact VM, started only `dedicated Wazuh VM`. It reached the Ubuntu Server 24.04.5 installer profile screen. Post-start RAM was 4.84/4.82/4.67 GiB; D: free was 119.8 GiB. No other VM was started.
- No Ubuntu credentials were entered and no install-to-disk action was confirmed. Wazuh Manager/Agent, SSH service, firewall, API, Collector or database were not changed. Installer now requires owner-selected guest identity/password and disk confirmation.
- Agent 4.14.11 embedded DEB signature: `gpgv` Good signature under official Wazuh key fingerprint `0DCFCA5547B19D2A6099506096B3EE5F29111145`; signed manifest MD5/SHA1/size values match all three archive members. Earlier Agent SHA-512 sidecar PASS remains; package was not installed. Manager signature/metadata verification remains PASS from prior evidence.
- Stable release review: Wazuh 4.14.11 remains the latest stable 4.x release listed; 4.14.12 is RC2 at this checkpoint, while 5.0.0 is latest overall. No source/version changed. 4.14 Manager-only minimum is 2 GiB/2 CPU; recommended 4 GiB/8 CPU; at least 20 GiB free on the `/var/ossec` volume is required before first Manager start. No-indexer standalone startup remains an unverified smoke-test gate.

## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Ubuntu Server and SSH transport checkpoint — 2026-12-21 16:20 UTC

- The owner-visible console shows a logged-in Ubuntu Server 24.04.5 LTS guest (x86_64, kernel 6.8.0-155-generic). This is the expected Server installation; no desktop GUI was selected. CyberLab remains the central UI and Wazuh Dashboard remains out of scope.
- Read-only host checks found the guest’s NAT address and verified TCP/22 reachability from the host VMnet8 adapter. VMX confirms NAT + VMnet1 and no bridged NIC. The address is intentionally omitted from this report. WSL OpenSSH retrieved the ED25519 host key; its public blob matches the cloud-init host key shown in the owner-provided console screenshot. The fingerprint is pinned locally under alias `cyberlab-wazuh`, outside Git. No authenticated SSH connection was made.
- The VMware virtual disk is 60 GiB, while the guest login banner reports a 27.86 GB `/` filesystem. Exact free bytes, partition layout, route/listener state and VMnet1 address remain unverified and must be read from inside the guest before Wazuh configuration.
- Last host RAM sample was about 2.71 GiB free, below the 4 GiB preflight target; package installation is deferred. No client private key was created; no guest credential was received or stored. No firewall/network, Wazuh package, production DB or existing VM state changed during this checkpoint.
- Wazuh Manager-only runtime, API/Collector setup, separate Agent endpoint, genuine FIM event chain, lifecycle UAT and owner acceptance remain **NOT RUN/BLOCKED**. The 4.14.11 package integrity results remain PASS; the actual runtime remains unverified.

## Read-only host/package recheck — 2026-12-21 16:37 UTC

- Host read-only status: 2.54/15.19 GiB free RAM; D: 115.32 GiB free; only `dedicated Wazuh VM` is running. PostgreSQL and CyberLab remain on loopback at 5432 and 5173/5174/8000/8011. No Wazuh service or 55000/1514/1515 host listener is present.
- Static read of the verified Wazuh Manager 4.14.11-1 DEB confirms its default config enables JSON alert output, the Indexer connector and vulnerability detection, and has the 4.x agent/enrollment ports 1514/1515 enabled without a specific interface binding in the shipped file. The package itself does not depend on Filebeat and conflicts with `wazuh-agent`. No package code was installed or executed.
- Owner said to proceed without treating current RAM as a stop condition. This does not supply missing guest-side evidence or a successful runtime test. Exact `/var/ossec` volume free space, both guest interfaces/routes/listeners and egress isolation are still required before first Manager start/configuration.
- Wazuh install, Manager/API/Collector/SFTP, separate Agent, genuine event pipeline, real VM lifecycle UAT and owner acceptance remain **NOT RUN/BLOCKED**. No service, network, database or VM state was changed in this check.

## Guest read-only verification over SSH — 2026-12-21 16:59 UTC

- **PASS:** owner-run read-only SSH collection reached the verified Ubuntu Server 24.04.5 LTS amd64 guest. The host-key fingerprint matches the pinned local alias. Host VMnet1 can reach guest SSH/22; 1514/1515/55000 remain closed. Evidence with exact private addresses is Git-ignored at `logs/reviews/wazuh-guest-facts-20261221.json`.
- **PASS (facts only):** guest has 2 vCPU, 3.8 GiB RAM (3.4 GiB available), and a 60 GiB virtual disk. NAT and VMnet1 host-only interfaces are present, with the default route over NAT and a connected host-only route over VMnet1. VMX has no bridge. NAT gives outbound access; this is not complete egress isolation. Listener baseline is SSH/22 on all addresses and loopback DNS; no Wazuh package or listener exists.
- **PARTIAL:** `/var/ossec` is absent, so it will use root. Root filesystem has 21,432,246,272 bytes free, just 1.432 GB above the documented 20 GB threshold. The verified Manager DEB has installed-size metadata of 1,215,163 KiB. First Manager start remains gated on post-install free-space verification and likely root-LVM growth within the existing 60 GiB disk.
- **NOT RUN:** UFW rule inspection (service state is `active`, but `sudo -n ufw status` returned no policy because no noninteractive privilege); UFW changes; LVM mutation; package installation/service start; Manager API/SFTP trust and RBAC; Windows Agent; genuine FIM event; PostgreSQL/Dashboard/Notification/Incident/Audit/CSV event chain.
- No application database, existing VM, route, firewall rule, package or service was changed. Host RAM at the next host-only check was 2.97/15.19 GiB free; owner directed that host RAM not stop this goal.

## Privileged guest preflight — 2026-12-21 17:03 UTC

- **PASS (read-only):** interactive-sudo command confirms UFW is **inactive**. Guest volume group is 56.95 GiB with 28.47 GiB free; root LV is 28.47 GiB. The currently provisioned 60 GiB thin disk has sufficient free VG extents for a 55 GiB root LV, with about 1.95 GiB left in the VG.
- **NOT RUN:** LVM growth, UFW rules/default policy, package install, service start and any Agent/Collector configuration. The current Manager package size makes keeping the 20 GB free-space requirement safe after install the next storage gate.
- No command changed guest state: `sudo -v` only authenticated for the read-only queries. No database or other VM was touched.

## Approved-scope root volume growth — 2026-12-21 17:04 UTC

- Owner ran `lvextend -r -L 55G /dev/ubuntu-vg/ubuntu-lv` on the dedicated Wazuh guest. The online ext4 resize completed successfully. Root is now 57,940,439,040 bytes total with 48,322,830,336 bytes free; the Wazuh 20 GB pre-start floor has ample headroom for the 4.14.11 Manager package. About 1.95 GiB remains free in the guest volume group.
- This is a guest-local, additive storage change inside the existing 60 GiB thin VMDK. No Wazuh package/service, UFW policy, route, application DB, other VM or host network changed. UFW is still inactive and Manager first start remains gated on host-only allowlist configuration.

## Wazuh Manager bootstrap and API guard preparation — 2026-12-22 02:25 UTC

- **PASS (local preflight):** package digest, SSH host-key pin, OpenSSH tools, deployment scripts and host-only adapter passed. **PASS (local tests):** 17 unit tests plus PowerShell parsing, Bash syntax and Python compilation. Read-only package maintainer-script inspection confirmed service identity group wazuh. A package-install exit-path bug that could leave the validated staging directory behind was fixed and covered by regression.
- The owner-reported guest remains Ubuntu Server 24.04.5 amd64 with 2 vCPU, 3.8 GiB RAM and 55 GiB root. Its post-resize root free space was 48,322,830,336 bytes. These guest facts came from the owner’s sanitized interactive output. A pinned key-only SSH probe was rejected; no authenticated guest command was run.
- Bootstrap now plans loopback Wazuh API on 55001 and a host-only TLS gateway on 55000. The gateway allows only Wazuh authentication, manager info and bounded agent-list reads, enforces the host-only peer, limits concurrency/rate, and denies key export and other routes. Wazuh 4.14.11 RBAC groups agent-key export under agent:read, so the Collector must not reach the raw API directly.
- Initial UFW allowlist is reduced to host-only source TCP/22 and TCP/55000. Agent listener/enrollment ports remain closed pending a specific supported Agent endpoint and verified route.
- A single host snapshot returned 2.28/15.19 GiB free RAM, 27% average CPU load and 115.3 GiB free on D:. Only dedicated Wazuh VM was running. No service, guest, database or other VM was changed.
- **NOT RUN/BLOCKED:** Manager installation/startup, live gateway TLS and negative authorization probes, SFTP chroot/ACL, Collector configuration, Agent installation/enrollment, genuine benign FIM event path, VM lifecycle live UAT and final acceptance. The exact prerequisite is an owner-entered Ubuntu SSH password for the first pinned-key bootstrap and Ubuntu sudo authentication for the installer; no password was replayed, stored, or printed by the agent.

## Wazuh release compatibility refresh — 2026-12-22 02:48 UTC

- Official release notes list Wazuh 5.0.0 (2026-12-15) as the current major and 4.14.11 (2026-11-25) as the newest 4.x release. The 5.0 migration guide says migration starts from 4.14 and uses a new deployment; 5.0 also changes manager paths. The existing CyberLab Collector contract reads 4.x alert JSON and paths, so 4.14.11 remains the selected compatibility candidate pending a real smoke test.
- No official 4.x end-of-support date was found in the consulted release and migration documentation. This is not a claim of a specific support term. References: [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [current release notes](https://documentation.wazuh.com/current/release-notes/index.html), [Wazuh migration guide](https://documentation.wazuh.com/current/migration-guide/index.html).
- A key-only SSH probe with the host-key pin was rejected. No password or guest command was used; installation remains blocked on the interactive owner authentication prompts.

## Wazuh bootstrap and SFTP security check — 2026-12-22 03:05 UTC

- Owner-provided read-only guest evidence confirms Ubuntu Server 24.04.5 amd64, 2 vCPU/3.8 GiB RAM, NAT + VMnet1 without a bridge, root LV 55 GiB and 48,322,830,336 bytes free. NAT egress remains available; only absence of a bridged physical interface is verified.
- The Windows no-apply provisioning preflight passed for Manager 4.14.11-1, the local package digest, existing host-key pin, `ens193` and the host-only address. A read-only host TCP probe to guest SSH/22 returned reachable; TCP/55000 remained closed.
- Local setup now prepares a separate key-only Collector SFTP identity, strict IP host-key pin, source-IP restriction, forced read-only SFTP, chroot and read-only bind mount of `/var/ossec/logs/alerts`. The workflow preserves the application's existing 4.x path. These live guest changes have **NOT RUN**.
- `python -B -m unittest discover -s scripts/tests -v`: **20/20 PASS**. PowerShell parser and `bash -n` pass. A previous static assertion expected a literal command form and failed; it was corrected to assert the key-file option independent of invocation syntax, then the full 20-test suite passed.
- **BLOCKED:** pinned-key authentication is rejected and the guest installer requires interactive Ubuntu SSH and sudo authentication. No password from chat was replayed or stored. **NOT RUN:** Manager install/start, restricted SFTP, API identity/RBAC and live gateway denial tests, Collector configuration, Agent enrollment, real FIM event, production database event ingestion and owner acceptance.
- No application database, VM power state, host/guest network, firewall or service was changed. No Git operation was performed.

Security design follows the versioned Wazuh 4.14 [API RBAC reference](https://documentation.wazuh.com/4.14/user-manual/api/rbac/reference.html) and [API security guide](https://documentation.wazuh.com/4.14/user-manual/api/securing-api.html): `agent:read` includes agent-key export, and `manager:read` includes multiple manager endpoints. Therefore Collector least privilege depends on both its exact role and the separately tested path-allowlist gateway; unit tests are not live authorization evidence.

## Windows preflight recovery — 2026-12-22 03:19 UTC

- The no-apply provisioner initially failed under Windows PowerShell 5.1 because its native argument marshalling omitted an empty `ssh-keygen -P` value. Replaced that call with bounded `ProcessStartInfo` arguments that preserve the empty value and cannot wait for an interactive passphrase.
- **PASS:** full no-apply local preflight (package digest, pinned host identity, VMnet1 target), 20/20 Wazuh tests, PowerShell parser, Bash syntax, Python AST and both Git diff checks.
- **BLOCKED:** a pinned-host-key, public-key-only SSH attempt returned `Permission denied`; guest has not authorized the local key. No password or sudo prompt was entered by the agent. Manager/Agent, gateway/SFTP, Collector RBAC, real alert, DB ingest and end-to-end notifications remain NOT RUN.
- No guest or production database writes, service/firewall/network changes, VM power changes, staging, commit or push occurred.

## Wazuh live read-only smoke and regression checkpoint — 2026-12-22 04:42 UTC

- **PASS:** `WazuhManagerAPI.list_agents()` completed through the configured CA-verified TLS gateway. It validated Manager version `4.14.11`; the API returned only built-in manager agent ID `000`, state `active`. No agent name, key, token, or alert record was output.
- **PASS:** `WazuhSFTPAlertSource.read(None, 0)` completed with the pinned SSH host key and read-only SFTP identity. It returned `1,139,429` as file size metadata, zero payload bytes, `initial_history_skipped=true`, and a generation digest. The first existing alert line was used internally only to derive the digest; no historical alert was parsed or persisted.
- **PASS:** backend PostgreSQL/Wazuh regression command `backend\.venv\Scripts\python.exe -m pytest tests\test_wazuh_parser.py tests\test_m07_security_postgres.py -q`: 58 passed, one Starlette/httpx deprecation warning. `py -3 -B -m unittest discover -s scripts\tests -v`: 28 passed. Ruff and Python compilation passed for changed Wazuh integration/helper files.
- **PASS (read-only):** production Alembic head verification reports `cyberlab` at `20261221_03`; PostgreSQL service Running; health 8000/8011 HTTP 200; OpenAPI counts 78/66; app listeners 5173/5174/8000/8011 bind only to `127.0.0.1`.
- Host snapshot after targeted tests: `3.02/15.19 GiB` RAM free. VMware inventory reports one running VM, `dedicated Wazuh VM`; VirtualBox has no running VM. Other VM power states were not changed.
- **BLOCKED:** no external Windows Agent was installed because the current Windows process lacks an elevated Administrator token. Guest agent ports 1514/1515 remain closed; no endpoint enrollment was attempted. The built-in agent 000 provides manager self-monitoring but does not prove Windows endpoint enrollment.
- **BLOCKED:** the production collector worker remains disabled. No FIM file was created, no alert entered PostgreSQL, and the real Dashboard → Notification → Incident → Audit → CSV chain was not exercised. The required scoped approval for one genuine FIM event and production ingestion is still pending.
- **NOT RUN:** spoken Narrator/screen-reader output, real VM lifecycle through the app, and M07–M14 owner acceptance. Existing Browser UAT PASS evidence is retained; it was not repeated.
- No production/test database writes, network/firewall changes, package installs, service restarts, VM power changes, or Git writes occurred in this checkpoint.

## Guest resource/listener read — 2026-12-22 04:49 UTC

- **PASS:** pinned key-only SSH succeeded. Ubuntu Server 24.04.5 x86_64; 3,204,030,464 bytes RAM available; 46,479,396,864 bytes free on root/`/var/ossec` after install.
- **PASS:** `wazuh-manager.service` and `cyberlab-wazuh-api-gateway.service` active. Package `wazuh-manager 4.14.11-1` installed; no separate Agent/Indexer/Dashboard/Filebeat. Built-in agent `000` is the only API inventory entry and is active.
- Listener scope: 1514 VMnet1, gateway 55000 VMnet1, raw API 55001 loopback, no 1515 listener. No application payload was sent in this check.
- **NOT RUN (latest policy read):** `sudo -n ufw status verbose` requires guest sudo authentication. Earlier privileged evidence allows only host-side 22/55000 and excludes 1514; no UFW rule was changed.
- A guessed gateway unit name initially returned inactive; systemd enumeration identified the real `cyberlab-wazuh-api-gateway.service` as active. No restart was needed.

## Host-only reachability recheck — 2026-12-22 04:54 UTC

- **PASS:** bounded TCP connect checks from Windows to guest VMnet1: SSH/22 and gateway/55000 reachable. No application payload was sent.
- **NO RESPONSE (expected):** manager listener/1514 is filtered by the current firewall baseline; enrollment/1515 has no listener; raw API/55001 is guest loopback-only. No firewall or service was modified.
- A non-privileged read of `/var/ossec/etc/ossec.conf` was denied. FIM path/frequency is **NOT RUN**; no configuration or monitored file was changed.

## Genuine FIM to isolated PostgreSQL UAT — 2026-12-22 05:44 UTC

- **Environment:** source API/UI ran temporarily on loopback `8012/5175`, guarded to database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, runtime non-superuser. Production `cyberlab` was not targeted for writes.
- **Source:** Wazuh Manager 4.14.11-1 on Ubuntu Server 24.04.5. Manager and gateway are active. Guest read-only inventory: 3.245 GB available memory, 46.479 GB root/`/var/ossec` free; Manager service cgroup memory 251,367,424 bytes in one light-load sample. Listener bindings: `[địa chỉ private đã lược khỏi bản public]:1514`, `[địa chỉ private đã lược khỏi bản public]:55000`, `127.0.0.1:55001`, no TCP/1515. NAT egress remains; no full egress-isolation claim.
- **Trigger:** one benign file was created under the dedicated temporary FIM directory `/var/tmp/cyberlab-fim-uat`. Wazuh emitted alert ID `562`, rule `554`, level `5`, with built-in manager agent `000`; source time `2026-12-22 05:13:08.978 UTC`, ingest time `05:13:11.680797 UTC`. No exploit, scan or fabricated database alert was used.
- **Pipeline:** Collector read via CA-verified API gateway and strict host-key-pinned read-only SFTP. API end-to-end verifier returned PASS for dashboard, alert 562 detail, incident 1 with alert linkage, notification, auto-create audit and alert/incident CSV. The policy was disabled after verification. Read-only PostgreSQL check confirmed `security_agents.external_id='000'` has `last_seen_at IS NULL`, the alert and incident exist, and collector checkpoint is `healthy` at offset 3,287,572.
- **Defect fix:** Wazuh API represented Manager agent `000` `lastKeepAlive` as `9999-12-31`, which Psycopg cannot decode and which caused some joined detail requests to return 503. `_parse_timestamp` now maps year 9999+ to unknown and catches conversion overflow. Targeted tests: **59 passed**, one pre-existing Starlette/httpx deprecation warning; Ruff and `py_compile` passed.
- **Cleanup:** test policy disabled; test marker removed; original `/var/ossec/etc/ossec.conf` restored and matched its verified original SHA-256; temporary backup removed after verification; Manager active after restart. Source UAT API/UI 8012/5175 stopped. Existing production and older UAT services remain running.
- **Still blocked:** separate Windows Agent needs an elevated Windows Administrator session; current guest allowlist filters 1514 and 1515 has no listener. Production Collector ingestion remains disabled. No production event or test data was written/copied to `cyberlab`; owner acceptance is still pending.
- **Host snapshot:** 2026-12-22 05:44 UTC: 3.11/15.19 GiB RAM free, mean CPU 3.8% across five one-second samples, D: 112.66 GiB free. No additional VM or heavy build was started.

## Controlled runtime source sync — 2026-12-22 05:58 UTC

- **PASS:** after the targeted parser fix, the approved `scripts\stop.ps1`/`scripts\start.ps1` sequence restarted only the tracked production backend/frontend processes. Startup confirmed the production database target and least-privilege runtime checks; `db_migrate --verify-head` still reports `cyberlab` at `20261221_03`.
- Production UI/API (`5173/8000`) and existing UAT UI/API (`5174/8011`) returned HTTP 200; each listener is loopback-only. Temporary current-source UAT ports `5175/8012` remain stopped.
- **PASS:** production Collector flag is `false`. No production Wazuh data, schema, network, VM or credentials were changed.
- Runtime is using the current local working tree, including the year-9999 parser fix, but that working tree is not yet committed. Git remains at baseline `bcc9ca135613831267b81edbfb3e8b52105a03aa`; no stage/commit/push occurred. This is runtime verification, not release checkpoint parity or owner acceptance.

## Existing UAT process cleanup gate — 2026-12-22 06:01 UTC

- Old UAT ports `5174/8011` were mapped read-only to repository-recorded frontend/backend processes. A guarded request to stop only those processes was rejected by the host process-control policy before execution; a follow-up read confirmed both listeners remain active.
- Production ports `5173/8000`, the running source, and `cyberlab_test` were not changed. Current-source temporary ports `5175/8012` remain stopped. Test rows were retained.
- **BLOCKED:** stop the older UAT processes using an owner-authorized host session. This is an environment cleanup item, not a product test failure.

## Upstream Wazuh version status — 2026-12-22 06:06 UTC

The release check found Wazuh 4.14.12 released 2026-12-21 and Wazuh 5.0.0 released 2026-12-15. The dedicated 4.14.12 page and package table show the newer patch, while the main 4.x release index still ends at 4.14.11. The live Manager remains the user-selected 4.14.11-1 candidate; that exact package provenance was verified earlier. 4.14.12 signature and Collector regression are not verified and no package upgrade was attempted. Wazuh 5.0 requires an Indexer-backed new deployment and its Manager minimum is 8 GB/4 cores; its architecture is incompatible with this approved 4 GB/2 vCPU Manager-only guest. See `M07-PROVISIONING-GATE.md` for source and support-term links.

## Guest, host and firewall recheck — 2026-12-22 06:18 UTC

- **PASS — pinned guest read:** SSH succeeded with the local CyberLab management identity and configured host-key alias. The guest reported Ubuntu Server 24.04.5 amd64, 2 vCPU, 4 GiB RAM, about 3.02 GiB available guest memory, and 46.46 GB free on the root volume containing `/var/ossec`. Manager 4.14.11-1 and `cyberlab-wazuh-api-gateway` are active.
- **PASS — topology and exposure:** the VMX has NAT plus VMnet1 and no bridged adapter. Guest default route uses NAT, so outbound egress remains and this is not full egress isolation. UFW is active with default deny incoming/allow outgoing. Its only inbound allows are TCP/22 and TCP/55000 from the Windows VMnet1 host on the guest host-only interface.
- **PASS — host-only vs NAT probes:** VMnet1 TCP/22 and TCP/55000 respond; Manager TCP/1514 and enrollment TCP/1515 do not. From the host's VMnet8/NAT interface, TCP/22 and TCP/55000 do not respond. The Manager process listens on VMnet1/1514, but UFW keeps it closed until a separately approved Agent endpoint is ready. TCP/1515 has no listener.
- **PASS — CyberLab health:** read-only requests returned HTTP 200 for production API/UI `8000/5173` and existing older UAT API/UI `8011/5174`. No request wrote application data. The older UAT pair remains running because the host rejected the exact process-stop request before execution; no alternative process-control path was used.
- Host snapshot: 2.82 GiB of 15.19 GiB RAM available, CPU load sample 21%, D: free 112.66 GiB. No additional VM, intensive build, or test suite was started.
- **BLOCKED:** Windows Agent installation still needs an elevated Administrator process; no Wazuh/OSSEC service exists on the host. No 1514/1515 allow rule was added. Production Collector remains disabled. Live VM lifecycle and actual spoken screen-reader tests remain NOT RUN. M07–M14 remain unaccepted; no M15, Git publication, or owner acceptance is claimed.
- No database, service, guest configuration, firewall, host networking, or VM power state was changed in this recheck.
## Runtime and UAT recheck — 2026-12-22 15:27 UTC

- **PASS:** one `dedicated Wazuh VM` VM running. Pinned SSH read-only query: `wazuh-manager 4.14.11-1`, Manager `active`, API gateway `active`; root and `/var/ossec` have 46,443,401,216 bytes available. Listeners: 1514 and 55000 on host-only interface (private address omitted from public evidence), 55001 loopback. Enrollment 1515 absent. Host cannot reach 1514; no firewall update was made.
- **PASS:** VMnet1 host adapter is up. User’s Workstation “exclusive lock” dialog was caused by attempting to open the same VMX while the agent-started `vmrun -T ws ... nogui` instance held it. The guest is running normally; do not remove lock files or start a second VM. No VM was stopped.
- **PASS:** isolated UAT frontend 5175, API 8012 and OpenAPI/health returned HTTP 200. Database guard identifies `cyberlab_test` / `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; Collector disabled. Production ports 5173/8000 were not listening in this process snapshot.
- **BLOCKED:** Windows Agent remains uninstalled (PowerShell non-elevated, no service). MSI signature is valid; no package execution, agent enrollment or broad event log collection occurred. Guest sudo is unavailable non-interactively.
- **NOT RUN:** production alert write, Narrator speech, live VM lifecycle. These remain explicit owner gates; no test data was copied from `cyberlab_test`.
- **Git review:** 47 path candidates, 0 staged. Branch ancestry is non-divergent and one commit ahead of `origin/main`; no commit/push. Diff checks pass; credential/private-key scan found no embedded credentials or key block. Local paths/private IPs in changed evidence were removed before publication review.

## Read-only continuation check — 2026-12-22 15:44 UTC

- **PASS — Wazuh guest still running:** `vmrun -T ws list` reports only `dedicated Wazuh VM`. Strict SSH using the dedicated pinned host key and local management key succeeds without a password prompt. Ubuntu Server 24.04.5 amd64, 2 vCPU, 3.1 GiB guest RAM available, and about 44 GiB free on the root volume containing `/var/ossec`. Manager `4.14.11-1` and the read-only API gateway are active.
- **PASS — current listeners:** Wazuh 1514 and API gateway 55000 bind on the host-only guest interface; raw API 55001 remains loopback-only; enrollment 1515 is absent. NAT is still the guest default route, so outbound egress remains. No guest configuration or firewall was changed.
- **PASS — local UAT availability:** current-source UAT UI on loopback `5175`, API/OpenAPI on `8012`, and versioned health endpoint `/api/v1/health` return HTTP 200. This check made GET requests only. The earlier launch guard for this same process verified `cyberlab_test`, isolated schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, non-superuser runtime, and Collector disabled.
- **PASS — explicit database target recheck:** separate read-only transactions confirmed runtime and migration identities both target loopback `cyberlab_test` and schema `m12_test_164f760d21a644baa506437ee4b6ab8a`; both roles are non-superusers and distinct. Alembic `20261221_03` was read with the migration identity. The runtime identity correctly lacks `SELECT` on `alembic_version`; no grant was broadened.
- **PASS — package provenance recheck:** the existing Windows Agent MSI still has a valid Authenticode signature from Wazuh, Inc. It remains uninstalled; the current Windows token is not elevated. No Windows event channels, Syscollector, SCA, rootcheck, or Active Response have been enabled.
- **Resource snapshot:** Windows reports 3.19 GiB available of 15.19 GiB, a single CPU-load sample of 52%, and 112.43 GiB free on D:. These are point-in-time readings, not a stability window. No additional VM or intensive workload was started.
- VMware Workstation's exclusive-lock dialog is consistent with the already-running `vmrun ... nogui` guest holding the VMX. Do not remove lock files, start a second instance, or stop the Manager to open the same VMX.
- **Still open:** Windows Agent installation/enrollment needs an elevated Windows session plus a separately approved host-only enrollment/firewall change; a production event needs its own approval; spoken Narrator acceptance and a specific approved live VM lifecycle action remain outstanding. No production database write, alert creation, firewall change, or VM power-state change occurred in this check.

## Approved Agent enrollment preparation — 2026-12-22 16:00 UTC

- Owner explicitly approved enabling Wazuh enrollment and allowing only host-only TCP/1514 and TCP/1515 from the Windows VMnet1 source, then installing signed Agent `4.14.11-1` as `<registered-windows-agent>` with heartbeat and FIM only for `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled in the approved scope.
- Added a strict config transformer and guest operator script. The transformer enforces TLS enrollment on 1515, source-IP identity, passwordless enrollment within the exact firewall allowlist, and duplicate-agent replacement disabled. The operator script refuses unexpected existing port rules, backs up the current config/UFW state, validates before restarting, adds only interface/source/destination-scoped rules, verifies listeners, and attempts scoped rollback on failure.
- **PASS:** 38/38 `scripts/tests` unit tests; Python compile; Bash syntax. Two script SHA-256 values matched between repo and guest staging copies. Guest copies are only in a private `0700` staging directory; operator script mode `0700`, helper mode `0600`.
- **Not applied yet:** no `ossec.conf` change, UFW rule, Manager restart, Windows MSI install, enrollment, or FIM file creation has occurred. The owner must run the staged script once with an interactive Ubuntu sudo prompt. After that, the Windows MSI still requires an elevated PowerShell process. Production Collector remains disabled and production event ingestion still needs a separate approval.

## Enrollment script parser recovery — 2026-12-22 16:03 UTC

- The first approved operator invocation stopped in the config helper before UFW rules were added or Manager restart was attempted. Root cause: Wazuh `ossec.conf` legitimately contains multiple top-level `<ossec_config>` fragments, so parsing it as one XML document was incorrect. The operator's rollback trap restored the backed-up file; no service or firewall operation followed the parse failure.
- Read-only guest verification after the failed invocation confirms Manager and API gateway active, Agent listener 1514 unchanged, and enrollment 1515 still absent. Non-root `ufw status` is not permitted; based on script order, no UFW mutation had occurred before the failure.
- **FIXED:** the helper now validates and parses each Wazuh config fragment independently, locates exactly one auth block, and rejects malformed/ambiguous state. Added multi-root and unexpected-content regression cases.
- **PASS:** 40/40 `scripts/tests`, Python compile, Bash syntax. Corrected helper SHA-256 was rechecked on host and in the private guest staging directory. The same owner command can now be retried; no new scope is requested.

## Enrollment validator correction — 2026-12-22 16:10 UTC

- The next approved invocation reached configuration validation, then rolled back before adding firewall rules or restarting Manager. The script called `wazuh-control verify`, which is not a Wazuh 4.14.11 `wazuh-control` command.
- **FIXED:** use the official Wazuh 4.14 auth validator `/var/ossec/bin/wazuh-authd -t`; the script verifies this binary exists and saves validator output in the root-only operation backup. Validation remains before every UFW rule and Manager restart.
- **PASS:** 40/40 `scripts/tests`, Python compile, Bash syntax, and `git diff --check`. Regression coverage verifies the supported validator and ordering before firewall/service changes. The updated operator/helper were copied through pinned SSH and verified on host/guest: operator `1a17be3cc0bdb3a6d9deb763f89814f6e8dfd3e5d23396f696b2054e18681c7c`; helper `38d14af6bcaaf65eb072fb9a779c2a1a8e3fa07fe3ad6fa9d3c608d01e928410`.
- Read-only last-known state: Manager and gateway active; listener 1514 unchanged; enrollment 1515 absent. The failed validation occurred before any firewall/restart action and rollback restored the original config.
- Reference: [Wazuh 4.14 configuration verification](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/verifying-configuration.html) maps the `auth` section to `wazuh-authd -t`.
- **Not applied:** Manager auth configuration and UFW remain unchanged; Windows Agent is not installed/enrolled; no production Collector or event write occurred. Updated staging hashes match; owner can retry the same approved invocation.
## Cập nhật endpoint Wazuh — 2026-12-22 16:29 UTC

- **PASS — enrollment gate:** owner đã chạy xong operator. Output xác nhận Manager 4.14.11-1 active, enrollment/Agent ports 1515/1514 sẵn sàng và nguồn được giới hạn. Read-only listener check thấy TCP/1514 chỉ bind host-only; authd/1515 bind wildcard, nhưng host probes tới guest NAT trên cả hai cổng đều bị chặn. Kết quả host-only tới 1514/1515 đều kết nối được.
- **PASS — local package preflight:** MSI còn nguyên, Authenticode Valid do Wazuh, Inc ký, SHA-512 khớp gói đã review; chưa có WazuhSvc hay thư mục Agent cài đặt.
- **PASS — installer preparation:** thêm script cài đặt và cấu hình Agent để cấu hình xong trước khi start service. Windows Event Log collectors, Syscollector, SCA, Rootcheck và Active Response bị tắt; FIM chỉ theo dõi thư mục dành riêng của repo. Thư mục hiện chưa tồn tại; script sẽ tạo rỗng và từ chối nếu có sẵn dữ liệu. Script xác minh route VMnet1, hai cổng TCP, chữ ký/hash, backup config, validator Wazuh và trạng thái kết nối. Không tự tạo FIM event.
- **PASS — local checks:** test PowerShell cô lập PASS cho phạm vi XML, backup/replace atomic, rerun idempotent và từ chối cấu hình mơ hồ; ba file PowerShell parse thành công. Đây chưa phải kết quả cài Agent thật.
- **BLOCKED — endpoint:** PowerShell hiện tại không elevated. Chưa chạy MSI, chưa tạo WazuhSvc, chưa enrollment/heartbeat, chưa ghi sự kiện vào production.
- **NOT RUN:** genuine production FIM event/Collector→PostgreSQL→UI, lifecycle VM và Narrator speech vẫn chờ các cổng tương ứng; M07–M14 chưa được nghiệm thu.

## CA-pinned Agent install preflight — 2026-12-22 16:45 UTC

- **PASS — live enrollment path:** the owner ran the approved Manager enrollment operator successfully. A pinned SSH read confirmed Manager and API gateway active; TCP/1514 is bound to the guest host-only address and TCP/1515 is listening on all guest interfaces. Host probes pass on VMnet1 and fail to both ports on the guest NAT address. The guest UFW source/interface rules remain the exposure boundary.
- **PASS — certificate identity read:** owner-authorized read-only output shows `<ssl_manager_cert>etc/sslmanager.cert</ssl_manager_cert>`, no `<ssl_agent_ca>` override, and a self-issued certificate subject/issuer. Its SHA-256 pin was received from that output. The Basic Constraints CA bit has not yet been independently read from the Manager certificate.
- **FIXED — fail-closed Agent trust:** the Windows installer now requires the Manager certificate SHA-256 pin, parses exactly one X.509 PEM certificate, requires self-issued identity and a CA Basic Constraints extension, and writes `<client><enrollment><server_ca_path>...` before validating the Wazuh configuration. A mismatch or invalid CA stops before MSI execution. A staging wrapper transfers the public certificate over the pinned SSH identity and removes its temporary guest-home copy.
- **PASS — local targeted verification:** scoped XML configuration test passes, four PowerShell scripts parse, the CA reader accepts a valid local CA with the expected pin, and rejects a wrong pin. These are local checks; the actual Manager certificate has not yet passed the CA-extension check.
- **PASS — runtime read-only:** UAT UI/API `5175/8012` return HTTP 200. Current host RAM is 2.90 GiB available; no additional VM/build/test workload was started.
- **BLOCKED — Windows endpoint:** no MSI has run and no `WazuhSvc`/Agent heartbeat exists. The exact elevated command is in `docs/reports/m11-m14/OWNER-UAT.md`; it performs the CA check before MSI. Production ingestion remains disabled and was not written. No production database, VM power state, network configuration, commit, or push changed.
- **NOT RUN:** production genuine-event chain, actual Narrator speech, real VM lifecycle, and owner acceptance remain open.

## Windows Agent route diagnostic recovery — 2026-12-22 16:54 UTC

- **FAIL recovered:** the first elevated wrapper invocation stopped before MSI because `SelectedSourceAddress` was a CIM object and the installer treated its display string as an IP literal.
- **FIXED/PASS:** the installer now resolves the source address from the CIM object's `IPAddress` property, confirms its interface index/assigned address, and requires VMnet1. Live read-only resolution matched the assigned source on `VMware Network Adapter VMnet1`; both approved host-only TCP probes pass.
- **PASS:** targeted PowerShell regression covers CIM-shaped source values, wrong-interface address and non-VMnet1 rejection; parser and diff checks pass. The certificate fingerprint and CA checks had succeeded before the route failure.
- **PASS:** `WazuhSvc` remains absent, so the failed attempt did not invoke MSI. The exact retry is listed in `OWNER-UAT.md`.
- **BLOCKED:** Windows Agent installation still requires the owner to rerun the approved command from elevated PowerShell. No Agent heartbeat, production event/DB write, VM lifecycle action, or owner acceptance is claimed.

## Current integration state — 2026-12-22 17:05 UTC

- **PASS — production database guard:** direct read-only PostgreSQL query returned database `cyberlab`, schema `public`, role `cyberlab_migrator`, revision `20261221_03`. No migration or write was run.
- **PASS — guest and network:** pinned SSH confirms Ubuntu Server 24.04.5, 2 vCPU/4 GiB, about 3.1 GiB available and about 46.5 GB free on `/var/ossec`; Manager/API gateway active. Host-only TCP/1514 and 1515 pass; guest NAT probes fail. The guest retains NAT egress and is not fully egress-isolated.
- **PASS — isolated UAT:** API/UI `8012/5175` return HTTP 200; the previously verified UAT guard targets `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`. `backend/.env` keeps production Collector disabled. Production app ports 8000/5173 are not listening in this snapshot.
- **PASS — Browser UAT:** current-source notification panel names/status, keyboard traversal, Escape close and trigger focus restoration verified; unread state was not modified.
- **NOT RUN:** actual Narrator speech. Computer Use system-audio capture is unavailable for this model session. Owner listening is still required.
- **BLOCKED / OWNER ACTION:** Windows `WazuhSvc` is absent. The corrected installer has local route regression and live route checks PASS; rerun the approved wrapper from elevated PowerShell to perform MSI install and confirm heartbeat.
- Host RAM available was about 3.28 GiB. The Wazuh VM was already running; no other VM was started. Production event and live VM lifecycle remain unperformed. Git remains at baseline HEAD with 54 uncommitted candidates, 0 staged; no publication occurred.

## Windows Agent install safety correction — 2026-12-22 (follow-up)

- The owner-approved elevated run had stopped before MSI because PowerShell passed a CIM object display string into `Get-NetIPAddress -IPAddress`. The route resolver fix now extracts the CIM `IPAddress`, matches it to an assigned Preferred IPv4 address on its interface, and requires VMware VMnet1.
- The installer now invokes the verified MSI without `WAZUH_*` deployment variables. It writes and validates the pinned manager CA and the narrow FIM-only config while the Agent is still un-enrolled/stopped, then starts the service. Wazuh 4.14 documentation places the explicit `Start-Service WazuhSvc` step after MSI install. This avoids an enrollment/startup window before CA pinning.
- **PASS:** targeted PowerShell regression covers route source resolution/rejection, MSI argument list with no deployment variables, and unsafe quoted-path rejection. Command: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1`.
- **NOT RUN:** retrying MSI on the real Windows host; it still requires the owner to run the listed command in elevated PowerShell. No service, enrollment, heartbeat, FIM event, or production database mutation is claimed.

## Current-source UAT target and dashboard recheck — 2026-12-22 17:15 UTC

- **PASS — target guard:** separate read-only PostgreSQL checks verified loopback `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, head `20261221_03`, non-superuser runtime and distinct migration role. Runtime cannot read `alembic_version`; the migration role performed that read-only check.
- **PASS — browser:** isolated current-source Dashboard on port 5175 rendered; no console errors/warnings. No application writes or notification state changes occurred. UAT data is not production alert evidence.
- **NOT RUN:** actual Narrator speech. Windows Agent MSI/heartbeat remains owner action. Production event, live VM operation and owner acceptance remain separate open gates.

## Windows Agent local retry preflight — 2026-12-22 17:16 UTC

- **PASS:** staged public Manager certificate exists and passes the reviewed SHA-256 pin, validity and CA checks. The approved 4.14.11-1 MSI remains staged and passes Wazuh Authenticode and SHA-512 checks.
- **PASS — no previous install side effect:** `WazuhSvc` is absent and `Program Files (x86)\ossec-agent` does not exist. Retry will reuse the local public CA and should not need another Ubuntu sudo prompt.
- **NOT RUN:** MSI installation, service, enrollment and heartbeat still need the owner to run the approved command in elevated PowerShell.

## Windows Agent route failure follow-up — 2026-12-22 17:22 UTC

- **PASS — current route handling:** a live read-only `Test-NetConnection -DiagnoseRouting` result returned a `Microsoft.Management.Infrastructure.CimInstance`; the current helper resolved it to `<WINDOWS_HOST_ONLY_IP>` on VMware Network Adapter VMnet1. TCP/1514 and TCP/1515 both pass.
- **PASS — regression and safety:** the focused PowerShell regression passes. `WazuhSvc` is still absent, so the owner-reported CIM error stopped before MSI and caused no installation side effect.
- **OWNER ACTION REQUIRED:** rerun the command in `OWNER-UAT.md` from elevated PowerShell. Do not claim installation, enrollment or heartbeat until the script reports success and Manager read-only status confirms the endpoint connected.

## Windows Agent partial MSI install recovery — 2026-12-22 17:30 UTC

- **PASS — package install:** owner ran the signed Wazuh 4.14.11-1 MSI. Its verbose log records successful installation and exit status 0.
- **FAIL recovered in code:** the workflow expected individual Linux daemon executables in the Windows package. Actual inventory has the single `wazuh-agent.exe` service binary. `WazuhSvc` is installed but stopped; `client.keys` is empty; no heartbeat or FIM event occurred.
- **PASS — recovery fix tests:** the new path reuses the install without rerunning MSI only after checking stopped service, exact service image path, 4.14.11 version, empty enrollment key and equality with the installer-created config baseline. Targeted PowerShell regression and parser pass.
- **BLOCKED — privileged recovery invocation:** the assistant process is medium-integrity and cannot read the protected `ossec.conf`; the owner's interactive Administrator terminal is not exposed as a targetable app to the available automation. The same documented wrapper must be rerun elevated to verify the baseline and finish config/start/heartbeat. No production DB or VM lifecycle operation occurred.


### Wazuh endpoint/Collector recheck — 2026-12-22 17:38 UTC

- MSI Wazuh Agent 4.14.11-1 installed successfully in the owner's previous run; it was not rerun. Source recovery removes the invalid expectation for Linux-style per-daemon Windows validators. PowerShell regression and backend Wazuh parser tests (30) PASS. Installation is not complete: `WazuhSvc` is Stopped and there is no enrollment key/heartbeat because elevated recovery is pending.
- Read-only HTTPS Manager API through the configured CA pin PASS, returning one active Manager-internal agent. SSH host-key-pinned SFTP transport PASS, but `/var/ossec/logs/alerts` is empty, so no alert stream is available.
- Production Collector remains disabled. No worker, production database write, synthetic event, VM operation or Git change occurred. M07–M14 remain NOT READY/owner acceptance pending.


### Current UAT/runtime guard — 2026-12-22 17:47 UTC

- Current-source UAT UI/API respond on loopback `5175/8012`; `/api/v1/health` and OpenAPI return 200 with 78 paths. A fresh read-only DB guard confirms `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a` at `20261221_03`, with separate non-superuser runtime/migration roles. Runtime is correctly denied access to `alembic_version`; migration role reads it read-only.
- The UAT schema contains 2,408 pre-existing alert rows and a healthy checkpoint about 12 hours old. Their provenance is not established in this check. The currently pinned SFTP alerts directory is empty; these historical UAT rows do not prove a new event.
- Production UI/API are stopped. Its ignored `.env` enables VM-job and resource-metrics workers; default startup was avoided to prevent unapproved VM dispatch or metric writes. No production DB operation occurred.


### Pinned guest and host network recheck — 2026-12-22 17:49 UTC

- Pinned SSH (strict known-host checking) confirms Ubuntu Server 24.04.5 amd64, 2 vCPU, Wazuh Manager 4.14.11-1 active, API gateway active, ~3.1 GiB guest RAM available and ~44 GiB free on root. Guest routes show NAT `<WAZUH_GUEST_NAT_IP>` as default egress and VMnet1 `<WAZUH_MANAGER_HOST_ONLY_IP>` as the host-only endpoint.
- Host probes: VMnet1 TCP/1514, 1515 and 55000 PASS; the same ports against guest NAT FAIL to connect. 1514 is bound to VMnet1; 1515 binds wildcard but NAT traffic is filtered. This confirms current inbound isolation for those services, not full guest egress isolation.
- Host sample: ~3.55 GiB available RAM, 11% CPU and ~112 GiB free on D:. No additional VM was started; no firewall, route or VM state changed.

### Wazuh Agent stopped-service diagnostic — 2026-12-23 04:54 UTC

- **PASS — read-only guest/host recheck:** strict pinned SSH again verified Ubuntu Server 24.04.5 amd64, 2 vCPU, active `wazuh-manager` 4.14.11-1 and API gateway, ~3.0 GiB available guest RAM and 46,513,491,968 bytes free on `/var/ossec`. Current host-only probes to 1514, 1515 and 55000 pass; NAT-address probes to 22, 1514, 1515 and 55000 fail. Guest UFW exact rules were not re-read because noninteractive sudo requires authentication.
- **FAIL — Windows endpoint runtime:** `WazuhSvc` is Stopped with exit code 0; the state file is absent and `client.keys` is empty. The Agent log exists (312 bytes), but the current process cannot read `ossec.log` or `ossec.conf`. No matching Wazuh service event was found in the queried Windows System/Application logs. Root cause is **not yet determined**.
- **FIXED/PASS — recovery tooling:** a validated already-scoped configuration can now pass the stopped, un-enrolled recovery guard; unknown drift remains rejected. Failure output is bounded/redacted. Targeted PowerShell regression and both parser checks PASS. This does not prove a live Agent start.
- **NOT RUN:** Windows endpoint heartbeat, Windows FIM, production Collector ingestion, production database event chain, live VM lifecycle and spoken Narrator output. No FIM event, database write, VM/network change or Git operation occurred.
- **OWNER ACTION COMPLETED:** the sanitized read-only diagnostic was supplied; see the XML-load follow-up below. Do not rerun MSI or start the service until the parser issue is isolated.

### Windows Agent XML-load follow-up — 2026-12-23 05:03 UTC

- Owner's elevated read-only output shows `WazuhSvc` stopped (automatic, exit code 0), expected manager/enrollment/FIM values in a PowerShell-readable XML document, and Wazuh error `(1226): Error reading XML file 'ossec.conf': (line 0)` before process exit.
- Cause remains unresolved after elevated ACL verification confirmed SYSTEM Full Control. The current non-elevated process still cannot read the protected config content. Do not reinstall MSI or retry Agent start yet.
- Re-ran `scripts/tests/test_wazuh_windows_agent_config.ps1`: PASS. This is config/recovery regression evidence, not live service evidence.
- Current host check: no VMware VM running; pinned SSH to the Wazuh guest times out. Read-only VMware inventory and `.vmx` checks confirm the dedicated guest is configured for 2 vCPU, 4096 MB, NAT plus VMnet1. Host RAM was 4.68–4.72 GiB in three readings over 10 seconds. No VM, service, firewall, database, or event was changed. Elevated `icacls.exe` confirms SYSTEM has Full Control on `ossec.conf`; the pinned CA certificate is present, parses as a CA, and grants SYSTEM Full Control. These file-access prerequisites are PASS; the XML-load issue remains unresolved.

### Host/guest and regression recheck — 2026-12-23 05:42 UTC

- **PASS — resource gate:** guarded read-only preflight for the exact registered `dedicated Wazuh VM` VM returned 6.43, 6.43, and 6.45 GiB available RAM; the helper reported `PREFLIGHT_PASS_NO_ACTION`, with no service or VM change. The exact VMX remains the previously approved 2-vCPU/4-GiB guest. `VMAuthdService` is still Stopped and `vmrun list` reports zero running VMs.
- **PASS — targeted regression:** `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_wazuh_parser.py --tb=short --maxfail=1` from `backend/` → 30 passed. `node --test --test-concurrency=1 src/services/api.test.js src/routePaths.test.js` from `frontend/` → 13 passed.
- **PASS — isolated UAT health only:** `127.0.0.1:8012/api/v1/health` returned 200. Ports 8000 and 8011 refused connections; no production service was started. UI 5175 remains listening on loopback. This health check does not re-verify the database target or prove production parity.
- **BLOCKED — Windows Agent diagnosis:** owner `icacls.exe` output confirms SYSTEM and BUILTIN\Administrators have Full Control on `ossec.conf`; no ACL change is needed. The Codex token is not elevated and cannot read the protected XML/log. The Agent remains Stopped; its `(1226)` XML-load cause is unresolved. Do not start or reinstall the Agent until the existing read-only elevated diagnostic reports the live hash/XML parse and filtered log summary.
- No production DB write, VM start, Agent start, FIM event, or Git operation occurred. Production event chain, live VM lifecycle, spoken Narrator output, and owner acceptance remain open.

### PostgreSQL security regression — 2026-12-23 05:49 UTC

- M07 PostgreSQL security integration test module passed **29 tests** against its guarded loopback `cyberlab_test` disposable schema; one existing Starlette/httpx deprecation warning. Teardown completed successfully. Production `cyberlab` was not a target and no production data changed.

### Wazuh Windows configuration contract review — 2026-12-23 05:52 UTC

- Official Wazuh 4.14.11 tagged Windows Agent default configuration uses one `<ossec_config>` root and a `<client><server>` section. The 4.14 client reference documents `<enrollment><server_ca_path>` as an allowed CA path, including full paths.
- This rules out neither a different invalid element nor encoding/content drift in the protected live file. Native error `(1226)` remains undiagnosed until the elevated read-only hash/XML/log output is available. No live file or service was changed.

### Windows Agent ACL and diagnostic regression — 2026-12-23 05:55 UTC

- Owner's elevated `icacls` output confirms `NT AUTHORITY\SYSTEM:(F)` and inherited `BUILTIN\Administrators:(I)(F)` on `ossec.conf`. This rules out a simple missing SYSTEM/Administrators file ACL, but does not establish XML validity or which file the service reads.
- `WazuhSvc` is still Stopped. The current medium-integrity Codex process cannot read the protected config or Agent log; no live bytes/hash/XML result was obtained here. No service or file change was attempted.
- **PASS:** `scripts/tests/test_wazuh_windows_agent_config.ps1` and `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1`. The diagnostic regression verifies Administrator gating and absence of service, file-write, and network mutation commands.
- **PASS — candidate secret scan:** 57 changed/added paths were checked. The only pattern hit was a test assertion containing the literal environment-variable name, not a credential. `git diff --check` passed with existing CRLF normalization warnings.
- **OWNER ACTION REQUIRED:** run the elevated read-only diagnostic and share its output. Until its XML parse result, current hash, expected-hash comparison, and redacted Agent log summary are available, error `(1226)` remains unresolved and the Agent must stay stopped.

### Wazuh VM no-action preflight — 2026-12-23 06:14 UTC

- **PASS — preflight only:** exact registered `dedicated Wazuh VM` VMX matched; three RAM samples were 6.43/6.45/6.44 GiB. `VMAuthdService` was Stopped and `vmrun list` returned zero VMs. The helper reported `PREFLIGHT_PASS_NO_ACTION` and `ServiceOrVMChanged=False`.
- Current process integrity is Medium/standard, not elevated Administrator. Guest startup is still not executed; owner must unlock and run the guarded helper in Administrator PowerShell. No VM, service, network, or database state changed.

### Windows Agent follow-up and current UAT check — 2026-12-23 06:21 UTC

- **PASS — read-only service/ACL facts:** `WazuhSvc` is Stopped, Automatic, runs as LocalSystem, and points to the expected `wazuh-agent.exe`. Read-only directory ACL inspection shows SYSTEM and Administrators Full Control inherited on the Agent directory; the owner-provided file ACL also shows both principals Full Control. No ACL change was made.
- **BLOCKED — native Agent config error:** `(1226)` remains unresolved. This Codex process is Medium integrity and cannot read the protected XML/log. The two focused regressions passed again: `scripts/tests/test_wazuh_windows_agent_config.ps1` and `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1`. These validate helpers only, not the installed file or service startup. Await the elevated read-only diagnostic output before any Agent start or reinstall.
- **PASS — isolated UAT availability:** UI `http://127.0.0.1:5176/` and API health `http://127.0.0.1:8013/api/v1/health` both returned HTTP 200. The current pair remains configured for the previously guarded `cyberlab_test` schema and workers off. Computer Use returned one Chrome window but activation failed twice; no browser action occurred.
- No live Agent, Manager VM, production database/event, browser form, or Git state was changed. Production event, connected Agent, interactive Browser UAT, live VM lifecycle, Narrator speech, and owner acceptance remain open.

### Windows event log query — 2026-12-23 06:28 UTC

- A read-only query of the recent Windows System/Application logs found one Wazuh-related System event (7045, service installation) and four Wazuh-related MSI informational events. No Wazuh-matched Service Control Manager failure/start event appeared in the queried window. No event message or sensitive content was emitted.
- This confirms installation records exist but does not explain the Agent's `(1226)` log entry. `WazuhSvc` remains Stopped; the elevated read-only config/hash/log diagnostic is still required. No service or file was changed.

### VMware Authorization Service crash diagnosis — 2026-12-23 06:31 UTC

- **FAIL — VMware host service:** `VMAuthdService` is Stopped with exit code `1067`. System Event 7034 records two unexpected terminations. Application Error 1000 / WER 1001 identify `vmware-authd.exe` 26.0.0 build 25388281 faulting in `ntdll.dll` with exception `0xc0000006`; Application Error 1005 reports Windows could not access the file when the service terminated.
- **PASS — integrity/storage checks:** `vmrun.exe`, `vmware.exe`, `vmware-authd.exe` and `vmauthd.dll` all report version 26.0.0 build 25388281 and valid Broadcom Authenticode signatures. RPC and WMI are Running. D: is NTFS/Healthy/OK with 120.8 GB free; the physical SSD is Healthy and recent NTFS event 98 entries report the volume healthy.
- These checks find no version mismatch or current volume-health warning, but do not identify the `0xc0000006` cause. No VMware service start, reinstall, VM operation, or storage repair was attempted. The exact `dedicated Wazuh VM` VM remains stopped; the guarded elevated helper is still the only approved start path.

### Current endpoint, UAT target and exact-VM preflight — 2026-12-23 06:45 UTC

- **PASS — UAT target/read-only SQL:** UI/API loopback ports `5176/8013` returned 200. Direct SQL using the test URL confirmed `database=cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, runtime `cyberlab_app`, and matching `search_path`. Process ancestry confirmed the backend launch guard and disabled job/Collector/metrics workers. No data was written.
- **PASS — preflight only:** the exact-VM helper sampled 6.85/6.85/6.87 GiB available host RAM, confirmed `dedicated Wazuh VM` VMX identity, `VMAuthdService=Stopped` and zero running VMs. It reported `ServiceOrVMChanged=False`; no guest or service was started.
- **BLOCKED — Windows Agent:** `WazuhSvc` remains Stopped. The owner-provided `icacls` evidence confirms SYSTEM and Administrators Full Control, but native `(1226)` still requires elevated XML/hash/redacted-log evidence. No Agent start/reinstall occurred.
- **BLOCKED — Browser UAT:** Chrome profile chooser remained visible after Guest-mode input and one retry both failed with `failed to activate captured window`. No credentials, form input or UAT write occurred. Prior PASS evidence was not repeated; Narrator speech remains NOT RUN.
- Production schema/data and production event flow were not modified. No Git stage/commit/push, real VM lifecycle action or owner acceptance occurred.

### Focused regression and source scan — 2026-12-23 06:54 UTC

- **PASS:** `scripts/tests/test_wazuh_windows_agent_config.ps1` and `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1` — 2 PowerShell regressions.
- **PASS:** `python -m unittest discover -s scripts/tests -v` — 40 tests.
- **PASS:** `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_wazuh_parser.py` from `backend/` — 30 tests. The first invocation from the repository root failed collection because `app` was not on the import path; rerunning from the correct backend working directory passed.
- **PASS:** guarded PostgreSQL M07 regression `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_m07_security_postgres.py --tb=short --maxfail=1` from `backend/` — 29 passed against disposable schemas in `cyberlab_test`, one existing Starlette/httpx deprecation warning; production `cyberlab` was not targeted.
- **PASS:** `npm.cmd test --prefix frontend` — 62 tests; `npm.cmd run lint --prefix frontend` and `npm.cmd run typecheck --prefix frontend` both exit 0.
- **PASS:** secret-pattern scan of all 57 current changed/added paths found no private-key block, credential URL, or credential assignment. `git diff --check` exits 0 (CRLF normalization warnings only).
- **BLOCKED:** fixture/helper regressions do not establish the live Windows `ossec.conf` parse result. Running the read-only diagnostic from the current Medium-integrity Codex process fails closed with `DIAGNOSTIC=BLOCKED reason=Administrator_required` (exit 2). Keep `WazuhSvc` stopped pending owner-run elevated output.
- No production data, services, VM state, firewall, or Git index/history changed during these checks.

### Current runtime/resource recheck — 2026-12-23 06:57 UTC

- **PASS — host sample:** 6.88 GiB of 15.19 GiB RAM available, CPU load 6%, D: has 112.54 GiB free. This is one point-in-time sample only.
- **PASS — isolated UAT health:** UI `127.0.0.1:5176` and API health `127.0.0.1:8013/api/v1/health` return HTTP 200.
- **BLOCKED — guest access:** `VMAuthdService` remains Stopped/exit 1067; `vmrun -T ws list` reports zero running VMs and the read-only TCP/22 probe to the approved host-only guest returns false. `WazuhSvc` remains Stopped. No service/VM start or other mutation was attempted.

### Windows Agent elevated diagnostic and VM preflight — 2026-12-23 07:42 UTC

- **PASS — installed config metadata:** owner-run Admin diagnostic reports `ConfigRead=PASS`, `.NET XmlParse=PASS`, 4,518 bytes, first bytes `3C-3F-78` (no BOM), exactly one `ossec_config` root and `ExpectedConfigHashMatch=True` for SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB`.
- **UNRESOLVED — native Wazuh parser:** sanitized Agent log still contains `wazuh-agent: ERROR: (1226): Error reading XML file 'ossec.conf': (line 0)` timestamped `07:41:45`. The log timezone is not established and the timestamp is close to the 07:42 UTC diagnostic cycle, so it is treated as potentially current. Project/.NET XML validation and hash equality do not prove native Wazuh acceptance. `WazuhSvc` remains Stopped; no second start/reinstall has been attempted.
- **PASS — exact VM preflight only:** `start-wazuh-manager-vm.ps1 -PreflightOnly` returned `PREFLIGHT_PASS_NO_ACTION`, exact registered `dedicated Wazuh VM` VMX, 6.89/6.89/6.89 GiB RAM, zero running VMs, `VMAuthdService=Stopped`, `ServiceOrVMChanged=False`.
- **BLOCKED — live connectivity:** TCP/1514, 1515 and 55000 are unreachable while the VM is off. The next owner step is the already-approved guarded start helper in Administrator PowerShell. Do not manually repair VMware or retry Agent start until the Manager is online.
- No production database/event, configuration, firewall, service, VM power, or Git change occurred in this diagnostic/preflight pass.

### Windows service and port recheck — 2026-12-23 07:47 UTC

- **PASS — read-only service facts:** `WazuhSvc` is Stopped/Automatic/LocalSystem and its image path is the expected `C:\Program Files (x86)\ossec-agent\wazuh-agent.exe`. The Agent directory grants Authenticated Users read/execute and SYSTEM/Administrators full control; no ACL change is indicated.
- **PASS — host capacity sample:** 6.82 GiB RAM is available (15.19 GiB total). This remains above the previously approved guest-start minimum; the guarded helper remains authoritative and performs its own three-sample check.
- **BLOCKED — live Manager:** `VMAuthdService` remains Stopped/1067, `vmrun` lists zero VMs, and TCP/22, 1514, 1515, and 55000 to the exact guest are unreachable. No service/VM start was attempted from the non-elevated token.
- **PASS — isolated UAT health:** loopback UI/API `5176/8013` still return HTTP 200. No DB write or worker enablement occurred.

### Post-resume state check — 2026-12-23 07:48 UTC

- **PASS — read-only host check:** 7.03 GiB RAM available; UAT UI/API `5176/8013` return HTTP 200. `WazuhSvc` is Stopped/0, `VMAuthdService` is Stopped/1067, and `vmrun` reports zero VMs.
- **BLOCKED — no guest connectivity:** fast bounded TCP probes to `<WAZUH_MANAGER_HOST_ONLY_IP>:22`, `:1514`, `:1515`, and `:55000` all return false.
- A last-24-hour event query found no matching SCM VMAuthd start/failure events; latest `vmware-authd.exe` Application/WER records were at 12:33 local. This does not identify the crash cause and no service retry was made.

### Wazuh Manager live recovery — 2026-12-23 08:20 UTC

- **PASS — owner-started exact guest:** the approved guarded helper reported `STARTED`, VM `dedicated Wazuh VM`, exact VMX `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx`, `AuthService=Running`, and RAM samples 6.63/6.71/6.72 GiB. No other VM was started.
- **PASS — pinned read-only Manager verification:** strict SSH host-key checking succeeded. Ubuntu Server 24.04.5 amd64 has 2 vCPU; `wazuh-manager` is `4.14.11-1`; Manager and the read-only API gateway are active. Guest available RAM was ~3.0 GiB and `/` had ~44 GiB free. Host TCP 22/1514/1515/55000 probes pass.
- **LIMITATION:** guest default route remains NAT via `<NAT_GATEWAY_IP>`; do not describe the guest as fully egress-isolated. A fresh exact UFW rule read was not possible because guest sudo authentication is required. No database, Manager config, firewall, or alert data was changed in this check.
- **PASS — current service state:** Windows `WazuhSvc` is Stopped/Automatic. The old `(1226)` record is timestamped `07:41:45`; no Agent start has occurred since Manager connectivity returned, so native config acceptance and endpoint heartbeat remain unverified. No MSI reinstall or FIM test file was created.
- **PASS — isolated UAT health:** `127.0.0.1:5176/` and `127.0.0.1:8013/api/v1/health` return HTTP 200. Host available RAM is ~0.91 GiB; no new VM or resource-intensive tests were started.
- **NEXT OWNER ACTION:** run the already approved in-place Agent recovery/start wrapper in elevated PowerShell. It verifies the pinned public CA, exact route and ports, reuses the installed MSI, enforces the approved FIM-only scope, and reports service/heartbeat status. Send only its output, with any unexpected secret-like value removed.
- Production Collector/event, production DB writes, live VM lifecycle through CyberLab, Browser UAT/Narrator, Git publication and M07–M14 owner acceptance remain open.

### Windows Agent native XML parser fix — 2026-12-23 08:28 UTC

- **FAIL — live retry reproduced:** after the Manager VM was confirmed active and 1514/1515 were reachable, the approved recovery wrapper still stopped `WazuhSvc` and logged `(1226)` at `15:25:37` local. No heartbeat or test FIM event was created. This proves the failure is independent of Manager availability.
- **PASS — root cause isolated:** elevated diagnostics previously reported the live file begins `3C-3F-78` (`<?x`) and .NET parses it as XML. A local reproduction with the exact `XmlWriterSettings` showed `XmlDocument.Save()` inserts `<?xml version="1.0" encoding="utf-8"?>` even when the input has no declaration. The official Wazuh 4.14.11 Windows default config starts with a comment and `<ossec_config>`, while the versioned legacy Wazuh XML reader has no processing-instruction handling. The generated declaration is therefore misread as an unclosed element.
- **PASS — source correction and regression:** the atomic writer now sets `OmitXmlDeclaration=$true`; the regression begins from a file containing the declaration, exercises the actual atomic writer, and asserts that rewritten output contains no declaration while preserving backup and approved scope. `test_wazuh_windows_agent_config.ps1` and `test_wazuh_windows_agent_diagnostic.ps1` both pass; all four Wazuh Windows PowerShell scripts parse.
- **NOT RUN — live repair/heartbeat:** the fixed writer has not yet been applied to the protected endpoint file. The already-approved Administrator recovery wrapper must be run once more; it will reuse the existing MSI, rewrite only the approved config and report service/connection state. Do not reinstall MSI or create a FIM file if native start fails.
- No production DB, firewall, Wazuh Manager config, VM power state, or Git index/history changed during diagnosis. UAT, production-event and VM lifecycle gates remain separate.

### Current read-only runtime refresh — 2026-12-23 08:37 UTC

- **PASS — Manager services and reachability:** strict pinned SSH succeeded. `wazuh-manager` and `cyberlab-wazuh-api-gateway` report active. Bounded host probes to guest TCP/22, 1514, 1515 and 55000 succeeded. The latest successful full guest fact read at 08:20 UTC identified Ubuntu Server 24.04.5, 2 vCPU, ~3.0 GiB available RAM, ~44 GiB free on `/`, NAT `<WAZUH_GUEST_NAT_IP>` and host-only `<WAZUH_MANAGER_HOST_ONLY_IP>`; this refresh rechecked service state and host reachability, not every guest fact.
- **LIMITATION — isolation:** the guest default route still uses NAT; TCP/1515 listens on `0.0.0.0`. Host-only reachability is verified, but UFW source restrictions were not re-read because that needs guest sudo. Do not describe the guest as fully egress-isolated or broaden network access.
- **PASS — isolated test database target, read-only:** using only `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL`, SQL verified loopback `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, runtime `cyberlab_app`, migration `cyberlab_migrator`, both non-superuser, and revision `20261221_03`. Four user rows currently exist. This was a direct read-only test-target guard; no production URL or write was used.
- **PASS — current UAT page safety:** the temporary in-app tab at `127.0.0.1:5176` redirected to `/login`, consistent with no UAT session. No credentials were entered and no form or login request was submitted. Existing PASS browser assertions were not repeated. The installed Agent remains `WazuhSvc=Stopped/Automatic`; the fixed writer has not been applied live.
- Host free RAM was 1.70 GiB of 15.19 GiB. No additional VM or intensive workload was started. No production Collector/event, live VM lifecycle operation, Git stage/commit/push, or owner acceptance occurred.

### Agent service state after owner retry — 2026-12-23 08:42 UTC

- **PASS — read-only endpoint state:** Windows `WazuhSvc` is now Running/Automatic, PID 25964, and `wazuh-agent.state` exists. The pinned, TLS-verified Wazuh read-only API reports exactly one active agent, internal Manager agent `000`; `<registered-windows-agent>` is absent. This is not proof of Windows Agent enrollment or heartbeat.
- **SAFE STOP — owner wrapper:** the elevated wrapper rejected at its eligibility guard with `A partial-install recovery is allowed only while WazuhSvc is stopped.` No XML rewrite, MSI reinstall or FIM file creation was performed by that invocation. Do not run the same command again while the service is Running.
- **NEXT OWNER ACTION — read-only only:** run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP>` in Administrator PowerShell and return its sanitized output. The diagnostic reads config structure/hash and bounded redacted logs; it does not stop/start services or write files. After that evidence, make a narrowly guarded decision on recovery. The source writer fix remains unapplied to the protected config.
- Official release notes list 4.14.12 (2026-12-21) after deployed 4.14.11-1. No upgrade was made; the selected 4.14.11 profile remains in scope. Package verification and Collector regression for 4.14.12 were not run, and the public OSS EOL date remains undocumented.
- No production event, live VM lifecycle operation, Git write, or owner acceptance occurred.

### Agent recovery guard recheck — 2026-12-23 08:51 UTC

- **PASS — host read-only service state:** `WazuhSvc` remains Running/Automatic, PID 25964. The owner’s latest recovery wrapper exited with `A partial-install recovery is allowed only while WazuhSvc is stopped.` This is the wrapper’s no-overwrite guard; no config write, MSI reinstall or FIM test file creation occurred in that attempt.
- **BLOCKED — endpoint heartbeat:** latest pinned Manager API evidence still lists only internal agent `000`. The Windows endpoint is not confirmed enrolled. Its elevated read-only diagnostic (service/install metadata, config hash and approved-scope match, and redacted recent logs) is the next required evidence before preparing a repair.
- Do not rerun the installer wrapper while the service is Running. No production DB, Manager config, firewall, VM power state or Git index/history was changed by this check.
- The Codex token is not elevated; an attempted read-only diagnostic returned `DIAGNOSTIC=BLOCKED reason=Administrator_required` (exit 2) before reading protected files. Owner-run Administrator PowerShell is required.

### Sai danh tính chứng thư Manager và phục hồi có kiểm soát — 2026-12-23 09:11 UTC

- **FAIL — enrollment TLS của Agent thực tế:** chẩn đoán nâng quyền do chủ dự án gửi xác nhận WazuhSvc=Running, Wazuh Agent 4.14.11, client.keys dài 0 byte, XML khớp phạm vi/hash đã duyệt và liên tục báo “Unable to verify server certificate”. Manager API chưa có agent <registered-windows-agent>.
- **PASS — xác nhận nguyên nhân:** CA pin trên Windows khớp chính xác chứng thư tự ký mà Manager trình bày ở TCP/1515, và xác minh chuỗi CA thành công. Xác minh theo IP <WAZUH_MANAGER_HOST_ONLY_IP> thất bại vì chứng thư cũ chỉ có CN=Wazuh, không có SAN. Không tắt xác minh chứng thư. Wazuh 4.14 yêu cầu CN của Manager là IP/FQDN và hỗ trợ SAN cùng server_ca_path: [xác minh danh tính Manager](https://documentation.wazuh.com/4.14/user-manual/agent/agent-enrollment/security-options/manager-identity-verification.html), [tham chiếu server_ca_path](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/client.html).
- **PASS — đã chuẩn bị sửa lỗi:** scripts/wazuh-manager-rotate-agent-identity.sh tạo cặp chứng thư/khóa CA-server có CN/SAN khớp IP, kiểm tra mục đích CA/server, CN, IP SAN, khóa và TLS; sao lưu cert/key/config trong thư mục chỉ root đọc và có rollback giới hạn. scripts/run-wazuh-manager-agent-certificate-rotation.ps1 gửi script qua SSH đã pin, kiểm tra SHA-256 và chỉ gọi đúng thao tác đã duyệt.
- **PASS — sửa recovery Agent có kiểm soát:** chỉ chấp nhận WazuhSvc đang Running nếu đường dẫn service, phiên bản 4.14.11, client.keys rỗng và config không đổi hoặc khớp đầy đủ phạm vi đã duyệt. Wrapper Windows luôn lấy chứng thư công khai mới, kiểm tra DER SHA-256 và CA constraints trước khi thay file nguyên tử; sau đó giữ phạm vi FIM hiện tại và không cài lại MSI trong recovery.
- **PASS — kiểm tra local:** bash -n và --self-test tạm thời của script chứng thư đều PASS; self-test tạo/kiểm tra cặp tạm cô lập, không sửa cấu hình host/guest. test_wazuh_windows_agent_config.ps1 PASS. Cả năm script PowerShell liên quan parse thành công; secret scan mục tiêu và git diff --check PASS.
- **ĐÃ DUYỆT / CHƯA THỰC THI — xoay chứng thư live:** chủ dự án đã duyệt backup, danh tính IP/SAN mới, một lần restart Manager, chuyển cert công khai, stop/rewrite/start Agent có kiểm soát và rollback chính xác. Bản sửa này chưa thay cert, key, service Manager/Agent, firewall, network hay database live. Bước còn lại cần terminal của chủ dự án để nhập sudo Ubuntu.
- **Đã hoàn thành sau snapshot này:** owner đã chạy helper xoay cert một lần; các kết quả sau xác nhận Agent kết nối và heartbeat active. Không chạy lại helper. Genuine FIM event vẫn là gate riêng.

### Manager TLS certificate đã được đổi trước lượt wrapper — 2026-12-23 09:25 UTC

- **PASS — danh tính cert live:** TLS peer đọc chỉ qua TCP/1515 có SHA-256 <current-Manager-certificate-fingerprint>, CN <WAZUH_MANAGER_HOST_ONLY_IP>, IP SAN <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint true, TLS 1.3. Một handshake thứ hai dùng CA pin tạm từ chính public cert và hostname/IP checking đã PASS.
- **PASS — so sánh trạng thái:** cert public đang stage trên Windows vẫn SHA-256 <previous-Manager-certificate-fingerprint>, CN Wazuh, không SAN. Đây là nguyên nhân Agent cũ không xác minh được Manager.
- **SAFE STOP — helper đã chạy:** chủ dự án thực thi runner. Script SHA-256 qua pinned SSH PASS, nhưng remote guard từ chối vì fingerprint trong file Manager không còn là baseline cũ. Lượt này dừng trước backup/thay file/restart, không thay Manager hay Agent. Cert live hợp lệ hiện tại được xác minh độc lập; không chạy lại thao tác xoay Manager.
- **BLOCKED — Windows heartbeat:** chưa có kết quả chạy wrapper Agent với cert mới; không tuyên bố Agent đã enrollment/connected. Bước tiếp theo duy nhất là Administrator PowerShell dùng pin <current-Manager-certificate-fingerprint>. Wrapper sẽ lấy cert hiện tại qua pinned SSH; nếu cert file không khớp pin hoặc CA constraints thì dừng trước khi thay local cert/service. Chỉ tiếp tục khi wrapper báo success rồi Manager API xác nhận <registered-windows-agent> active.
- **PASS — topology/resource refresh:** host-only TCP/22, 1514, 1515, 55000 reachable; cùng các cổng trên VMware NAT address đều CLOSED từ Windows. Guest route vẫn mặc định đi NAT, vì vậy egress isolation chưa được chứng minh. Guest hiện Ubuntu Server 24.04.5, Wazuh Manager/API gateway active, khoảng 3.1 GiB RAM khả dụng và khoảng 44 GiB trống trên /var/ossec. Host sample: 2.85 GiB RAM khả dụng, CPU 7.9%, C: 20.6 GiB và D: 112.5 GiB trống.
- UAT UI/API loopback 5176/8013 trả HTTP 200; giữ nguyên vì còn phục vụ UAT. Không tạo FIM event, không bật production Collector, không ghi cyberlab, không thao tác VM power, Git hoặc M15.

### Regression cert pin bổ sung — 2026-12-23 09:27 UTC

- Mở rộng PowerShell regression để trích đúng hàm pin của wrapper, tạo cert X.509 tạm không ghi vào cert store, xác minh pin DER đúng được chấp nhận, pin sai và chứng thư non-CA bị từ chối; cleanup cert/temp folder sau test.
- scripts/tests/test_wazuh_windows_agent_config.ps1 PASS; parser PowerShell PASS. Đây là test source/local, không thay đổi cert trên host hoặc guest và không làm thay đổi evidence TLS live.

### Windows Agent enrollment và Collector read-only preflight — 2026-12-23 09:32 UTC

- **PASS — Agent wrapper:** chủ dự án chạy `stage-and-install-wazuh-windows-agent.ps1` trong PowerShell nâng quyền với pin `<current-Manager-certificate-fingerprint>`. Wrapper tái sử dụng MSI partial đã xác minh (không cài lại), xác nhận WazuhSvc Running, Wazuh Agent 4.14.11-1 `connected`, agent name `<registered-windows-agent>`, Manager/enrollment TCP 1514/1515 và FIM-only scope `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. Windows Event Logs, Syscollector, SCA, rootcheck và Active Response vẫn disabled; chưa tạo test event.
- **PASS — xác minh độc lập Manager API:** từ current backend virtualenv, read-only request qua HTTPS/CA bundle đã cấu hình trả 2 Agent, trong đó `<registered-windows-agent>=active`; Manager version `Wazuh v4.14.11`. Không in credentials.
- **PASS — SSH trust:** current SFTP client dùng strict `RejectPolicy`, loaded pinned known-hosts, key-based auth và kết nối guest thành công. `alerts.json` chưa tồn tại tại đường dẫn cấu hình; không đọc/ghi dữ liệu alert.
- **BLOCKED — Collector/live event gate:** `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`. Không bật production worker hoặc ghi vào `cyberlab`; cần owner phê duyệt riêng trước một FIM event thật trong test folder đã duyệt. Chỉ sau event mới có thể nghiệm thu Collector → PostgreSQL → Dashboard → Notification → Incident → Audit → CSV.
- **BLOCKED — privileged CLI attempt:** `sudo -n /var/ossec/bin/agent_control -l` cần sudo password; thay vào đó Manager API đã independently xác minh trạng thái active.
- Không tạo FIM event, không ghi database, không đổi mạng/firewall hoặc trạng thái VM khác, không thực hiện Git action. UAT current-source UI/API 5176/8013 vẫn đang chạy; host free RAM tại lần quan sát 2.54 GiB.

### Sửa initial checkpoint cho nguồn Wazuh chưa có file — 2026-12-23 09:37 UTC

- **Root cause:** Manager chưa tạo `/var/ossec/logs/alerts/alerts.json` trước alert đầu tiên. Adapter cũ báo nguồn SFTP lỗi; nếu lần đầu thấy file đã chứa event thì checkpoint initial có thể bỏ qua phần lịch sử đầu tiên.
- **Fix:** initial read khi file chưa tồn tại trả checkpoint candidate với generation sentinel/offset 0; lần đầu file xuất hiện được đọc từ byte 0 và không báo gap. Nếu file mất sau một checkpoint thật, adapter tiếp tục báo lỗi nguồn.
- **PASS:** `backend/tests/test_wazuh_parser.py` 32/32; test mock chứng minh missing-file → first alert mới và empty-file → first alert được đọc trọn vẹn, không gap. Live read-only API xác nhận Manager v4.14.11, Agent active; live SFTP preflight xác nhận nguồn chưa tạo, offset 0, không payload.
- Không bật Collector production, không persist checkpoint hoặc ghi DB, không tạo event. Worker vẫn `false`.

### Production target/policy gate preflight — 2026-12-23 09:37 UTC

- **PASS — target guard read-only:** runtime URL xác nhận database `cyberlab`, role `cyberlab_app`, loopback `127.0.0.1/32`, schema `public`. Riêng migration URL read-only xác nhận role `cyberlab_migrator`, cùng database, Alembic `20261221_03`. Table `security_source_checkpoints` tồn tại nhưng chưa có row `local-manager`. Không ghi DB.
- **BLOCKED — policy:** `security_policies` production hiện rỗng; vì vậy Collector không thể auto-create incident/notification. Chỉ có một active admin/analyst notification recipient với low threshold.
- FIM file-added event dùng rule 554, level 5 trong Wazuh 4.14.11 [ruleset](https://fossies.org/linux/misc/wazuh-4.14.11.tar.gz/wazuh-4.14.11/ruleset/rules/0015-ossec_rules.xml). Policy min level 5 sẽ ảnh hưởng **mọi** alert level ≥5, không chỉ acceptance file. Cần owner phê duyệt policy và bật Collector trước production write.
- **PASS — least privilege:** runtime `cyberlab_app` chỉ có UPDATE theo cột Agent cần thiết; không có table-wide UPDATE/DELETE trên `security_agents`, và `audit_logs` chỉ INSERT. Các quyền được query read-only qua migration role; không sửa grants.
- **PASS — regression:** `test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation` 1/1 PASS trên PostgreSQL schema test cô lập (1 cảnh báo Starlette/httpx deprecation); production không được dùng làm test target.

### Manager/Agent and current-source browser refresh — 2026-12-23 10:07 UTC

- **PASS — independent Agent heartbeat:** read-only `WazuhManagerAPI.list_agents()` using the configured TLS CA returned Manager `Wazuh v4.14.11`, `agent_count=2`, and external agent `001 / <registered-windows-agent> / active`. No credential was printed. The owner-run elevated wrapper reported Agent `4.14.11-1`, WazuhSvc Running, `connected`, and FIM only under `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`; telemetry sources and Active Response remain disabled.
- **PASS — guest read-only facts:** strict SSH identity is pinned; Ubuntu Server 24.04.5, 2 vCPU, ~3.8 GiB guest RAM, ~46.5 GB available on `/var/ossec`; NAT `<WAZUH_GUEST_NAT_IP>/24` and host-only `<WAZUH_MANAGER_HOST_ONLY_IP>/24`, with default route through NAT. Exact UFW status/rules still require interactive sudo and were not claimed. No route/firewall change occurred.
- **PASS — host/current UAT health:** at 10:07 UTC host available RAM was 2.65 GiB / 15.19 GiB, average CPU 8%; UI/API `127.0.0.1:5176/8013` returned 200. No intensive workload or extra VM was started.
- **PASS — isolated browser smoke:** Admin login → dashboard render → logout passed on the guarded current-source `cyberlab_test` schema with Collector disabled. Temporary `5175/8012` processes were stopped. Displayed test-schema rows were not Wazuh evidence.
- **NOT RUN/BLOCKED:** genuine event and production chain still await the one-event owner approval; no production policy/checkpoint/event/incident/notification was written. Narrator speech and live VM lifecycle remain not run; M07–M14 owner acceptance remains pending. Deployed 4.14.11-1 is unchanged although official release notes list 4.14.12; no patch upgrade was performed.

### Read-only host/hypervisor refresh — 2026-12-23 10:08 UTC

- **PASS — host inventory:** `VMAuthdService=Running/Automatic`; read-only `configured vmrun.exe path list` reports exactly the `dedicated Wazuh VM` VM running; `configured VBoxManage.exe path list runningvms` reports no VirtualBox VMs. No VM action was sent.
- Host available RAM is 2.94 GiB, below the 4 GiB threshold to start another guest. No new VM or intensive workload was started.
- `5175/8012` are closed; current owner UAT `5176/8013` remain bound to loopback PIDs already identified and are left running for the pending owner Narrator check. No service or database was changed.

### Read-only state recheck — 2026-12-23 10:20 UTC

- **PASS — Wazuh status:** CA-verified read-only Manager API returned two agents and `<registered-windows-agent>=active`; Wazuh Manager reports 4.14.11. No API credential or alert payload was printed.
- **PASS — UAT availability:** `127.0.0.1:5176/` and `127.0.0.1:8013/api/v1/health` both returned HTTP 200. The test-only 5175/8012 pair remains closed.
- **Resource/provider:** host 3.07 GiB available, CPU average 3%; VMware inventory still has only `dedicated Wazuh VM`, VirtualBox has none. No VM/service operation was issued. Memory remains below the 4 GiB lifecycle start gate.
- No production policy, checkpoint, event or application write occurred. Existing UAT and prior Browser PASS evidence were not repeated.

### Windows Agent and target recheck — 2026-12-23 10:24 UTC

- **PASS — owner-run Windows Agent wrapper:** owner output confirms Wazuh Agent `4.14.11-1`, WazuhSvc Running, connection `connected`, Manager/enrollment TCP `1514/1515`, and FIM limited to `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response are disabled. The verified partial install was reused; MSI was not rerun. No FIM test event was created.
- **PASS — independent Manager/API recheck:** CA-verified read-only Manager API returned two agents and `<registered-windows-agent>=active`; Manager version is `Wazuh v4.14.11`. No credentials or alert payload were emitted.
- **PASS — production target remains unchanged:** a read-only transaction through runtime role `cyberlab_app` confirmed `cyberlab`, schema `public`, zero `security_policies`, and zero `local-manager` checkpoints. Local production Collector configuration is disabled. No production row or checkpoint was written.
- **PASS — current UAT availability:** loopback UI `5176` and API health `8013` both returned HTTP 200. This check did not repeat Browser UAT assertions or write UAT/production data.
- Host sample: 3.12 GiB available RAM and 36% instantaneous CPU load. The host has not met the separate 4 GiB gate for starting another VM. No VM action was issued.
- **NOT RUN / BLOCKED:** production Collector/event chain remains behind explicit owner approval because the only configured threshold policy would apply to every alert at level 5 or above; actual Narrator speech and selected real VM lifecycle remain incomplete. No event, policy, incident, notification, audit row, export, database migration, firewall/network change, or Git action occurred.

### Production loopback services safely restored — 2026-12-23 10:33 UTC

- **PASS — production service availability:** current-source API/UI now respond on `127.0.0.1:8000/5173`. Health is HTTP 200, Swagger HTTP 200, OpenAPI contains 78 paths, and the Vite API proxy returns `{"status":"ok"}`. Both TCP listeners are loopback-only.
- **Worker safety:** the processes were started with VM-job, inventory sync, resource metrics and Wazuh Collector disabled. These overrides were process-scoped; `backend/.env` was not edited. The start script's read-only database/least-privilege preflight passed. No Alembic migration or application-data write was performed.
- **PASS — current production database:** read-only verification through the migration role confirms Alembic revision `20261221_03`; runtime role remains `cyberlab_app`. Security-policy and Collector-checkpoint counts were zero before startup, and the Collector remains disabled.
- Host now has 2.77 GiB available RAM / 15.19 GiB; only `dedicated Wazuh VM` is running in VMware, and no VirtualBox VM is running. WazuhSvc is Running. No VM state changed.
- **NOT RUN / BLOCKED:** production FIM event chain still requires the pending owner approval for the global level-5 policy and the single genuine event. No test file was created. Narrator speech and a selected CyberLab VM lifecycle remain incomplete.

### Guest firewall read-only check — 2026-12-23 10:35 UTC

- Strict host-key-pinned SSH reached the Wazuh guest, but the non-interactive `sudo -n /usr/sbin/ufw status verbose` check failed closed with “sudo: a password is required.” No firewall command with elevated rights ran and no firewall/network setting changed.
- **NOT VERIFIED:** exact UFW policy and complete guest isolation. Existing host-only connectivity/host-side NAT probes do not substitute for the guest firewall rules. Owner can close this evidence gap by running `sudo ufw status verbose` in the Ubuntu console and sharing only the output, never the password.

### Agent connection and targeted regression refresh — 2026-12-23 10:44 UTC

- **PASS — owner-run Agent recovery:** owner output from `stage-and-install-wazuh-windows-agent.ps1` reports `Result=PASS`, Agent `<registered-windows-agent>` version `4.14.11-1`, service Running, connection `connected`, Manager TCP/1514, enrollment TCP/1515, and FIM only under `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. The verified partial install was reused; MSI was not rerun. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. No FIM event was created.
- **PASS — independent read-only Manager API:** current local client used the configured CA bundle and TLS verification; result was Manager `Wazuh v4.14.11`, two agents, and `<registered-windows-agent>=active`. No secret, token, agent key or alert payload was printed.
- **PASS — targeted regressions:** `cd backend; .\.venv\Scripts\python.exe -m pytest tests\test_wazuh_parser.py -q` = 32 passed; Wazuh Manager/enrollment/API gateway/Collector configuration helper tests = 40 passed + 23 subtests passed; Windows Agent config and read-only diagnostic PowerShell regression scripts both passed.
- Host free RAM sample was 2.89 GiB. No VM, service, network or database state was changed in this refresh.
- **STILL BLOCKED / NOT RUN:** production Collector/policy and genuine event remain behind explicit owner approval; guest UFW output remains unverified; Narrator speech and a selected real VM lifecycle remain incomplete. M07–M14 are not owner-accepted.

### Loopback health and alert-source metadata — 2026-12-23 10:47 UTC

- **PASS — service GET checks:** production API health `127.0.0.1:8000/api/v1/health`, UI `127.0.0.1:5173/`, UAT API health `127.0.0.1:8013/api/v1/health`, and UAT UI `127.0.0.1:5176/` each returned HTTP 200. Production OpenAPI reports 78 paths.
- **PASS — pinned SFTP metadata-only read:** the approved Wazuh source check returned 0 file bytes and 0 alert payload bytes. This does not establish that a file exists or that an event was produced. No alert was ingested.
- **No production side effect:** no Collector worker was enabled; no application write, policy, checkpoint, event or VM action occurred.

### Current read-only runtime recheck — 2026-12-23 10:51 UTC

- **PASS:** CA-verified Manager API still reports Wazuh `4.14.11`, two agents and `<registered-windows-agent>=active`.
- **PASS:** strict host-key-pinned SFTP metadata read still reports 0 source bytes and returns 0 payload bytes.
- **PASS:** production API/UI and UAT API/UI GET health checks all return HTTP 200. No Collector, database, policy, alert, VM or network mutation occurred.

### Production DB target/least-privilege recheck — 2026-12-23 10:53 UTC

- Runtime URL guard confirmed loopback database `cyberlab` as `cyberlab_app`. A read-only attempt to read `alembic_version` was denied with PostgreSQL SQLSTATE `42501`; the transaction rolled back. This is consistent with intended runtime-role separation; no privilege was added.
- The separate migration-role read-only check passed for target `cyberlab` / schema `public`, revision `20261221_03`, zero security policies, and zero `local-manager` source checkpoints.
- No application data, policy, checkpoint or schema was changed.

### Live Wazuh API gateway deny checks — 2026-12-23 10:55 UTC

- **PASS:** TLS 1.2+ validation succeeded with the configured CA. A syntactically valid dummy bearer token received HTTP 403 for the forbidden agent-key route; a POST to the read-only `/agents` route received HTTP 405. Response bodies and credentials were not printed.
- This checks the live gateway route allowlist and method guard only; it does not claim a live application write or replace the allowed read-only Manager API test.

### Owner-provided UFW and isolated UAT refresh — 2026-12-23 16:31 UTC

- **PASS — guest firewall:** owner supplied the actual sudo ufw status verbose output. UFW is active; inbound default is deny, outbound is allow, routed traffic is disabled. Rules on ens193 target <WAZUH_MANAGER_HOST_ONLY_IP> and permit source <WINDOWS_HOST_ONLY_IP> only for TCP 22, 55000, 1514 and 1515. This does not isolate outbound NAT traffic.
- **PASS — reachability:** earlier read-only Test-NetConnection checks succeeded to the guest host-only address <WAZUH_MANAGER_HOST_ONLY_IP> on the four permitted ports and failed to the NAT address <WAZUH_GUEST_NAT_IP>.
- **PASS — loopback service health:** production UI/API on 5173/8000 and isolated current-source UAT on 5177/8014 return HTTP 200. UAT startup guard confirms cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, revision 20261221_03, and process-scoped Collector/jobs/metrics disabled.
- Ports 5175/8012 were also observed listening, but their exact database/schema target was not verified; they were not used or stopped. No production DB write, policy, Collector activation, event, VM operation or Git operation occurred.
- **NOT RUN:** Narrator actual speech, genuine production event propagation and selected live VM lifecycle. Overall M07–M14 readiness remains **NOT READY**.

### Wazuh package integrity, live resource and credential recovery — 2026-12-23 16:47 UTC

- **PASS — installed-source package integrity:** local DEB SHA-256 equals the pinned provisioning hash. Verified the embedded _gpgbuilder OpenPGP signature and every signed archive-member hash with gpgv using Wazuh's key fingerprint 0DCFCA5547B19D2A6099506096B3EE5F29111145. The exact DEB is the source file referenced by the provisioning script and the guest install log; no reinstall/upgrade occurred. The temporary verifier transferred only the public key, signature member and hash manifest over pinned SSH; it cleaned its guest staging files.
- **PASS — live guest facts:** strict SSH host-key pin remains <pinned-SSH-host-key-fingerprint>. Guest is Ubuntu 24.04.5 LTS x86_64, 2 vCPU, 3.8 GiB RAM / about 3.0 GiB available, 54 GiB root volume / about 44 GiB free at /var/ossec, and wazuh-manager 4.14.11-1 is active. ens193 is host-only <WAZUH_MANAGER_HOST_ONLY_IP>; ens161 is NAT <WAZUH_GUEST_NAT_IP> and remains the default route. UFW owner evidence restricts inbound to host-only source <WINDOWS_HOST_ONLY_IP> on 22, 55000, 1514 and 1515; routed traffic is disabled, while outbound NAT remains allowed.
- **PASS — current host resource observation:** about 0.93 GiB free of 15.19 GiB. No additional VM, service restart or heavy workload was started. The owner-reported running VM list contains only dedicated Wazuh VM.
- **PASS — migration credential incident recovery:** a prior diagnostic incorrectly passed a SQLAlchemy URL directly to Psycopg; connection establishment failed and the driver exception exposed the local migration URL in tool output. No database query/write occurred in that failed attempt. After owner approval, cyberlab_migrator's password was rotated to a fresh value not printed or placed in Git; both ignored migration URLs in backend/.env were updated. Read-only new-login checks passed for cyberlab and cyberlab_test. Production is still at revision 20261221_03 with zero security policies, local-manager checkpoints, local-manager alerts and auto-incidents. Runtime cyberlab_app login guards for both databases also pass.
- **Version/support note:** official Wazuh release notes list 4.14.12 (2026-12-21) and 5.0.0 (2026-12-15) after 4.14.11. Official documentation does not identify a public OSS EOL date in the sources reviewed. No upgrade was made; the 4.14.11 Manager/Agent contract remains the live tested baseline.
- **NOT RUN/BLOCKED:** production Collector/policy and genuine event chain still await owner approval. The tested policy threshold is global: min rule level 5 applies to each new alert at level 5 or above, not only the intended FIM alert. Narrator speech and app-mediated VM lifecycle remain incomplete; final readiness remains NOT READY.

## Read-only Wazuh and UAT verification — 2026-12-23 16:51 UTC

- **PASS — Manager API:** used the ignored local Collector settings and pinned CA to perform read-only authentication and agent inventory. The Manager API returned two agents, both active. The Collector worker remained disabled; no CyberLab database or audit write occurred.
- **PASS — SFTP trust and metadata:** connected using the pinned SSH known-hosts entry and configured key, then issued only `lstat` for the configured `alerts.json` path. The file is absent; zero alert bytes were read and no remote write was attempted. This is configuration/connectivity evidence, not alert evidence.
- **PASS — service availability:** production UI/API on `127.0.0.1:5173/8000` and guarded UAT UI/API on `127.0.0.1:5177/8014` returned HTTP 200. No browser login or UAT mutation was performed in this check.
- **PASS — local review hygiene:** `git diff --check` passed; no paths are staged; `backend/.env` exists, is ignored, and is not tracked. A broad pattern scan matched only two Wazuh/security test files; manual review confirmed isolated test strings, not credentials. No commit or push was performed.
- **Still NOT READY:** production Collector/policy/event-chain remains behind owner approval; the level-5 auto-incident policy applies to every new alert at level 5 or higher. Narrator speech and owner-selected live VM lifecycle remain unverified. The last recorded host memory sample was 0.93 GiB available; no new VM was started.

## Approved production gate — execution hold, 2026-12-23 16:53 UTC

- Owner approved enabling the production Collector, a temporary global level-5 auto-incident policy, and one benign FIM marker in the approved test folder.
- The required controlled backend stop/start command was rejected by the execution policy before it ran. The denial was reported as `Rejected by policy`; no workaround or alternate process-control API was attempted.
- Read-only post-check confirms `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`, production API health remains OK with one listener, and no policy or FIM marker was created. No production DB write occurred.
- The production `/policies` page requires an Admin sign-in. The login page is open for owner takeover; no credentials were entered. Live event acceptance remains pending both the runtime restart gate and authenticated policy creation.

## Production Admin access verified — 2026-12-23 17:09 UTC

- **PASS — UI authentication/authorization:** the production `http://127.0.0.1:5173/policies` page is authenticated and exposes Sign out and policy-management controls. The page shows zero policies. No form was submitted and no production record changed.
- **Still unchanged:** backend health is OK, `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`, and no policy or FIM marker exists. The previously rejected controlled backend restart remains the only prerequisite to starting the approved production event workflow; do not create an enabled global policy while the Collector cannot run.

## Guarded production Collector restart preparation — 2026-12-23 17:17 UTC

- Added `scripts/enable-production-wazuh-collector.ps1` as the owner-run recovery path after the execution environment rejected agent-managed process control. It requires `-Enable`; default invocation is a no-op. It checks a read-only PostgreSQL target (`cyberlab/public`, `cyberlab_app`, non-superuser, loopback), verifies the port-8000 listener and tracked PIDs belong to this project, and targets only the backend (not the frontend). It restores the prior env flag and backend on failure.
- **PASS — PowerShell 5.1 syntax:** `Parser.ParseFile` accepted the script.
- **PASS — dry run:** `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\enable-production-wazuh-collector.ps1 -Enable -WhatIf` reported the expected production DB guard and exact backend target, then `NO_CHANGE`. No process, env flag, policy or DB data changed.
- **Current state:** production backend health is OK; local Collector flag remains false. Owner Admin is authenticated at `/policies`, with zero saved policies. Do not create the global policy until the Collector can run.
- **Owner-run command after review:** `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\enable-production-wazuh-collector.ps1 -Enable`. The tool policy blocked agent-run stop/start, so the real restart and live ingestion have not occurred.

## Production event attempt — 2026-12-23 17:33 UTC

- **PASS — Collector target and runtime:** the guarded owner-run helper set `CYBERLAB_SECURITY_COLLECTOR_ENABLED=true`. Backend `GET /api/v1/health` returns 200. Read-only SQL confirms `cyberlab/public`, connected as non-superuser runtime role `cyberlab_app` over loopback. The established production Alembic revision remains `20261221_03`; no migration was run. Collector checkpoint reports healthy, no error, offset 0 and observed file size 0; its timestamp continued to advance. The CA-verified Manager API returns both `<guest-hostname>` and `<registered-windows-agent>` as active.
- **PASS — approved production policy lifecycle:** created `Wazuh live FIM acceptance 20261223` with minimum rule level 5 and auto-incident enabled, then disabled it after the attempt. Database verification confirms the policy is disabled, and audit shows one successful `security.policy.create` and one successful `security.policy.update`. The policy remains as disabled history; it was not deleted.
- **PASS — genuine test input:** created exactly one benign 57-byte marker at `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test\cyberlab-live-fim-acceptance-20261223.txt`. It remains in place to avoid generating a second delete event.
- **PASS — Agent / required Manager processes:** the owner-run elevated diagnostic reports Wazuh Agent 4.14.11, service Running, enrolled key material present, XML parse PASS, the expected FIM directory with `realtime=yes`, and no warnings/errors in the most recent 80 Agent log lines. Owner's Manager status output reports `wazuh-remoted`, `wazuh-syscheckd`, `wazuh-analysisd`, `wazuh-logcollector`, `wazuh-db`, `wazuh-authd`, and `wazuh-apid` running. `wazuh-clusterd` is not running, consistent with standalone Manager mode.
- **FAIL — genuine event not observed:** after approximately eight minutes, the strict host-key-pinned SFTP source says `/var/ossec/logs/alerts/alerts.json` does not exist. PostgreSQL still has 0 security alerts, 0 incidents and 0 notifications. The benign marker therefore did not establish the expected Manager alert.
- **NOT RUN — downstream acceptance:** no alert-backed Dashboard, notification, incident, event-audit or CSV verification was possible. These remain NOT RUN, not PASS. No fixture or synthetic record was used.
- **BLOCKED — remaining read-only diagnosis:** Windows installed Agent configuration is verified by its elevated diagnostic. The first Ubuntu multi-command output shows required single-Manager daemons running, but alert-file `ls` and `jsonout_output`/`log_format`/`log_alert_level` were not returned because those commands were entered while sudo was prompting for a password. `GET /manager/status` is 403 for the configured least-privilege API role; no privilege was widened. The owner has a corrected one-line sudo command to return those read-only facts.
- **Cleanup/state:** the temporary level-5 policy is disabled; the production Collector remains enabled as approved; the marker is retained. No schema/database migration, VM power, network, or Git history operation occurred. M07–M14 remains **NOT READY**.

## Read-only source persistence recheck — 2026-12-23 17:40 UTC

- The same pinned SFTP read again found `/var/ossec/logs/alerts/alerts.json` absent, approximately 15 minutes after the sole marker was created. No further marker or file change was made.
- Read-only PostgreSQL verification still reports 0 alerts, 0 incidents, 0 notifications, 31 audit rows, one disabled temporary policy and two agents. The source checkpoint remains healthy with offset and file size both zero; its `updated_at` continued advancing, confirming the Collector loop is running.
- This narrows the unresolved issue to the Manager/Agent event-generation/output path rather than a stopped Collector. The Manager's live `jsonout_output` setting and alert-file metadata remain unverified pending the owner's corrected read-only sudo command.

## Owner-provided Manager/Agent diagnostics — 2026-12-23

- Owner-provided runtime snapshot: production DB target `cyberlab/public`, runtime `cyberlab_app`, loopback `true`, Collector flag `true`, backend health `ok`; the frontend was not restarted in that operation.
- Owner-run Windows Agent diagnostic: Wazuh Agent 4.14.11 service Running; enrollment state present; config XML and approved scope checks PASS; FIM is `realtime=yes` on the approved test directory; no recent Agent warnings/errors.
- Owner-provided Manager status output confirms the core single-Manager daemons are running. The same output did not contain alert-file metadata or the alert-output settings.
- A strict pinned-SSH read-only attempt with `sudo -n` returned `sudo: a password is required`; it stopped before running any privileged check. No config or service was modified.
- Event result stays **FAIL/not observed** and downstream event-backed UI/database assertions stay **NOT RUN**. Do not generate another event until the alert-output check explains the first attempt; the sole approved benign marker remains in place.

## Manager alert-file output and SFTP visibility — 2026-12-23 18:17 UTC

- Owner's read-only `sudo` output confirms `jsonout_output=yes`, `log_alert_level=3`, and Manager core daemons remain running in standalone mode. Guest-root metadata reports `alerts.json` present at 2,641,640 bytes and `alerts.log` at 1,338,766 bytes (guest-local displayed timestamp 18:08). This supersedes earlier observations that the files were absent at 17:40; it does not prove the approved marker is among those alerts.
- A current read through the production Collector's configured, pinned SFTP adapter still returns the initial-source sentinel (`visible=false`, `file_size=0`, no bytes read). A guarded read-only PostgreSQL transaction confirms `cyberlab/public` at `20261221_03`, 0 `security_alerts`, and one checkpoint for `cyberlab-wazuh` with `source_status=healthy`, `byte_offset=0`, `observed_file_size=0`, `gap_detected=false`; the checkpoint was updated at 18:16 UTC. There is one disabled temporary policy and 32 audit rows. No alert payload was read and no database write occurred in this verification.
- Evidence now points to a visibility mismatch between the Manager alert directory and the restricted SFTP/chroot path, while the Collector process itself is polling. A read-only guest check of the bind mount and SFTP identity is pending. Do not change the mount, ACL, service, or policy until the output is reviewed; do not create a second marker.
- Genuine marker alert remains **FAIL/not verified**; downstream Dashboard/Notification/Incident/Audit/CSV assertions remain **NOT RUN**. M07–M14 remains **NOT READY**.

## Full read-only revalidation — 2026-12-23 18:32 UTC

- **PASS — host/runtime:** `vmrun list` reports exactly the already-running `CyberLab-Wazuh` VM; no VM was started or stopped. Host has 6.49 GiB available, CPU sample 33%, D: free 111.65 GiB. PostgreSQL 18 and VMware Auth service are Running. Production and guarded UAT UI/API health return HTTP 200 and bind to loopback.
- **PASS — guest and SSH identity:** strict pinned SSH succeeds. Ubuntu Server 24.04.5 x86_64, kernel 6.8.0-155, 2 vCPU, ~3.0 GiB available, 44 GiB free on `/` and `/var/ossec`. Interfaces are NAT (`ens161`) and host-only (`ens193`); NAT remains the default route. Manager API reports Wazuh 4.14.11 and two active agents.
- **PASS — observed ingress restriction:** host-only TCP probes to 22/1514/1515/55000 succeed; probes to the same ports at the NAT address fail. Owner-provided UFW evidence still says inbound default deny and only the host-only peer is allowed. Outbound is allowed and the guest has a NAT route, so full egress isolation is not proven.
- **PASS — database target/head:** read-only role guard confirms `cyberlab/public`, loopback, revision `20261221_03`; local Alembic has sole head `20261221_03`. No migration, DB write, or SQLite import occurred.
- **FAIL/not verified — source event:** pinned SFTP `lstat` still reports `alerts.json` absent. Read-only production query reports 0 Wazuh alerts, one disabled policy, and checkpoint generation `sftp-v3:source-not-created`, offset/file size 0. The guest-root metadata previously reported a 2,641,640-byte alert file. No alert payload was read.
- **Safety gate:** the SFTP checkpoint sentinel means that when the path becomes visible, the running collector can start at byte zero and read existing log history, not only the approved marker. Do not restore the mount, edit the cursor, or restart/disable Collector without an explicit bounded ingestion plan and owner approval. The read-only guest command must first confirm source/chroot inode, mount options, restricted-user permissions, and marker-name presence.
- Wazuh package signature was already verified at 16:47. Official release notes now show 4.14.12 released after deployed 4.14.11; no upgrade was performed. The same-version Manager/Agent compatibility remains confirmed live.
- Narrator spoken output and safe app-mediated lifecycle on an owner-selected VM are still **NOT RUN**. M03–M06 remain accepted; M07–M14 remains **NOT READY**.

## Access and health refresh — 2026-12-23 18:41 UTC

- Branch `feature/final-live-integration` is clean and synchronized with origin at `52f6155a3fc7990135bc2b5f8e028f0f0b81f60f`. Production/UAT UI roots and API `/api/v1/health` return HTTP 200; health payload is `status=ok`. Only the already-running `CyberLab-Wazuh` VM is listed.
- Strict pinned SSH remained usable, but a noninteractive `sudo -n` attempt returned `sudo: a password is required` before running the source/chroot/marker diagnostic. No guest data or configuration changed. Interactive owner sudo is still needed for that read-only check.
- Chrome had no target window; a fresh window showed the Windows lock screen. Browser automation stopped without navigation, authentication or application mutation. Interactive UAT and Narrator speech remain unverified.
- The Manager alert file/SFTP visibility mismatch and possible byte-zero historical catch-up remain unresolved. No Collector, DB, network, service or VM changes occurred.

## Collector backfill behavior verified from source — 2026-12-23 18:46 UTC

- `WazuhSFTPAlertSource.read()` handles the persisted missing-file sentinel by resetting the first visible source offset to zero. `SecurityCollectorWorker.run_once()` parses that data and `persist_collector_batch()` stores valid alerts and policy effects. The isolated regression `test_sftp_source_waits_for_initial_file_then_reads_first_alert_without_gap` confirms first-file read from zero.
- This establishes a concrete risk of historical ingestion from the existing 2.64 MB file if SFTP visibility is repaired while the current production cursor is still the sentinel. The approved one-marker attempt does not authorize that broader backfill. No source change or live mutation was made.

## SFTP mount ordering diagnosis — 2026-12-23 19:00 UTC

- **PASS — read-only owner/guest evidence:** owner output confirms `jsonout_output=yes`, `log_alert_level=3`, existing guest-root `alerts.json`/`alerts.log`, and active standalone Manager daemons. A separate strict-pinned SSH read finds Manager active, the expected mount unit inactive but enabled, target not mounted, and no `alerts.json` in the SFTP target. The current-boot journal reports a systemd ordering cycle with `local-fs.target`.
- **PASS — corrective validation:** the mount template and scoped repair helper now avoid that cycle. Repair is fail-closed, checks the exact baseline and inactive state, backs up the unit, validates it, disables auto-activation, reloads systemd, and never starts/exposes the mount. Focused unit suite 19/19, Bash syntax, PowerShell parser, guest `systemd-analyze verify` on an isolated temporary candidate, temporary-directory cleanup and `git diff --check` pass.
- **BLOCKED — guest sudo:** owner must run the PowerShell wrapper in `OWNER-UAT.md`; helper is not yet applied. No guest config/service, mount, Collector cursor, production database, marker, or VM state changed in this check.
- **FAIL — genuine FIM alert not verified.** The existing file size and root-view presence do not prove the marker was recorded or read. The production cursor remains at `sftp-v3:source-not-created`, offset zero; exposing the file can cause history ingestion. Dashboard, notification, incident, audit and CSV assertions remain **NOT RUN** pending bounded cursor handling and source visibility.

## Wazuh live recheck — 2026-12-24 08:15 UTC

- **PASS — host-only reachability:** `vmrun list` shows the single exact `CyberLab-Wazuh` VM; host TCP checks to guest ports 22, 1514 and 1515 pass. No VM power action was taken.
- The later 19:35 UTC owner-UAT checkpoint records the corrected mount-order unit applied and deliberately disabled/inactive. This supersedes the 19:00 historical handoff saying the helper was not yet applied; no mount is active in this current source check.
- **PASS — Manager output:** the owner-provided read-only guest console output shows the core standalone daemons active, JSON alert output enabled and both guest-root alert files present. No alert payload was shown.
- **FAIL — restricted SFTP visibility:** the application adapter was called with its initial read-only request (`read(None, 0)`) and returned `file_size=0`, `bytes_returned=0`, `initial_history_skipped=false`, `source_missing=true`. This establishes that the configured reader still cannot see the root-view alert file. The cursor preflight returned `BLOCKED`; no cursor apply or production row write occurred.
- The source remains behind the missing-file sentinel. Exposing the existing file could read historical records from byte zero. Do not start the mount or alter the checkpoint until that history-skip scope and a fresh genuine event are approved. Downstream alert-backed UI checks remain **NOT RUN**.

## Production runtime recovery — 2026-12-24 08:28 UTC

- The production UI/API had no listeners. The guarded project startup restored `127.0.0.1:5173/8000`; API health/UI return 200 and OpenAPI returns 78 paths. Process-only settings disabled the VM job worker, inventory sync, Wazuh Collector and metrics sampler; no migration ran.
- A read-only DB check confirmed `cyberlab/public`, `cyberlab_app`, loopback, revision `20261221_03`, zero Wazuh alerts, linked incidents and linked notifications. Checkpoint is `sftp-v3:source-not-created`, offset/file-size 0, `degraded/source_unavailable`, last updated 06:30 UTC. A current direct SFTP metadata probe succeeds but reports the alert file absent in the restricted view; the current Collector process is disabled, so the checkpoint error is stale. No production row or cursor was written.
- Read-only Wazuh Manager API reports two active agents. The Collector remains disabled in this backend process until the source visibility and historical cursor scope are resolved and approved.

## Guarded production cursor baseline and genuine FIM ingestion — 2026-12-24 15:26 UTC

- **PASS — read-only source mount:** owner-provided `systemctl`/`findmnt` output reports the alert bind mount active, `ro`, and disabled for automatic activation. The source is the Manager's real `/var/ossec/logs/alerts` directory; no alert file was deleted or rewritten.
- **PASS — guarded EOF baseline:** production cursor preflight was ready for the exact `cyberlab/public` database and `cyberlab_app` runtime. The explicit `--skip-existing-history --apply` invocation skipped 18,889,025 existing bytes. Post-apply verification found `byte_offset=observed_file_size=18889025`, `initial_history_skipped=true`, matching source generation, no gap, and no quarantine. The source grew during setup; the applied offset was verified at the then-current EOF. No historical payload was imported.
- **PASS — one genuine FIM event reached PostgreSQL:** the previously owner-approved benign marker `cyberlab-benign-fim-20261224T092335675Z.txt` was found in persisted Wazuh fields for alert IDs **145** (rule 554, level 5) and **146** (rule 550, level 7), agent 001. No alert payload is copied into this report. The marker remains in place to avoid generating a delete event.
- **PASS — current read-only production snapshot:** target `cyberlab/public`, role `cyberlab_app`, server `127.0.0.1`; 305 `security_alerts`, 0 `incidents`, 0 `notifications`, one disabled policy. The Wazuh checkpoint is at offset and observed size 19,178,701, `initial_history_skipped=true`, `gap_detected=false`. This records events collected after the baseline; it is not a count of alerts in the Manager source.
- **PASS — project process health:** production API health and UI root both returned HTTP 200 at loopback ports 8000 and 5173. The guarded Collector helper's PowerShell parser and `-Disable -WhatIf` preflight passed without changing runtime state.
- **BLOCKED — live Manager availability:** current `vmrun list` reports zero running VMs. Host available RAM was 3.35 GiB in one sample, below the active 4 GiB gate. Guest ports 1514/1515/55000 are not reachable. No VM start was attempted; the Collector flag remains enabled and the checkpoint now reports `degraded/source_unavailable` at offset/observed size 19,178,701. No gap or cursor rewind was observed.
- **NOT RUN — downstream owner acceptance:** no enabled auto-incident policy exists, because the current schema's minimum-rule-level policy applies globally and cannot isolate one agent/rule. Production has zero incident and notification rows. Dashboard search/export, incident, notification, audit and CSV evidence were not exercised in an authenticated browser session. Narrator and app-mediated VM lifecycle remain NOT RUN. Do not enable the broad policy or create another FIM event as a substitute for a scoped workflow.
- **Safety:** no production migration, database backup/restore, alert-source mutation, network/firewall change, VM operation or Git history rewrite occurred in this verification. No owner acceptance or milestone acceptance is claimed.

## Wazuh service and cursor recheck — 2026-12-24 15:45 UTC

- **PASS — controlled Collector pause:** the guarded `-Disable` helper passed its read-only `cyberlab/public`, `cyberlab_app`, loopback target guard and restarted only the tracked backend. Result: Collector flag `false`, backend health `ok`, frontend not restarted, no secret printed.
- **PASS — Manager API:** CA-verified Manager API at 4.14.11 reports two active agents. The dedicated Wazuh guest is running; the host application UI/API still return HTTP 200 on loopback.
- **PASS — database preservation:** read-only runtime-role verification confirms `cyberlab/public`, 305 security alerts, 0 incidents and 0 notifications. The previously applied cursor remains at offset/observed size 19,178,701, with `initial_history_skipped=true`, `gap_detected=false`, and a stored source-generation digest.
- **BLOCKED — current source visibility:** after the guest reboot the approved SFTP bind-mount unit is disabled and inactive, and the SFTP target is not mounted. The checkpoint's `source_unavailable` status is therefore current. No source bytes, cursor, application data, policy, or Wazuh service were modified. Interactive owner sudo is needed to start the exact `bind,ro` mount; the Collector is paused until then.
- **Cursor handling:** the EOF baseline was already applied and verified at 15:26 UTC. Do not run `--apply` again or rebaseline a populated production database. After the read-only mount is restored, compare the existing cursor generation/offset against SFTP metadata; the bootstrap tool's empty-database initialization guard must not be bypassed.
- **NOT RUN — authenticated UI/downstream policy effects:** no authenticated production browser session was used. The current minimum-level policy is global and cannot target only this test event; it remains disabled. Incident/notification behavior was not exercised or fabricated. M07–M14 remains **NOT READY**.

## Wazuh guest recovery recheck — 2026-12-24 15:55 UTC

- **PASS — exact guest recovery:** a read-only VMware inventory found no running guests after the host-only SSH timeout. The verified `CyberLab-Wazuh` VMX was started; no other VM was operated. Pinned SSH now succeeds, `wazuh-manager` is active, and the CA-verified API reports two active agents at 4.14.11.
- **PASS — Collector pause and production preservation:** `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`, production health is OK, and the cursor timestamp has remained unchanged since the guarded pause. Read-only state remains 305 alerts, zero incidents/notifications and offset/observed EOF 19,178,701 with history skipped and no gap.
- **BLOCKED — source mount:** guest read-only status shows the approved mount unit `inactive`, `disabled`, and not mounted. No SFTP source data was read. The already-approved interactive sudo action is documented in `OWNER-UAT.md`; no cursor `--apply` or other production write was attempted.

## Existing cursor verification and guarded Collector resume — 2026-12-24 16:05 UTC

- **PASS — owner-approved read-only mount:** owner output confirms the exact existing bind mount is active, remains disabled at boot, and is `ro`. No manager source file was changed.
- **PASS — current cursor/source match:** with the Collector paused, a read-only PostgreSQL target guard and pinned SFTP read confirmed the existing source generation, exact cursor start offset, no gap, and `initial_history_skipped=true`. Existing cursor offset was 19,178,701; no new baseline or `--apply` was performed.
- **PASS — guarded Collector resume:** the production helper passed its database guard and health check, restored the Collector flag to true, and restarted only the tracked backend. Ingestion advanced from the existing baseline through 39,992 post-baseline bytes; total production alerts increased from 305 to 347. The checkpoint is `healthy`, `gap_detected=false`, offset 19,218,693, source size 19,222,528. Incidents and notifications remain 0; enabled policies remain 0.
- **BLOCKED — incomplete tail:** the 3,835-byte remainder has no newline and fails a complete-single-JSON-object check. No alert body was emitted, no source file was changed, and the cursor was not advanced across this tail. The Collector remains at the last complete record until source bytes complete or an approved recovery decision is made.
- The already-persisted approved genuine FIM alerts remain available for Dashboard and CSV review. No second marker was created while the source tail is incomplete.
- **NOT RUN — authenticated Browser UAT, Narrator, lifecycle, scoped incident/notification:** production browser is still unauthenticated in this session. Existing policy is disabled because its rule-level scope is global and cannot limit effects to the test alert. No incident/notification was fabricated. M07–M14 remains **NOT READY**.

## Live browser and Agent revalidation — 2026-12-24 16:18 UTC

- **PASS — source mount and cursor:** owner output confirms the existing SFTP bind mount is active and `ro`; its unit remains disabled at boot. A fresh read-only check against `cyberlab/public` as `cyberlab_app` confirms the original source generation and cursor remain aligned with no gap, `initial_history_skipped=true`, and offset 19,218,693. The source size is 19,222,528: its 3,835-byte tail has no newline and is not a complete JSON object. No source bytes or cursor were changed.
- **PASS — existing real FIM evidence in production UI:** normal Admin login reached the production UI. The previously recorded real FIM events remain visible in production; identifiers, raw payload and machine path are omitted from this report. Dashboard shows 347 persisted alerts.
- **PASS — CSV endpoint and audit:** the Reports page exported Security alerts with `severity=medium`. The successful export audit row records two rows and the severity filter. The browser did not confirm a saved local CSV file; file arrival is therefore **NOT VERIFIED**.
- **PASS — live empty downstream state:** Notifications shows 0 unread and “No notifications yet”; Incidents shows 0. This matches the disabled policy and must not be reported as a successful incident/notification workflow.
- **PASS — session exit:** Admin sign-in and sign-out completed; the browser returned to `/login`.
- **BLOCKED — Windows Agent heartbeat:** the CA-verified Manager API reports registered Windows Agent `disconnected`, last keepalive 2026-12-24 15:49:46 UTC. Windows `WazuhSvc` is Running/Automatic and the host has a TCP/1514 connection, but neither fact proves a current Wazuh heartbeat. The ordinary host process cannot read protected `wazuh-agent.state` or `ossec.log` (`UnauthorizedAccessException`). The owner subsequently ran the read-only elevated diagnostic; its findings are recorded below. No service or config change was made.
- **NOT RUN — a new FIM event after cursor resume:** no additional marker was created while agent connectivity is unresolved and the source tail remains incomplete. No policy was enabled. No incident or notification was fabricated; M07–M14 remains **NOT READY**.
- **Safety:** there was no production migration, cursor rebaseline, source-file edit, policy change, new marker, Wazuh package change, network change, or VM operation in this check. Browser activity produced the expected login and report-export audit rows.

## Owner-run Windows Agent diagnostic — 2026-12-24 16:27 UTC

- **PASS — privileged read-only diagnostic completed:** the owner ran the existing elevated diagnostic wrapper. Its redacted output is stored only in ignored `logs/uat/wazuh-agent-diagnostic-latest.txt`; no key material or credentials were exposed.
- **BLOCKED — Agent reconnect:** redacted Windows Agent logs show TCP/1514 connection timeouts, then repeated enrollment rejection `Duplicate IP` for the host-only address, followed by a server-reply warning. This is consistent with the Manager API/UI showing the Windows Agent disconnected, but does not identify which Manager record conflicts. Manager API continues to report 4.14.11; a package-version mismatch is not indicated.
- Windows `WazuhSvc` remains Running/Automatic. No service restart, agent-key removal, re-enrollment, Manager record deletion, or configuration change was made.
- **BLOCKED — unattended Manager check:** the pinned-SSH read-only attempt with `sudo -n` returned “a password is required.” No privileged command ran; no password was sent or stored.
- **OWNER ACTION — Manager-side read-only inventory:** run `agent_control -l` and a short filtered Manager log tail through the existing pinned SSH connection with interactive sudo. This should identify whether another Manager record owns the conflicting IP. Do not delete/re-enroll any record until the output is reviewed.
- A new FIM event remains **NOT RUN** while the registered Agent is disconnected and the source tail remains incomplete.

## Manager inventory and Agent diagnostic correction — 2026-12-24 16:43 UTC

- **PASS — read-only Manager inventory:** the owner used pinned SSH and interactive sudo. Manager listed only the local Manager and one disconnected Windows Agent. Filtered Manager logs repeatedly report the host-only IP as duplicate and explicitly say the existing Windows Agent registration will not be removed because forced replacement is disabled. This identifies the extant registration implicated by the retry; no separate duplicate agent was listed.
- **Safety:** project Manager configuration intentionally disables automatic replacement. Wazuh 4.14 documents that re-enrollment of an existing endpoint needs an existing registration removal or eligible force replacement. Neither was attempted. No agent record, `client.keys`, service, Manager config, firewall, source file, cursor, policy, database row or VM state changed.
- **PASS — local diagnostic regression:** fixed `scripts/diagnose-wazuh-windows-agent.ps1` to serialize non-secret summary fields as stable plain `key=value` output when invoked by the elevated wrapper. This corrects the wrapper artifact's PowerShell `Format-*Data` records. Focused regression passed. The ignored diagnostic artifact currently on disk was generated before the fix and is stale for current service/config state.
- **BLOCKED — Windows Agent heartbeat:** API and Manager inventory continue to report the Windows Agent disconnected. Refresh the owner-run elevated diagnostic using the corrected serializer before considering a bounded recovery; do not switch on force, remove the existing record, or clear/replace the client key as an unattended fix.
- **Recovery guard review:** the existing installer recovery helper accepts only an empty `client.keys` file. The latest previously captured non-secret metadata reported a non-empty file (106 bytes), so rerunning the partial-install installer recovery is expected to fail closed and must not be used as a reconnect attempt. It is not a repair path for an already-enrolled Agent.
- **PASS — chuẩn bị diagnostic an toàn:** thêm helper chỉ đọc đối chiếu key Windows/Manager bằng HMAC challenge mới qua SSH pin host key nghiêm ngặt. Regression an toàn PowerShell và parse Python lồng đều PASS. Helper chỉ trả trạng thái khớp; chưa chạy với Agent live. Không thay key, service hay registration Manager.
- The existing alert chain evidence remains unchanged: 347 persisted production alerts; genuine FIM evidence is visible in the Admin UI; filtered CSV response and audit passed, while local-file save is unverified. Notifications and Incidents are empty with policy disabled. The cursor remains at the last complete record with a 3,835-byte non-JSON/incomplete tail. No new FIM marker was created.

## Production cursor and source-tail recheck — 2026-12-24 17:00 UTC

- **PASS — read-only database guard:** target is `cyberlab/public`, runtime role `cyberlab_app`, PostgreSQL loopback. Counts are 347 alerts, 0 incidents, 0 notifications, and 0 enabled policies.
- **PASS — checkpoint consistency:** source generation matches; offset 19,218,693; observed source size 19,222,528; status healthy; no gap; `initial_history_skipped=true`; pending bytes 0.
- **BLOCKED — incomplete source tail:** the read-only source probe returned 3,835 bytes beyond the cursor, zero complete JSON records and a non-JSON trailing fragment. Source and cursor were not changed. No new event was created; do not skip the fragment.

## Bàn giao chẩn đoán Windows Agent — 2026-12-24

- Chủ dự án báo wrapper elevated đã chạy xong và lưu artifact bị Git ignore. Bản artifact trong workspace vẫn bắt đầu bằng các bản ghi PowerShell `Format*Data`, không có phần tóm tắt service/config có cấu trúc đã sửa; vì vậy không thể xem các trường service/config là bằng chứng hiện tại. Phần log đã lọc lặp lại timeout TCP/1514 và lỗi enrollment trùng IP.
- Helper HMAC chỉ đọc đã sửa chỉ trả `KEY_MATCH=PASS/FAIL/BLOCKED`, không hiển thị key local/Manager, nonce hoặc HMAC. Kiểm tra cú pháp Python lồng và kiểm thử an toàn PowerShell đều PASS. Chưa chạy helper với Agent thật; chưa so sánh, xóa, thay key hay enrollment lại.
- Bước tiếp theo: chạy diagnostic đã sửa và helper đối chiếu key trong PowerShell Run as Administrator, dùng SSH identity đã pin và nhập sudo Ubuntu tương tác. Thao tác này không đổi config, service, bản ghi Manager, firewall, source, cursor hoặc database.
- **Sửa lỗi helper:** lần chạy read-only đầu gặp lỗi cú pháp do lồng `exec` trong chuỗi lệnh PowerShell/OpenSSH. Đã thay bằng Python one-liner và kiểm tra đúng dạng lệnh SSH trên `/etc/hostname` công khai; kết quả `KEY_MATCH=FAIL` như dự kiến cho dummy ID. Kiểm thử parser/safety PowerShell tiếp tục PASS. Thử nghiệm này không đọc `client.keys` hay thay đổi Manager; đối chiếu Agent thật vẫn chưa chạy.

## Kiểm tra tiếp nối — 2026-12-24 17:24 UTC

- **PASS — diagnostic Agent mới:** wrapper elevated ghi ra `AgentServiceStatus=Running`, `StateFilePresent=True`, `ClientKeysLength=106`, `AgentVersion=4.14.11`, `ConfigRead=PASS`, `XmlParse=PASS`, `ApprovedScopeMatch=PASS`. Không đọc/in nội dung key; không restart hoặc đổi cấu hình.
- Lệnh HMAC lần đầu chưa hoàn thành vì quoting Python qua OpenSSH; lỗi đã sửa và kiểm tra lệnh không dùng key thật. Chưa có `KEY_MATCH` live; Agent vẫn chưa được xem là kết nối cho đến khi Manager xác nhận.
- **PASS — UAT cô lập được khởi động:** guard chỉ đọc xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, runtime không-superuser; Collector/jobs/metrics tắt. UI/API `127.0.0.1:5177/8014` trả HTTP 200 và listener chỉ bind loopback.
- **BLOCKED — giao diện UAT:** Computer Use không kích hoạt được cửa sổ Chrome (`failed to activate captured window`) sau lần thử lại theo hướng dẫn; không điều hướng, đăng nhập hoặc bấm nút. Browser assertions/Narrator chưa được thực hiện trong lượt này.
- **PASS — production read-only recheck:** Wazuh API vẫn có 2 agent và Windows Agent disconnected; PostgreSQL giữ 347 alerts, 0 incident/notification/policy bật. Cursor vẫn khỏe/no-gap, history skipped, offset `19218693`, source size `19222528`; 3,835 byte đuôi chưa thành JSON hoàn chỉnh. Không sửa source/cursor/database và không tạo FIM marker.

## Recheck hạ tầng guest và transport — 2026-12-24 17:31 UTC

- **PASS — guest hiện hành:** chỉ VM `CyberLab-Wazuh` đang chạy; strict host-key-pinned SSH thành công. Guest là Ubuntu Server 24.04.5, 2 vCPU, đĩa 60 GiB, root LV 55 GiB với khoảng 46.5 GB còn trống; Wazuh Manager active. Dung lượng vượt yêu cầu tối thiểu 20 GB cho `/var/ossec`.
- **PASS — topology quan sát được:** `ens193` là host-only, `ens161` là NAT và default route đi qua NAT. Manager 1514 và API 55000 bind host-only; enrollment 1515 và SSH 22 bind mọi địa chỉ guest. Host-only TCP probes 22/1514/1515/55000 đều thành công. Full egress isolation không được xác nhận vì default route NAT còn hoạt động. Lệnh `sudo -n ufw status` cần sudo tương tác; firewall hiện tại chưa được recheck trong lượt này, còn output owner trước đó là evidence có ngày.
- Windows có một TCP session từ tiến trình `wazuh-agent` tới Manager/1514, nhưng API vẫn báo Agent `disconnected`; socket tồn tại không thay thế heartbeat Wazuh đã xác thực. Đối chiếu client key chỉ đọc vẫn đang chờ.
- Không khởi động/dừng VM, không đổi firewall/network, không ghi DB/cursor/source; không đo RAM theo chỉ đạo owner.

## Đối chiếu session TCP Agent — 2026-12-24 17:33 UTC

- Bảng socket chỉ đọc ở host và guest xác nhận cùng TCP/1514 session đã established thuộc process Windows `wazuh-agent`. Wazuh Manager API vẫn báo endpoint disconnected; kết nối TCP chưa chứng minh Agent đã xác thực hoặc có heartbeat. Không đọc Manager logs/key, không đổi service hay config. Tiếp tục đối chiếu HMAC trước khi chọn recovery.

## HMAC verifier transport correction — 2026-12-24 17:37 UTC

- **PASS — helper regression:** the embedded Manager-side Python verifier is now UTF-8/base64 transported so PowerShell/OpenSSH cannot reinterpret its multiline source. `test_verify_wazuh_agent_key_match.ps1` and `test_wazuh_windows_agent_diagnostic.ps1` passed; `git diff --check` passed.
- **PASS — safe SSH quoting control:** the same base64/`python3 -c` envelope was exercised over strict pinned SSH with a harmless fixed-output payload (`BASE64_SHELL_QUOTING_PASS`). It did not read `client.keys` or invoke sudo.
- **BLOCKED — live key match and heartbeat:** the previous owner invocation returned a Python syntax error before completing the Manager comparison. The corrected helper has not yet been run against Agent ID 001. Manager API still reports the Agent disconnected; no key, registration, service, Manager config, production database, cursor, policy, firewall or VM state was changed.

## Live Agent and isolated UAT recheck — 2026-12-24 17:45 UTC

- **PASS — read-only current state:** CA-verified Wazuh API still reports Agent 001 disconnected; host TCP probes to Manager ports 1514 and 1515 pass. Production PostgreSQL remains `cyberlab/public`, runtime `cyberlab_app`, 347 alerts, no incidents/notifications/enabled policies. Cursor is still no-gap/history-skipped at offset 19,218,693 with source size 19,222,528; the 3,835-byte tail is not a complete JSON object. No write occurred.
- **PASS — UAT isolation guard:** independent read-only checks confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic revision `20261221_03`, loopback database host, non-superuser runtime role, and distinct runtime/migration roles. The runtime role's denial when asked to read `alembic_version` is expected least privilege; migration metadata was then checked read-only with the separate migration role.
- **PASS — diagnostic improvement:** the elevated Windows diagnostic now reports only an allowlisted `AgentStateStatus` value (`connected`, `disconnected`, `pending`, `UNKNOWN`, `NOT_PRESENT`, or `READ_FAILED`). Parser regression cases cover valid, missing, duplicate and unsupported status records. The current Codex process is not elevated, so it could not read the protected state file; the owner must rerun the diagnostic to obtain this field.
- **NOT RUN — authenticated UAT:** login page keyboard order, required-field validation and 390px layout passed; no credentials were entered, and protected-route assertions remain unrun.

## NUL-tail diagnosis, parser correction and production verification — 2026-12-24 17:55–18:10 UTC

- **PASS — guarded read-only source diagnosis:** production target remained `cyberlab/public`, runtime `cyberlab_app`, loopback; cursor remained healthy/no-gap with history skipped at byte `19,218,693`, observed file size `19,222,528`, and no pending bytes. Two pinned SFTP reads two seconds apart returned the same 3,835-byte tail and unchanged file size.
- **PASS — byte classification:** all 3,835 bytes are NUL (`0x00`), with zero newline bytes; the tail hash is `4ae14eb90b51a09ae7287089b16f39dd2aca6b1786e693690f174c787fd37b15`. It fails JSON parsing at byte 0. No source bytes, DB rows, cursor, policy or service were changed by the diagnosis.
- **PASS — parser correction and isolated PostgreSQL regressions:** a raw-NUL unterminated tail is metadata-quarantined with byte range and SHA-256, then advanced; an ordinary unterminated JSON record remains pending. `pytest tests/test_wazuh_parser.py tests/test_m07_security_postgres.py -q`: 71 passed, one Starlette deprecation warning. Ruff, Mypy and `git diff --check` passed.
- **PASS — guarded production deployment:** `scripts/enable-production-wazuh-collector.ps1 -Enable` passed the exact `cyberlab/public` / `cyberlab_app` / loopback guard, restarted only the tracked production backend, left the frontend untouched, and returned `BACKEND_HEALTH=ok`, `COLLECTOR_FLAG=true`.
- **PASS — live quarantine and cursor integrity:** a read-only transaction confirmed the cursor is healthy/no-gap at offset and observed size `19,222,528`, history skipped, and zero pending bytes. Exactly one `nul_byte_in_record` quarantine row covers `19,218,693–19,222,528` with the verified SHA-256. A fresh pinned SFTP read of the original range still returned the same 3,835 NUL bytes/hash and file size; `alerts.json` was not edited. Production counts remain 347 alerts, 0 incidents, 0 notifications, and 0 enabled policies.
- **PASS — anonymous UAT boundary:** production health and UAT health/UI returned HTTP 200; unauthenticated UAT `GET /api/v1/users?page=1&page_size=20` returned HTTP 401. No credentials or data were submitted.
- **BLOCKED — genuine new event:** the CA-verified Manager API still reports Windows Agent 001 disconnected. No new FIM event, incident or notification was created. Preserve the Manager source file; do not count parser tests or quarantining invalid bytes as live event acceptance.
- **NOT RUN in this refresh:** previously recorded isolated Admin/Analyst/Operator/Viewer, safeguards, CSV, notification-empty-state, simulation and responsive assertions were not repeated and remain dated PASS. Remaining gates are the new genuine event-backed production UI/CSV chain, local file-save confirmation for the production export, Narrator speech and app-mediated VM lifecycle. M07–M14 remains **NOT READY**.

## Current read-only continuation — 2026-12-24 18:19 UTC

- **PASS:** production and isolated UAT health/UI GETs returned HTTP 200. The isolated target remains `cyberlab_test` on loopback at 5177/8014; no credentials or writes were used.
- **PASS:** `vmrun list` already showed `CyberLab-Wazuh` running. No VM start/stop was issued. The single host RAM sample was 6.25 GiB available; no stability conclusion was drawn.
- **PASS:** strict pinned SSH read-only output shows Wazuh Manager active, alerts bind view `ro`, and about 44 GiB free on the guest root volume. Guest has host-only and NAT interfaces; default route remains NAT, so full egress isolation is not claimed. The mount unit query returned inactive although `findmnt` confirms a read-only mount.
- **PASS:** `read-live-wazuh-cursor.py` performed a read-only transaction against `cyberlab/public` as `cyberlab_app`: 347 alerts, 0 incidents, 0 notifications, 0 enabled policies. Cursor is healthy/no-gap at offset and observed size 19,222,528, `initial_history_skipped=true`, pending bytes 0; SFTP returned zero bytes at the matching EOF.
- **PASS:** read-only Manager API reports 2 agents; Agent 001 `cyberlab-windows-host` remains disconnected (last seen 2026-12-24 15:49:46 UTC). The established TCP socket is not treated as an authenticated heartbeat.
- **PASS:** targeted local tests `scripts/tests/test_verify_wazuh_agent_key_match.ps1` and `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1` passed; `git diff --check` passed. No live key match was produced. This process is not elevated, and no key/registration mutation was attempted.
- **BLOCKED:** a fresh Chrome window could not be activated after one refreshed-handle retry. No Browser UAT action was performed. Existing dated isolated UAT evidence was not repeated.
- **NOT RUN:** a second production FIM marker, incident/notification activation, local file-save confirmation, Narrator speech and app-mediated VM lifecycle. The prior one-event authorization is not reused for another marker. Overall remains **NOT READY**.

## Xác nhận nguyên nhân theo thời điểm policy — 2026-12-24 18:31 UTC

- **PASS — audit có guard, chỉ đọc:** đích production `cyberlab/public`, role `cyberlab_app`, loopback. Policy 1 có ngưỡng 5, `auto_incident=true` và hiện đang tắt. Audit ghi nhận policy được tạo lúc 2026-12-23 17:23:52 UTC và trường `enabled` được cập nhật lúc 17:28:15 UTC; không có audit policy nào muộn hơn.
- **PASS — thời điểm alert thật:** alert endpoint thật bản ghi 145 (Wazuh rule 554, level 5, medium) có thời điểm sự kiện nguồn 2026-12-24 09:23:34.963 UTC và thời điểm tiếp nhận 09:23:37.103759 UTC. Alert không liên kết với incident tự động.
- **Đính chính:** policy ngưỡng toàn cục đã tắt từ trước khi alert này đến. Vì vậy trạng thái hiện tại 0 incident/0 notification là phù hợp với policy đã ghi nhận và không chứng minh lỗi tạo incident tự động. Các ghi chú trước có thể được hiểu là “policy bị tắt sau alert này” được thay bằng bằng chứng timestamp từ database.
- API Manager chỉ đọc vẫn báo Windows Agent 001 mất kết nối; cursor vẫn khỏe mạnh tại EOF 19,222,528, không có byte chờ hoặc byte mới. Không thay đổi policy, incident, notification, alert, cursor hay dữ liệu nguồn.
- Muốn hoàn tất bằng chứng incident/notification tự động cần endpoint kết nối lại và một lượt event/policy mới được owner phê duyệt, hoặc triển khai policy giới hạn phạm vi theo phê duyệt riêng. Phê duyệt một sự kiện trước đó đã dùng; không tạo marker thứ hai hoặc bật policy toàn cục.

## Chẩn đoán truyền tải Agent mới nhất — chỉ đọc

- **PASS:** Windows `WazuhSvc` đang chạy ở chế độ Automatic; cấu hình đọc được, XML hợp lệ và phạm vi FIM đúng. Log mới nhất ghi nhận enrollment bị từ chối do IP trùng và Agent không kết nối được server.
- **FAIL:** từ adapter host-only, TCP/1515 tới Manager kết nối được nhưng TCP/1514 thất bại.
- **BLOCKED:** SSH guest với identity pin thấy Wazuh Manager service active, process `wazuh-remoted` còn tồn tại và socket 1514 đang listen; probe TCP loopback tới 1514 thất bại. `sudo -n /var/ossec/bin/wazuh-control status` cần mật khẩu sudo. Chưa có bằng chứng đủ để xác định listener, firewall hay registration là nguyên nhân gốc.
- Không restart Manager/Agent, không thay registration, firewall, mạng, key hoặc cấu hình. Bước tiếp theo cần kiểm tra có sudo trên guest và PowerShell Administrator; sau đó xác minh Agent 001 connected trước khi xem xét event mới.

## Khả năng Browser UAT tự động

- **PASS — kiểm tra cấu hình frontend:** `frontend/package.json` khai báo `node --test` cho bộ test thành phần; không khai báo Playwright/Cypress/Selenium, cũng không có package browser runner trong `node_modules`.
- **NOT RUN:** không có browser E2E assertions mới trong lượt này. CUA Chrome activation đã thất bại ở lượt trước; không cài dependency mới. Vite UAT/API vẫn listen trên `127.0.0.1:5177` / `127.0.0.1:8014`, nhưng HTTP availability không thay thế browser acceptance.
- Cần browser session/runner hoạt động để hoàn thành các assertion còn thiếu; các dated UAT PASS trước đó không bị thay đổi.

## Revalidation Wazuh transport và production cursor — 2026-12-25 02:29 UTC

- **PASS — exact VM start:** owner-run `start-wazuh-manager-vm.ps1` returned `STARTED` for `CyberLab-Wazuh`; memory samples were 5.30/5.27/5.28 GiB and VMware Auth Service was running. No other VM was reported running.
- **PASS — pinned SSH and service presence:** strict pinned SSH returned `wazuh-manager=active`, `wazuh-remoted` process present, and host-only listeners for SSH/1514/1515/55000. The unprivileged Manager journal shows startup messages; the root-owned `/var/ossec/logs/ossec.log` is unreadable to the SSH user.
- **FAIL — Agent transport:** Manager API reports Agent 001 `cyberlab-windows-host` disconnected, last seen `2026-12-24T15:49:46Z`. Windows `WazuhSvc` is Running, but its current TCP/1514 socket is `SYN_SENT`. Host-only probes pass on 22/1515/55000 and fail on 1514. The 1514 listener shows `Recv-Q=129`, `Send-Q=128`, with no established session. This proves a current transport/listener problem but does not establish its root cause.
- **Diagnostic evidence:** unprivileged guest `ss` reports 1514 listening on the host-only interface. The guest kernel-wide counters show `ListenOverflows=3318` and `ListenDrops=3318`; these are cumulative host-kernel counters and are not attributed solely to Wazuh. `wazuh-control status` and `/var/ossec/logs/ossec.log` require interactive sudo; `sudo -n` correctly failed closed. A bounded owner-run read-only root diagnostic is pending. No Manager/Agent restart, firewall/configuration change, registration/key change, or VM operation beyond the approved start was performed.
- **PASS — production DB/cursor read-only:** target is `cyberlab/public`, runtime `cyberlab_app`, loopback. Counts remain 347 alerts / 0 incidents / 0 notifications / 0 enabled policies. The checkpoint is healthy, generation-matched, history-skipped and at EOF `19,222,528`; direct pinned SFTP read returned zero new bytes. No source, cursor, policy or database write occurred.
- **PASS — isolated UAT availability:** current `127.0.0.1:8014/api/v1/health` and `/openapi.json` returned HTTP 200; `127.0.0.1:5177/` returned HTTP 200. The UAT database guard and Admin Dashboard/Notification/CSV assertions remain dated PASS evidence; no UAT assertion was repeated in this check.
- **Still open:** root-cause and safe recovery of Manager 1514/Agent transport; a new genuine FIM event and its downstream production Dashboard/Notification/Incident/Audit/CSV chain; actual Narrator listening; a separately selected and approved safe VM/action for app-mediated lifecycle; final owner acceptance. M03–M06 remain accepted, M15 remains unopened, and M07–M14 is not owner-accepted.

### Bounded queue follow-up — 2026-12-25 02:33–02:36 UTC

- Two guest-only read samples ten seconds apart showed the 1514 accept queue unchanged at `129/128` while cumulative `ListenOverflows/ListenDrops` rose from `3365/3365` to `3367/3367`. A later sample at 02:36 UTC was `3383/3383`; the Windows Agent process remained `SYN_SENT` to 1514 while `WazuhSvc=Running`.
- The kernel counters are global/cumulative, so they do not by themselves attribute every overflow to Wazuh. The stable full Wazuh listener queue and the Agent's pending socket are correlated current evidence. Root-only Wazuh status and `ossec.log` are still needed before choosing any repair. No service, firewall, registration, key, policy, database, source file or VM state was changed by these probes.

### Functional acceptance recheck — 2026-12-25 02:51 UTC

- **PASS — read-only guest service check:** strict pinned SSH reports `wazuh-manager=active`; process `wazuh-remoted` is present. Guest TCP/1514 remains listening on the host-only Manager address with `Recv-Q=129` and `Send-Q=128`.
- **FAIL — host-to-Manager transport:** Windows `WazuhSvc=Running`, but a fresh host TCP probe to Manager port 1514 returned false. This is a current transport failure; it does not by itself identify whether the full accept queue, Manager internals, or another cause is primary.
- No sudo was used. No Manager/Agent restart, Wazuh config or firewall change, enrollment/key change, marker creation, policy/cursor/database write, or VM operation occurred.
- **Acceptance consequence:** do not run the next genuine FIM marker while the Agent transport is unavailable. The last API heartbeat remains the prior recorded disconnected state; this probe did not query Manager API. Live event-backed downstream acceptance, Narrator speech and app-mediated VM lifecycle remain open.

### Guest availability and production cursor recheck — 2026-12-25 04:10 UTC

- **PASS — production target and cursor, read-only:** target is still `cyberlab/public` as `cyberlab_app` on loopback. Counts remain 347 alerts, 0 incidents, 0 notifications and 0 enabled policies. Cursor is healthy/no-gap, history-skipped and aligned at EOF `19,222,528`, with zero pending bytes.
- **BLOCKED — source/guest:** `vmrun list` reports zero running VMs and pinned SSH timed out. The bounded exact-VM start helper stopped before RAM sampling or `vmrun start` with `Administrator_required`; this process was not elevated. No VM power state changed.
- The source adapter returned `WazuhSourceError` while the guest was unavailable. No new event was imported, and no database, cursor, policy or source-file write occurred. Further Wazuh diagnosis requires an elevated host session to run the already-approved start helper.

### Kiểm tra guarded guest-start do owner chạy — 2026-12-25 04:14 UTC

- **BLOCKED — khởi động guest:** owner chạy `D:\CyberLab\logs\uat\start-wazuh-manager-vm.ps1` từ PowerShell Administrator. Script báo `Available RAM fell below the 4 GiB guest-start gate` và thoát trước `vmrun start`; output không có từng mẫu RAM.
- Không đổi power state VM, Manager, Agent, database, cursor, Collector, policy, alert source, firewall hoặc network. Không chạy vòng polling RAM lặp lại.
- Bằng chứng Browser UAT cô lập đã có vẫn giữ nguyên theo ngày kiểm tra; kết quả này không thêm bằng chứng event production hay downstream.

### Xác minh chỉ đọc sau khi guest sẵn sàng — 2026-12-25 04:25 UTC

- **PASS — guest và Wazuh:** VMware báo đúng `CyberLab-Wazuh` đang chạy; strict pinned SSH xác nhận Ubuntu 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM/3.1 GiB available, root volume 54 GiB/44 GiB available. Manager 4.14.11-1 active. Codex không start/stop VM.
- **FAIL — transport:** Wazuh API list báo Windows Agent disconnected (last seen `2026-12-24T15:49:46Z`); listener TCP/1514 queue vẫn `129/128`. Manager journal chỉ cho thấy lần startup, không đủ xác định root cause. Không restart hoặc đổi cấu hình.
- **BLOCKED — full egress isolation:** guest có NAT và host-only; default route vẫn qua NAT. Không đổi route/firewall.
- **PASS — production read-only:** DB guard là `cyberlab/public`/`cyberlab_app`; 347 alerts, 0 incidents, 0 notifications, 0 policy bật. Cursor no-gap/healthy tại EOF `19,222,528`; SFTP đọc 0 byte mới. Không import hoặc ghi.
- **PASS — runtime:** production API/UI `8000/5173` và isolated UAT API/UI `8014/5177` trả 200. UAT target là `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; Collector/workers tắt. Production Collector/job/metrics/inventory workers cũng tắt trong tiến trình vừa khởi động.
- Event thật mới, downstream production, Narrator, VM lifecycle qua ứng dụng và owner acceptance vẫn chưa hoàn tất.

### Owner-run Manager và Agent diagnostic — 2026-12-25 04:31 UTC

- **PASS — Manager process evidence:** lệnh chỉ đọc có sudo xác nhận Manager và các daemon cần cho standalone collection (modules, monitor, logcollector, remoted, syscheckd, analysisd, execd, db, authd, API) đang chạy. Journal `warning..alert` không có dòng mới.
- **FAIL — TCP/1514:** listener host-only vẫn có `Recv-Q=129`, `Send-Q=128`; Agent chưa có heartbeat. TCP/1515 tiếp tục lắng nghe và authd ghi các lần từ chối `Duplicate IP` cho bản ghi Agent 001; log nói force replacement đang tắt và bản ghi cũ không bị xóa.
- **PASS — Agent identity/scope:** artifact chẩn đoán elevated trên Windows báo service Running, state `disconnected`, XML parse và approved FIM scope đều PASS. HMAC identity match `PASS` đã được owner xác nhận trước đó. Windows log mới nhất đồng thời ghi duplicate-IP enrollment và timeout TCP/1514.
- **Root-cause boundary:** bằng chứng xác nhận auto-enrollment đang lặp và bị Manager từ chối vì duplicate IP; nó chưa giải thích vì sao `wazuh-remoted` không rút hàng đợi accept. Không bật force, xóa/tạo lại Agent, đổi client key, tăng queue, restart Manager/Agent hay đổi firewall. Cần một snapshot read-only của process/thread/socket và cấu hình remote allowlist trước khi chọn sửa chữa.
- **Không có live write:** không có thao tác trên production PostgreSQL, cursor, Collector, policy, nguồn alert, network, firewall hoặc VM; chưa tạo event mới. Chuỗi event-backed production và các UAT còn mở vẫn **NOT READY**.

### Wazuh reconnect and isolated Browser UAT — 2026-12-25 05:41 UTC

- **PASS — read-only Agent heartbeat:** the pinned Manager API now reports Agent `001` (`cyberlab-windows-host`) `active`, Wazuh 4.14.11, last keepalive `2026-12-25T05:35:55Z`. A root-only read-only guest snapshot shows `wazuh-remoted` active with 27 threads, no restart count, listener queue `0/128`, and one established TCP/1514 session from the host. The previous `129/128` backlog is no longer present. No Manager/Agent service, firewall, enrollment, key, network or VM change was made; the earlier duplicate-IP log remains evidence of rejected retry attempts, not the current heartbeat state.
- **PASS — guarded production read-only check:** the target remains `cyberlab/public`, runtime `cyberlab_app`, loopback. Counts remain 347 alerts, 0 incidents, 0 notifications and 0 enabled policies; cursor remains healthy at the old generation's EOF `19,222,528`, history-skipped and with no pending bytes.
- **BLOCKED — Wazuh source generation changed:** the restricted SFTP source now presents a different generation and a growing file (22,192 bytes/24 records, then 26,768 bytes/29 records). The cursor still refers to the old generation, so the source adapter reports `generation_match=false` and `gap=true`. Metadata-only parsing found rule IDs `502,503,5402,5501,5502,5715`, all level 3, and zero `syscheck` records. No new FIM marker was found in the sampled records. No source history was imported, cursor was advanced, Collector was started, or production row written. Do not skip these records or resume collection until the source-generation transition has a reviewed, fail-closed recovery path.
- **PASS — isolated UAT restored and read in browser:** startup guard verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, non-superuser runtime, and a read-only guard transaction. Backend/UI on `127.0.0.1:8014/5177` were started with Collector, job worker and metrics disabled. Health, OpenAPI, UI root and Vite API proxy returned HTTP 200. Browser Audit showed 85 UAT audit rows and Dashboard loaded persisted UAT state (2,408 UAT alerts, 1 UAT incident, one unread notification). These rows are isolated test data, not production evidence; no UAT form or mutation was submitted.
- **NOT RUN / still open:** event-specific production Dashboard/Notification/Incident/Audit/CSV acceptance, local production CSV save confirmation, actual Narrator speech, and app-mediated real VM lifecycle. No event marker or global policy was enabled in this continuation. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 remains unopened.

### Production loopback runtime restored — 2026-12-25 05:45 UTC

- **PASS — guarded service startup:** `scripts/start.ps1` verified the production database target and least-privilege role, then started the local frontend/API on loopback. Process-only overrides disabled the Wazuh Collector, VM job worker, inventory sync and resource-metrics worker; `backend/.env` was not changed. Health, OpenAPI, frontend root and isolated UAT health remained HTTP 200.
- No migrations, Collector polls, VM jobs, inventory refreshes, metrics writes, or production data changes were triggered by this startup. The app remains normally authenticated and local-only; this does not pass the event-specific production acceptance gates above.
### Collector fail-closed correction and source-generation incident — 2026-12-25 09:13 UTC

- **PASS — host/guest read-only refresh:** CyberLab-Wazuh was already running; no VM power command was issued. The host had about 2.5 GiB available RAM, below the 4 GiB start gate, so no guest was started. Pinned SSH identified Ubuntu Server 24.04.5 LTS, 2 vCPU, 3.8 GiB guest RAM, a 55 GiB root LV with about 46 GiB free, NAT ens161 and host-only ens193; the default route remains NAT. Full egress isolation is therefore BLOCKED. Manager 4.14.11-1 and Agent 001 had a previously verified active/connected state; no Wazuh service, package, firewall, network or identity change was made in this continuation.
- **FAIL — prior Collector behavior:** read-only production evidence after source-generation change showed 8,336 authentic Wazuh alert rows: 7,989 under the new source generation and 347 under the prior generation. The new-generation rows included no syscheck alerts. The previous code detected a generation gap but still parsed and persisted bytes from the new file, so historical records were ingested before the cursor apply could pass its empty-state sentinel. These are genuine source records, not fixtures, but this was an unintended historical import and violates the approved start-at-EOF intent. No row was deleted or rewritten.
- **BLOCKED — cursor recovery:** the checkpoint is marked gap and still holds the prior generation/offset 7,493,750; the observed new file size was 7,500,416 (6,666 bytes beyond that offset). The guarded read-only cursor preflight returned source_or_state_guard_failed because production alerts/checkpoint state is no longer the empty sentinel. No apply, reset, rebaseline, source write or history deletion was attempted. Existing data is preserved. With the persisted gap, the corrected worker refuses to read the source; two database-only snapshots after controlled restart showed alert/checkpoint state stable.
- **PASS — fail-closed code correction:** a generation change now records only checkpoint gap metadata while preserving the previous generation and byte offset. Existing gap checkpoints short-circuit before source I/O, and persistence rejects any batch marked as a gap. The corrective changes are local and uncommitted in backend/app/services/security.py, backend/app/workers/security_collector.py, and backend/tests/test_m07_security_postgres.py.
- **PASS — targeted regression/static checks:** backend virtualenv command python.exe -m pytest -q tests/test_m07_security_postgres.py -k "collector or operator_cursor_baseline" passed 18 tests (22 deselected); database guards restricted writes to isolated cyberlab_test. Ruff on the three changed files and git diff --check passed. No test used production data.
- **PASS — unchanged live downstream state:** at the guarded production snapshots there were 0 incidents, 0 notifications and 0 enabled policies. No new FIM marker/event or policy was created, no schema migration ran, and no Wazuh service, real VM lifecycle, firewall or route was changed.
- **NOT RUN / BLOCKED:** genuine post-cursor FIM-to-PostgreSQL-to-Dashboard/Notification/Incident/Audit/CSV acceptance cannot proceed until the owner-approved cursor recovery conditions are reconciled without deleting existing alert rows. The inspected browser tab at 127.0.0.1:5177/login was the isolated UAT; no authenticated UAT action was performed in this continuation. Narrator speech and app-mediated real VM lifecycle remain NOT RUN. M07–M14 remains NOT READY; M03–M06 remain accepted; M15 remains unopened.
### Collector paused and gap-rebaseline dry-run — 2026-12-25 09:25 UTC

- **PASS — safe pause:** the guarded production helper verified database target cyberlab/public, role cyberlab_app and loopback, set the ignored local Collector flag to false, and controlled-restarted only the tracked backend. Backend health stayed HTTP 200; frontend was not restarted. No schema or data cleanup occurred.
- **PASS — read-only recovery preflight:** the new separate gap-rebaseline mode verified a persisted gap checkpoint, no pending partial line, and two matching metadata-only source reads. It reported 8,336 alert rows and 2 quarantine rows to preserve, with EOF at byte 7,512,427. The earlier dry-run reported EOF 7,505,012, confirming that the source continues to grow; the apply mode must obtain a fresh stable EOF while holding the Collector advisory lock.
- **NOT RUN — apply:** no checkpoint update was authorized or performed. The new apply path would change only the checkpoint generation/offset/health to the freshly verified EOF; it would preserve every current alert and quarantine row. A fresh verified backup and owner approval are still required before applying.
- No new alert was imported after the guard fix; no incident/notification policy or FIM marker was created. Wazuh, VM, route and firewall settings were untouched.
- **PASS — full targeted regression after final code:** all 43 tests in test_m07_security_postgres.py passed against isolated cyberlab_test (one existing Starlette/httpx deprecation warning); Ruff and Mypy passed for the three changed backend modules; git diff --check passed.


### Live state revalidation — 2026-12-25 09:37 UTC

- **PASS — Agent heartbeat:** the CA-verified Wazuh Manager API returned Agent 000 active and Agent 001 `cyberlab-windows-host` active. The API validates the configured 4.14 line. A non-privileged SSH invocation of `agent_control` was denied by filesystem permissions; no sudo or mutation was attempted.
- **PASS — production Collector guard:** the ignored local `CYBERLAB_SECURITY_COLLECTOR_ENABLED` value is false; production API at `127.0.0.1:8000` returns HTTP 200. No Collector source read/ingest loop is running from that backend.
- **PASS — isolated UAT:** API `127.0.0.1:8014` and UI `127.0.0.1:5177` return HTTP 200. A read-only dual-role check verified database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, runtime table access, distinct non-superuser runtime/migration roles, and loopback. The owner is signed in and the UAT Dashboard renders; the visible alert/incident data is isolated UAT data.
- **PASS — production cursor preflight, read-only:** target is `cyberlab/public`; checkpoint remains `gap=true`, history-skipped, no pending line, offset and recorded size 7,493,750. Existing counts are 8,336 alerts and 2 quarantine rows. Latest separate preflight returned READY at EOF 7,540,972 with `apply=false`; source metadata advanced between checks, so apply must redo the two-read stability guard while holding the advisory lock.
- **PASS — backup:** `logs/backups/cyberlab_pre_wazuh_gap_rebaseline_20261225T093729Z.dump` is ignored by Git, custom-format, 1,000,855 bytes, 387 TOC entries; SHA-256 `d9a02df60aa931470d9f1ca19e05f82dab24c15da418afc0d0291ab0c438eea0`.
- **NOT RUN:** checkpoint apply (awaiting explicit owner approval), new genuine FIM event and production event-specific Dashboard/Notification/Incident/Audit/CSV chain, Narrator speech, app-mediated VM lifecycle, and M07–M14 owner acceptance. No production DB write, policy, alert, Wazuh configuration, VM power or network change occurred.


### Production VM inventory read-only snapshot — 2026-12-25 09:45 UTC

- **PASS:** target-guarded, read-only query of `cyberlab/public` found five non-archived VMs and five explicit asset links. Persisted observed-state totals are one running, three stopped and one suspended; all five observations are marked non-stale.
- No VM CLI power operation, job submission, configuration edit or asset-link write occurred. This does not satisfy app-mediated lifecycle acceptance; that remains NOT RUN.

### Live revalidation for active M07–M14 goal — 2026-12-25 11:14 UTC

- **PASS — production DB/runtime, read-only:** guarded target `cyberlab/public`, runtime `cyberlab_app`, PostgreSQL/Alembic head `20261221_03`. Counts: 8,967 alerts, one incident, one notification, zero enabled policies. Production UI/API (`127.0.0.1:5173/8000`) and isolated UAT UI/API (`127.0.0.1:5177/8014`) returned HTTP 200. No DB write or migration ran.
- **PASS — Wazuh source checkpoint and Agent:** Manager API reports `cyberlab-windows-host` active with last keepalive `2026-12-25T11:11:20Z`. Cursor is healthy/no-gap/history-skipped at offset and observed EOF `8,150,949`, with zero pending bytes; pinned SFTP read returned zero bytes after the checkpoint. No marker or alert was created in this revalidation.
- **PASS — guest identity and storage, read-only:** pinned SSH identifies Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, 55 GiB root LV with about 43 GiB free, active Wazuh Manager `4.14.11-1`. Host-only interface `ens193` is distinct from NAT interface `ens161`; NAT still owns the default route. The SFTP alerts bind mount is read-only.
- **PASS — observed inbound boundary:** owner-provided guest-console screenshot shows UFW active, inbound default deny, outbound allow, forwarding disabled, and four ingress rules restricted to the Windows host-only address on TCP 22, 55000, 1514 and 1515. Host probes to these guest services succeeded over host-only and failed against the guest NAT address. **GAP — outbound isolation:** NAT remains the default route and outbound is allowed; full egress isolation is not established. No network/firewall edit was performed.
- **PASS — UAT refresh:** isolated browser at 390×844 had no horizontal overflow. Notification panel opened and Escape closed it with focus returned to the Notifications trigger; unread state remained unchanged. No UAT write was made. **NOT RUN — actual Narrator speech:** no targetable Narrator window/audio capture was available; accessibility-tree evidence is not treated as spoken-output evidence.
- **BLOCKED / NOT RUN — lifecycle:** no exact non-vulnerable VM and action has been selected for an app-mediated live job. One host sample showed 2.58 GiB available, below this goal's requirement of at least 4 GiB stable across three samples before starting a guest. `CyberLab-Wazuh` was already running; no VM was started, stopped or reconfigured.
- **Version boundary:** the deployed 4.14.11 Manager/Agent and its signed-package evidence are retained from prior recorded verification. Official release notes now list 4.14.12 (21 Dec 2026) and 5.0.0 (15 Dec 2026); no upgrade was attempted. Current 5.0 Manager requirements are 8 GB RAM/4 CPU cores, above this guest's 3.8 GiB/2 vCPU. This does not retroactively invalidate the existing 4.14 lab deployment. Exact 4.x end-of-support date remains unestablished from the public release index.
- **No live writes:** no production data, cursor, policy, Wazuh configuration, package, firewall, route, VM power state or asset link was changed. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 is unopened.

### Latest read-only DB/Agent refresh — 2026-12-25 11:23 UTC

- **PASS — production target and cursor:** the reviewed preflight sets the transaction read-only and reports `cyberlab/public`, role `cyberlab_app`, server loopback. Current aggregates are 8,979 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor is healthy/no-gap/history-skipped at byte offset and observed EOF `8,161,940`; pending bytes 0; SFTP returned 0 bytes after the cursor.
- **PASS — Manager API/Agent:** the TLS client using the configured CA returned two agents; Windows Agent 001 is active, Wazuh 4.14.11, last keepalive `2026-12-25T11:23:00Z`. `CONFIG_STATUS=configured_unverified` is the static completeness status returned by `WazuhSettings.from_env()` before a live probe; it does not contradict the successful CA-verified API call.
- **PASS — current guest/host facts:** strict pinned SSH reports Manager package `4.14.11-1` active and the alerts SFTP mount `ro`. Host RAM sample is 2.71 GiB free; the active goal's three-sample 4 GiB gate remains unmet. One VMware VM (`CyberLab-Wazuh`) is running; VirtualBox Kali is stopped. No lifecycle command was issued.
- The 11:23 preflight itself was read-only and created no marker/policy/migration. The already-running background Collector continued normal source processing; its later catch-up and the three persisted PAM/SSH authentication/session alerts are described below. Existing genuine event-chain evidence remains separate from these records.
- **Host capacity for the 5.0 alternative:** the latest host snapshot reports 15.19 GiB visible RAM, 2.71 GiB available, 43% CPU load and D: 111.04 GiB free. Current RAM headroom is below the 8 GiB Manager minimum; do not start a second Wazuh guest in this state. Disk capacity alone is not sufficient evidence of deployability.

### Collector catch-up and safe alert classification — 2026-12-25 11:24 UTC

- **PASS — production Collector observed:** read-only preflight first found two complete source records (2,066 bytes) after cursor EOF `8,164,753`. Five seconds later the read-only check found cursor `8,167,567`, source size equal to the cursor and zero pending bytes; aggregate alert count moved from 8,982 to 8,985. This verifies the already-running production collector advanced its real source checkpoint; no enable/restart command was run.
- **PASS — metadata-only classification:** a transaction guarded to `cyberlab/public`, runtime `cyberlab_app` and loopback inspected only safe columns/operators. The latest 12 alerts are Manager agent `000`, rule IDs `5501`, `5502`, `5715`, and none has a `syscheck` field. This is real status telemetry, not new FIM evidence; no raw payload or file path was selected.
- Existing genuine FIM event-chain evidence remains the prior approved test. No new marker, policy or explicit production write was issued by this recheck; the already-running Collector persisted three genuine PAM/SSH authentication/session alerts while catching up.

### Wazuh/production revalidation and browser access retry — 2026-12-25 11:35 UTC

- **PASS — production guard and cursor:** the read-only helper confirmed `cyberlab/public`, runtime `cyberlab_app`, loopback. Counts were 8,991 alerts / 1 incident / 1 notification / 0 enabled policies. The source cursor was healthy, no-gap and history-skipped at EOF `8,173,112`, with zero pending bytes and zero bytes after EOF. Compared with the 11:24 snapshot, six real source records were persisted while the Collector advanced; this check did not classify them as FIM and made no direct database write.
- **PASS — Agent heartbeat:** the CA-verified Manager API returned Agent 001 `cyberlab-windows-host` active, Wazuh 4.14.11, last seen `2026-12-25T11:34:59Z`.
- **PASS — Manager/listeners:** strict pinned SSH reports `wazuh-manager=active`; TCP/1514 and API/55000 bind to the host-only address. Enrollment TCP/1515 binds to all IPv4 interfaces; owner-provided UFW screenshot shows inbound default deny and the 1515 allow rule restricted to the host-only interface/address. This distinction is recorded; no firewall or listener configuration was changed.
- **PASS — app availability:** production and isolated UAT health endpoints `/api/v1/health`, plus both UI roots, returned HTTP 200. These checks do not prove a new event-specific browser chain.
- **NOT RUN — browser refresh:** Chrome window activation failed on the first attempt and after refreshing the returned window handle. No browser input, form submission or navigation was sent. Earlier dated UAT PASS evidence remains in force; this attempt adds no UI result.
- **OPEN — final gates:** owner-run Narrator speech, an explicitly selected non-vulnerable VM/action with the active three-sample ≥4 GiB host RAM gate, and owner acceptance remain unresolved. No guest was started or stopped, no lifecycle job was submitted, and no M15 work began. M07–M14 remains **NOT READY**.

### Production alert metadata follow-up — 2026-12-25 11:42 UTC

- **PASS — guarded metadata-only query:** database target is `cyberlab/public`, runtime `cyberlab_app`, loopback. It read only alert ID/time, agent, rule, level, severity, and a boolean for presence of the `syscheck` key; no descriptions or raw alert payloads were selected.
- The query found 12 records since the prior metadata window. All are Manager agent status rules `5501`, `5502`, or `5715`, severity low, and `syscheck=false`. These records are not FIM evidence.
- **PASS — source cursor:** current read-only cursor snapshot is healthy/no-gap/history-skipped at EOF `8,175,928`, pending bytes 0, and SFTP returned zero bytes after the cursor. Aggregates are 8,994 alerts / 1 incident / 1 notification / 0 enabled policies.
- No database write, policy change, FIM marker, cursor apply, Wazuh config change, or VM lifecycle action was performed. Earlier genuine FIM event-chain evidence remains separate; no new event-specific Browser UAT ran.

### Current source and genuine FIM chain revalidation — 2026-12-25 17:29 UTC

- **PASS — real-source catch-up:** a guarded read-only preflight saw four complete Wazuh source records after cursor `8,178,744`; the next preflight saw the cursor at EOF `8,184,283`, zero pending bytes and zero source tail. Aggregate count advanced `8,997` to `9,003` while the existing Collector processed the source.
- **PASS — new-row metadata classification:** a target-guarded read-only query of the latest six rows found only Manager agent `hungphamwazuh`, status rules `5501/5502/5715`, low severity and `syscheck=false`. These six records are not FIM evidence.
- **PASS — existing genuine event chain remains persisted:** metadata for production alert `8521` shows Agent `cyberlab-windows-host`, rule `554`, level 5/medium, `syscheck=true`, and source generation from the Wazuh SFTP source. Read-only relationship counts show one linked incident, one notification and one successful `security.incident.auto_create` audit. A separate audit query found the successful 39-row severity-filtered alerts CSV export; the prior Browser UAT evidence verifies alert `8521` was present once in the downloaded CSV. No export request was issued in this revalidation.
- Current totals are 9,003 alerts / 1 incident / 1 notification / 0 enabled policies. Verification issued no direct database write, marker, policy change, cursor apply, Wazuh configuration change or VM operation. Narrator, app-mediated VM lifecycle and owner acceptance remain open; M07–M14 is **NOT READY** and M15 remains unopened.

### Owner Manager/UFW screenshot and UAT dashboard refresh — 2026-12-25 17:34 UTC

- **PASS — owner-provided guest-console screenshot:** it shows `wazuh-manager` active after an explicit restart, TCP/1514 listening on the host-only guest address (`Recv-Q=0`, `Send-Q=128`), and UFW active with default-deny inbound, allow-outbound and routed forwarding disabled. The displayed inbound rules are limited to the Windows host-only source on `ens193` for TCP/22, 55000, 1514 and 1515. This is owner-provided visual evidence, not an independent shell re-run; no firewall/listener edits were made by the agent.
- **PASS — isolated UAT dashboard observation:** the authenticated Dashboard at `127.0.0.1:5177` reports five discovered VMs (one running, three stopped, one suspended; none unknown/unavailable/stale) and five active assets, all linked. This is `cyberlab_test` UAT state and is not production inventory or event evidence.
- The production FIM-chain evidence remains the existing alert 8521 record documented above. This refresh created no event, export, policy, database write, cursor apply, service change or VM operation.
- **OPEN:** actual Narrator speech, an exact owner-selected safe VM/action for app-mediated lifecycle acceptance, and explicit M07–M14 owner acceptance. M15 remains unopened; recommendation remains **NOT READY**.

### Pinned guest and Agent refresh — 2026-12-25 17:38 UTC

- **PASS — SSH identity and guest read-only facts:** strict host-key-pinned SSH succeeded. Guest is Ubuntu Server 24.04.5 LTS amd64, 2 vCPU and 3.8 GiB RAM; `/` and `/var/ossec` share a 54 GiB volume with 43 GiB available. No guest was started or reconfigured.
- **PASS — current Manager and listener state:** `wazuh-manager` is active with zero recorded restarts. TCP/1514 and API/55000 listen on the host-only interface; enrollment TCP/1515 and SSH TCP/22 listen on wildcard addresses. The alerts SFTP view is a read-only (`ro`) bind mount. The owner screenshot above independently shows UFW restricting inbound access to the host-only source; this check made no network/firewall change.
- **PASS — current Agent API read:** CA-configured read-only API returned two active agents; Windows Agent 001 `cyberlab-windows-host` is active on Wazuh `4.14.11`, last seen `2026-12-25T17:38:10Z`. `CONFIG_STATUS=configured_unverified` describes static settings before probe; the successful live query supplies the actual API result.
- **GAP — outbound isolation:** the guest default route still uses VMware NAT and outbound policy is allow; full egress isolation remains unproven.
- No production DB write, event/export/policy change, cursor apply, service restart, firewall/network edit or VM power operation was issued. Narrator, exact owner-selected VM/action and M07–M14 owner acceptance remain open; M15 stays unopened.
- **Current-goal resource gate:** the UAT Dashboard exposed one host reading around 2.6 GB available. This is not the required three consecutive ≥4 GiB samples before starting any guest. No repeated RAM sampling or guest start was performed.

### Wazuh release and support-status review — 2026-12-25 17:43 UTC

- **PASS — official release evidence:** Wazuh's [4.x release index](https://documentation.wazuh.com/current/release-notes/index-4x.html) lists 4.14.12 (2026-12-21) after deployed 4.14.11 (2026-11-25). The current Manager/Agent is therefore one 4.14 patch behind. No upgrade or package change was performed. The public release index does not state an explicit 4.14 end-of-support date; contractual support status is not inferred from release notes.
- **PASS — alternative sizing/architecture:** official [5.0.0 notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) describe a major architecture change: manager sends to the Indexer, detection is Indexer-based, and migration from 4.14 is a new deployment rather than an in-place upgrade. The [5.0 Manager guide](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) requires 8 GB RAM and 4 CPU cores minimum and requires Indexer credentials/certificates before Manager startup. Current guest (3.8 GiB, 2 vCPU) and the no-Indexer approved topology do not meet this alternative; it is not a deployable replacement here. 4.14.x Agents remain compatible with 5.x Managers only with limited capabilities per the release notes.
- **OPEN — authd cipher review:** 4.14.12 release notes say its default authd cipher list removes static-RSA key exchange, while existing installations retain their configured value and need a manual configuration update. A strict pinned-SSH `sudo -n` read of the current `<ciphers>` line returned `sudo: a password is required`; no configuration content was read or changed. The effective 4.14.11 cipher value remains unverified pending the owner-run read-only check. Do not claim this control is present or alter it without review.
- **Baseline preserved:** existing package-signature evidence for 4.14.11 remains valid; no 4.14.12/5.0 package was downloaded, installed or applied. Sources: [4.14.12 release notes](https://documentation.wazuh.com/current/release-notes/release-4-14-12.html), [5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html).

### Browser UAT attempt interrupted — 2026-12-25 17:49 UTC

- **PASS — isolated UAT target/availability:** listeners are loopback-only on UI/API ports 5177/8014; UI root and API health returned HTTP 200. A separate read-only test-URL guard and query confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback DB address and non-superuser migration role distinct from runtime. This does not prove an active browser session.
- Computer Use was stopped by physical Escape while preparing a new Chrome tab, before the isolated UAT URL loaded. No login, form submission, browser assertion, application mutation or data write occurred.
- Existing dated UAT PASS results were not repeated or changed. Narrator speech, owner-selected app-mediated lifecycle, and owner acceptance remain open. No guest was started; a qualifying three-sample host RAM result is not established.

### Finite host resource and VM snapshot — 2026-12-25 17:56 UTC

- **PASS — read-only resource observation:** three host available-RAM samples 5 seconds apart were 1.26, 1.21 and 1.18 GiB; CPU load was 42%, 50% and 68%; D: had 110.9 GiB free.
- **PASS — read-only hypervisor inventory:** VMware reports only the already-running `CyberLab-Wazuh`; VirtualBox reports no running VM. No VM power command was issued.
- **NOT MET — start gate:** all samples are below the goal's 4 GiB threshold. No guest start or lifecycle job was attempted. This is one finite snapshot, not repeated polling.
- The first ad-hoc UAT guard failed its address comparison because PostgreSQL rendered loopback as `127.0.0.1/32`. The corrected read-only check used `host(inet_server_addr())` and explicit `SET LOCAL search_path` and passed the test database/schema/revision checks; no project defect or data change occurred.

### Production/Wazuh read-only snapshot — 2026-12-25 18:00 UTC

- **PASS — production DB/runtime:** a read-only migration-role guard confirmed `cyberlab/public`, Alembic revision `20261221_03`, loopback address and non-superuser role. Production UI/API are loopback-bound on `5173/8000`; both root and health return HTTP 200.
- **PASS — live Wazuh API:** the CA-verified read-only client returned two active agents. Windows Agent 001 `cyberlab-windows-host` was active, last seen `17:59:31Z`, version `4.14.11`.
- **PASS — Collector state:** guarded DB/SFTP preflight confirmed `cyberlab` / `cyberlab_app`, 9,013 alerts, one incident, one notification and zero enabled policies. Cursor is healthy, no-gap, history-skipped, pending 0 at offset/EOF `8,193,660`; same-generation SFTP read returned zero new bytes.
- No alert, event, cursor, policy, DB, service, firewall or VM write occurred. Existing genuine event-chain evidence was not repeated; no additional FIM marker was created.

### Loopback availability and host resource gate — 2026-12-25 18:04 UTC

- **PASS — read-only availability:** production UI `5173`, UAT UI `5177`, production API `8000`, and UAT API `8014` are bound to `127.0.0.1`; both UI roots and both `/api/v1/health` requests returned HTTP 200.
- **NOT MET — guest-start gate:** finite samples reported 0.88/1.02/1.02 GiB available and 63/57/57% CPU; D: has 110.9 GiB free. VMware reports only the already-running `CyberLab-Wazuh`; VirtualBox reports no running guests.
- No VM power/job action was issued. Do not sample repeatedly without an external resource-state change; existing browser UAT PASS evidence is unchanged, while Narrator speech and owner acceptance remain open.

### Owner-run Narrator check — 2026-12-25 18:10 UTC

- **PASS — owner-reported partial accessibility evidence:** Narrator spoke a label and Escape returned focus to the Notifications control on the isolated UAT Dashboard.
- **NOT VERIFIED:** exact spoken strings for the page heading, Notifications control, panel heading and live-update status were not provided. No accessibility-tree result is being substituted for speech evidence.
- No VM, production database or Wazuh state was changed. Lifecycle and owner acceptance remain open.

### Manager cipher ACL check — 2026-12-25 18:12 UTC

- **BLOCKED — read-only guest ACL:** host-key-pinned SSH as the ordinary guest account could not read `/var/ossec/etc/ossec.conf` (`Permission denied`). The command requested only the `<ciphers>` element and changed nothing.
- **NOT VERIFIED:** actual Manager authd cipher remains unknown until an owner supplies interactive sudo for the bounded read-only command. No permissions or Wazuh configuration were changed.
