# Sổ đăng ký khoảng trống MVP M00–M14

## Cập nhật production UI và Wazuh source — 2027-01-02 04:49 UTC

- **PASS:** Dashboard category/deep link, chi tiết Alert 9081, CSV lọc + export audit, và inventory VMware/VirtualBox 5 VM đã được xác minh trong UI đã đăng nhập. Bằng chứng chi tiết trong `LIVE-INTEGRATION-RESULTS.md`.
- **BLOCKED:** Manager và Agent API active. Source root có `alerts.json` 104.202 byte nhưng SFTP bind target chưa mounted, nên target file vắng mặt; checkpoint `degraded/source_unavailable`, `gap=false`. Cursor chưa apply, Collector vẫn paused, không tạo event/policy mới.
- **Cập nhật:** metadata root xác nhận file nguồn 104.202 byte nhưng bind target trong chroot không mounted ở snapshot mới nhất. Recovery mode cho degraded/source-unavailable đã được implement/test; PostgreSQL M07 security suite 49/49, Ruff/MyPy PASS. Còn chờ mount `ro` + live read-only preflight.
- **OPEN:** Alert 9081 chưa liên kết incident/notification; Alert 8521 là full chain đã xác minh riêng. Chưa xác minh kết nối target cô lập xuyên hypervisor và Simulation live. Không đổi network hoặc thao tác VM vulnerable.
- **Kết luận:** M07–M14 vẫn **NOT READY** để owner nghiệm thu. M03–M06 vẫn accepted; M15 chưa mở.

## Đính chính phân loại sự kiện Wazuh — 2027-01-02

Các mô tả lịch sử bên dưới gán `5501/5502/5715` thành Manager status cần được đọc là PAM/SSH authentication/session events. Chúng không phải service status và không phải FIM. Rule `554` với Wazuh `syscheck` groups là FIM event. Bộ phân loại API/UI mới sẽ dùng metadata allowlist và giữ dữ liệu không đủ căn cứ ở `unclassified`.

## App availability and resource gate — 2026-12-25 18:04 UTC

- **PASS — read-only availability:** production and isolated UAT UI roots and API health endpoints returned HTTP 200; listeners are bound to loopback.
- **NOT MET — VM start gate:** three host samples show 0.88/1.02/1.02 GiB available, below the required 4 GiB. VMware lists only the already-running Wazuh guest; VirtualBox has no running guests. No VM command/job was issued.
- This is one finite snapshot. Do not repeat sampling until an external resource-state change; Narrator speech and owner acceptance remain open.

## Owner-run Narrator report — 2026-12-25 18:10 UTC

- **PASS — owner-reported partial result:** Narrator spoke a label and Escape restored focus to Notifications on isolated UAT.
- **NOT VERIFIED:** exact spoken labels/state remain undocumented. Lifecycle and final owner acceptance are still open; the low-RAM gate remains as last measured at 18:04 UTC.

## Wazuh cipher read — 2026-12-25 18:12 UTC

- **BLOCKED — permission required:** pinned non-sudo SSH confirmed the guest account cannot read the Manager configuration file. The `<ciphers>` value is still NOT VERIFIED. No privilege or config changes were made.

## Latest production/Wazuh read-only verification — 2026-12-25 18:00 UTC

- **PASS — database/runtime:** production guard confirms `cyberlab/public`, revision `20261221_03`, loopback DB and non-superuser migration identity. UI/API listeners bind to `127.0.0.1`; UI root and `/api/v1/health` return HTTP 200.
- **PASS — Wazuh/Agent:** CA-verified read-only Manager API returns two active agents; Windows Agent 001 is active at 17:59:31 UTC on 4.14.11.
- **PASS — Collector cursor:** read-only production snapshot shows 9,013 alerts, one incident, one notification and zero enabled policies. Cursor is healthy/no-gap/history-skipped at EOF `8,193,660`, pending 0; pinned SFTP returns zero bytes after the cursor.
- No event, cursor, policy, database, service, Wazuh configuration or VM state was changed. Existing genuine FIM chain evidence was not recreated.

## Latest host resource and lifecycle gate — 2026-12-25 17:56 UTC

- **PASS — host/VM read-only snapshot:** three available-RAM readings were 1.26, 1.21 and 1.18 GiB at 5-second intervals; CPU load was 42%, 50% and 68%; D: has 110.9 GiB free. VMware lists only the already-running `CyberLab-Wazuh`; VirtualBox lists no running guests.
- **NOT MET — guest-start gate:** all three readings are below the required 4 GiB. No guest was started/stopped and no VM lifecycle job was submitted. Await an owner-selected safe VM/action and a later qualifying three-sample snapshot before any guest start.
- **Still open:** Narrator speech, application-mediated lifecycle, and owner acceptance. M15 remains unopened.

## Pinned guest and current goal gate — 2026-12-25 17:38 UTC

- **PASS — guest/transport:** strict SSH host-key pin succeeded; Ubuntu Server 24.04.5 amd64, 2 vCPU, 3.8 GiB RAM and 43 GiB free on the shared `/var/ossec` volume. Manager is active with zero restarts; Windows Agent 001 is active on Wazuh 4.14.11 through the CA-configured read-only API. Alerts SFTP mount is `ro`.
- **PASS — inbound scope evidence:** the latest owner-provided screenshot shows active UFW with default-deny inbound and host-only allow rules for ports 22/55000/1514/1515. Listener 1514 is host-only; 1515 and SSH bind wildcard but their displayed inbound rules are source-restricted.
- **GAP — egress:** guest still has VMware NAT as its default route and outbound is allowed. No egress-isolation claim or network change.
- **OPEN — lifecycle:** no exact VM/action has been selected for app-mediated live verification. The current active goal requires at least 4 GiB host RAM available on three consecutive samples before starting any guest; the UAT dashboard's single ~2.6 GB reading does not satisfy that gate. No guest start or lifecycle job was attempted.
- **OPEN — Narrator and acceptance:** actual spoken output and M07–M14 owner acceptance remain outstanding. M03–M06 remain accepted; M15 is unopened.

## Wazuh patch/support and cipher status — 2026-12-25 17:43 UTC

- **PASS — release review:** official release index lists 4.14.12 after installed 4.14.11; no upgrade performed. The public index does not state a 4.14 EOL date; formal support contract status remains unknown.
- **PASS — 5.0 alternative rejected by current constraints:** official 5.0.0 is Indexer-backed and requires a new deployment/migration from 4.14. Its Manager minimum is 8 GB RAM/4 CPU cores, and it needs Indexer credentials/certificates to start. The existing 3.8 GiB/2-vCPU guest and approved no-Indexer topology do not satisfy those requirements.
- **OPEN — authd cipher:** official 4.14.12 notes remove static-RSA from the default authd cipher list but retain old config values in existing installs. A pinned read-only `sudo -n grep` attempt was denied because interactive sudo is required. Current cipher setting is unknown; no change made.

## UFW and runtime follow-up — 2026-12-25 11:01 UTC

- **CLOSED — inbound firewall evidence gap:** owner-provided guest-console output verifies active UFW, default deny incoming, allow outgoing, forwarding disabled, and only four host-only inbound rules on `ens193` for TCP/22, 55000, 1514 and 1515. The same output shows Manager active and TCP/1514 queue `0/128` after owner restart.
- **GAP — outbound isolation:** VMware NAT remains the guest's default route and UFW allows outbound traffic. No egress-isolation claim or network change.
- **PASS — production service/data recheck:** runtime target `cyberlab/public`, role `cyberlab_app`, loopback; Agent 001 active; source cursor healthy/no-gap at EOF `8,142,684`. Production and isolated UAT UI/API returned HTTP 200. Alert aggregate is 8,958 (nine more than 10:52), 1 incident, 1 notification, 0 enabled policies.
- **OPEN — lifecycle/Narrator/acceptance:** owner still needs to select one exact non-vulnerable VM and lifecycle action. RAM is not a gate per later owner instruction. Narrator speech and M07–M14 owner acceptance remain open; no M15.

## Recheck network boundary and lifecycle gate — 2026-12-25 10:47 UTC

- **PASS — guest identity/runtime:** pinned SSH host identity, Ubuntu 24.04.5 LTS, active Manager, read-only alert mount and 43 GiB free on the Manager volume.
- **PASS — observed inbound boundary:** four required ports accept from host-only and fail from the guest NAT address. UFW defaults are DROP inbound/ACCEPT outbound/DROP forwarding, but the current active rules require interactive sudo to inspect.
- **GAP — egress:** guest default route remains VMware NAT with outbound allowed by the recorded default; complete egress isolation is not proven. No network/firewall edit was authorized or performed.
- **BLOCKED — lifecycle:** current host sample 2.54 GiB available; exact owner-selected VM/action also remains pending. The active goal requires ≥4 GiB free across three samples before any guest start.

## Revalidation — production FIM chain, browser and CSV — 2026-12-25 10:32 UTC

- **PASS — cursor/event integrity:** sau khi apply rebaseline đã được owner duyệt, target production là `cyberlab/public`, runtime `cyberlab_app`, revision `20261221_03`. Cursor healthy/no-gap, history-skipped, offset và observed EOF đều `8,125,234`, pending 0. Existing alert/quarantine data được giữ nguyên khi apply; không import source history.
- **PASS — genuine event downstream:** Wazuh alert `8521`, rule `554` level 5, agent `cyberlab-windows-host`, FIM `added` cho marker được duyệt đã được lưu vào production; incident `1` mở, một notification tham chiếu alert/incident, audit `security.incident.auto_create` success. Policy tạm đã disabled lại. Không tính fixture/UAT rows vào evidence.
- **FIX/PASS — SFTP feedback loop:** worker trước đây mở/đóng SSH/SFTP lại ở mỗi poll 3 giây, tạo logon/session telemetry từ chính Collector. Source nay tái sử dụng một session đã pin, cleanup/reconnect khi transport fail, và đóng lúc worker kết thúc/config đổi/gap. Parser/SFTP 37/37 và M07 PostgreSQL 43/43 (isolated `cyberlab_test`) PASS; Ruff/Mypy PASS. Guarded production restart PASS. Alert total ổn định ở 8,939 giữa 2 snapshot cách 35 giây; mẫu tiếp theo 45 giây không có alert mới.
- **PASS — runtime/Agent:** API health `ok`, Windows Agent active, Collector enabled; database roles/loopback guard PASS.
- **PASS — production browser/export:** Dashboard/Alerts shows the event; Alert #8521 detail identifies medium rule 554 and Windows Agent; Incident #1 links to Alert #8521; Notification Center shows the matching unread notification; Audit details show `alert id=8521`; Medium CSV download is 39 rows and contains alert 8521 once. Local save and export audit are verified. UAT on 5177 remains separate test evidence.
- **NOT RUN / OPEN:** actual Narrator speech, app-mediated lifecycle on a VM/action explicitly selected by owner, and owner acceptance. **M07–M14 NOT READY**; M03–M06 accepted; M15 unopened.

## GAP-14 resolution — production inventory/link now complete — 2026-12-25 08:47 UTC

- **PASS:** the stale backend process was restarted through the tracked launcher after its environment was confirmed older than the saved ignored VMware-root configuration. Complete discovery and Admin provider sync now show 4 VMware + 1 VirtualBox VM in production.
- **PASS:** Admin created and linked Asset #5 for the observed `CyberLab-Wazuh` VM through the application. Read-only post-check confirms 5 VM rows, 5 assets, 5 links and successful sync/create/link audit entries in `cyberlab/public`.
- **GAP-14 status:** production VM inventory and VM-to-asset association are complete for the five currently discovered VMs. No guest hostname/IP was inferred and no real VM power state was changed.
- Overall M07–M14 remains **NOT READY** for its separate Wazuh event-chain, CSV-save, Narrator, app-mediated lifecycle and owner-acceptance gates. M03–M06 remain accepted; M15 is unopened.

## Provider vs. production VM inventory — 2026-12-25 08:31 UTC

- **GAP-14 — provider read-only PASS / production sync incomplete:** complete provider discovery sees five VMs: four VMware (including running `CyberLab-Wazuh`) and suspended Kali in VirtualBox. Guarded production DB still has only four VM rows; all four already have asset links. `CyberLab-Wazuh` has no production VM row and no VM-asset link.
- No provider sync, asset creation/link, VM lifecycle action or DB write was performed. To close 5/5 production inventory, authenticate as Admin and use the application sync/link routes so audit evidence is preserved; do not insert directly with SQL.

## Wazuh production revalidation — 2026-12-25 08:23 UTC

- **GAP-10 — upstream FIM evidence PASS, integrity BLOCKED:** read-only query confirms genuine Windows Agent syscheck alerts 145/146 for the approved marker. Production cursor remains `gap=true` with history skipped; offset/observed `5,675,906`, while the same-generation source has 2,819 bytes / three complete valid records after that point. The read-only cursor initializer is ineligible because the database is no longer an empty sentinel. No apply/reset/import or Collector control occurred.
- **GAP-11/GAP-13 — downstream NOT RUN:** production currently has 0 incidents, 0 notifications and 0 enabled policies. Event-specific UI audit detail, CSV export and local file-save have not been verified. Existing alert rows do not pass these criteria by themselves.
- **GAP-12 — NOT RUN:** no targetable Narrator application/window was exposed; actual spoken output remains unverified.
- **GAP-14 — production VM assets PASS:** all four existing production inventory VMs are linked to assets with Admin audit evidence (recorded at 08:10 UTC). No `CyberLab-Wazuh` inventory row exists in production, so it was not created or linked.
- App-mediated live lifecycle for an owner-selected VM/action and owner acceptance remain open. Overall M07–M14 remains **NOT READY**; M03–M06 are accepted; M15 is unopened.

## Asset association production — 2026-12-25 08:10 UTC

- **GAP-14 — PASS cho inventory production hiện có:** trước ghi xác nhận đúng `cyberlab/public`, `cyberlab_app`, loopback, 4 VM, 0 asset và 0 link. Tạo asset + link qua API authenticated cho cả bốn VM hiện có; tên lấy từ inventory, hostname/IP bỏ trống, type `other`, criticality `unknown`.
- Read-only post-check xác nhận 4 assets/4 links và audit 4/4 cho mỗi action `assets.create_from_vm` và `inventory.vm_asset.link`, actor Admin. Năm liên kết UAT trước đó vẫn thuộc test schema; không thêm Wazuh VM vì record này không có trong production inventory.
- GAP-10/GAP-13 cursor integrity, event-specific incident/notification/CSV, local CSV save, GAP-12 spoken Narrator, lifecycle app-mediated cho VM/action được owner chọn và owner acceptance vẫn mở. M07–M14 **NOT READY**; M15 chưa mở.

## Revalidation — 2026-12-25 08:01 UTC

- **GAP-10/GAP-13 — production read-only:** target guard PASS (`cyberlab/public`, `cyberlab_app`, loopback). Counts: 5,411 alerts, 0 incidents, 0 notifications and 0 enabled policies.
- Source generation matches the saved cursor, but the checkpoint remains `gap=true` / history-skipped. Offset/observed size `4,745,952`; the bounded source read found 2,813 bytes, 3 valid complete records, no invalid records and no partial tail. No raw payload was printed. No cursor apply, Collector control or production write occurred.
- **GAP-12 — accessibility:** no Narrator app/window was exposed to Computer Use; spoken output remains **NOT RUN** and is not inferred from AX names/focus.
- Event-specific incident/notification/CSV, local production CSV save, actual speech, real app-mediated lifecycle and owner acceptance remain open. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 unopened.

## Revalidation — 2026-12-25 07:51 UTC

- **GAP-14 — asset association UAT PASS:** UI hiện tại cho thấy cả 5 VM đều có asset link. Đây là các liên kết trong schema test đã guard, không phải dữ liệu production; không tạo link bổ sung trong lần này.
- **GAP-14 — keyboard cancellation FIX/PASS:** trigger Start được giữ rõ ràng để khôi phục focus dù nút bị disable khi dialog mở. Escape và Cancel đều trả focus đúng nút Start; không gửi job lifecycle.
- **Regression PASS:** frontend test 62/62, lint, typecheck và production build. Wazuh production cursor vẫn có `gap=true`; không import dữ liệu, đổi cursor/policy, hoặc thực hiện mutation production trong lần này.
- **Còn mở:** event-specific production chain, xác nhận lưu CSV production tại máy, Narrator speech, lifecycle job thật qua app cho VM/action được chọn, owner acceptance. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 chưa mở.

## Revalidation — 2026-12-25 07:32 UTC

- **GAP-14 — asset integration UAT PASS:** five real provider-observed VM records now each have one explicit UAT asset link. The schema guard confirmed `cyberlab_test` / `m12_test_164f760d21a644baa506437ee4b6ab8a` / `20261221_03`; read-only post-check confirms 5 assets, 5 links and audit `5/5` create/link successes. Hostnames/IPs remain unknown and unset. No production data was changed.
- **Còn mở:** production Wazuh event chain, local production CSV save, Narrator speech, a real lifecycle job for an owner-selected VM/action and final owner acceptance. M07–M14 remains **NOT READY**; M03–M06 accepted; M15 unopened.

## Revalidation — 2026-12-25 07:22 UTC

- **GAP-10 — Agent transport PASS (current state):** read-only Manager API shows Agent 001 active; owner-run guest output shows one established host-only TCP/1514 session and an empty `0/128` listen queue. Keep the earlier full-queue/rejected-enrollment records as historical evidence; do not infer their cause.
- **GAP-10/GAP-13 — ingestion PARTIAL:** production target is guarded as `cyberlab/public`; cursor/source generation match and three complete level-3 Manager records are readable after the offset, but the persisted cursor remains `gap=true` and no Windows/FIM record appears in this slice. No cursor rebase or production write was performed.
- **GAP-14 — UAT action visibility PASS:** the current UAT inventory shows Start/Resume or running-state actions for five unlinked VM records. This is not lifecycle execution evidence.
- **Still open:** event-specific production UI and CSV, local CSV save, Narrator speech, one authorized app-mediated lifecycle operation on a selected VM/action, and owner acceptance. M07–M14 remains **NOT READY**; M03–M06 remain **ACCEPTED**; M15 is unopened.

## Revalidation — 2026-12-25 07:10 UTC

- **GAP-14 — provider state/read-only inventory PASS:** sau khi cấu hình local ignored VMX root, smoke đọc-only xác nhận VMware inventory `complete=true`, 1 running và 3 stopped; VirtualBox `complete=true`, Kali suspended. Không thay đổi trạng thái VM.
- **GAP-14 — UAT action availability PASS:** trên `5177/vms`, schema test được guard là `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, UI cho Start trên 3 VMware stopped, Resume trên Kali suspended và thao tác phù hợp trên Manager running. Tất cả đều unlinked; asset linking không bắt buộc. Không click lifecycle action. UAT refresh chỉ ghi provider observation/audit trong test schema.
- **GAP-12 — WebSocket transaction cleanup FIX:** PostgreSQL test 2/2 và quan sát sau restart xác nhận socket notification không để UAT connection `idle in transaction`; hypervisor regression 43/43 PASS.
- **Còn mở:** real lifecycle job qua UI chưa chạy vì chưa có VM/action cụ thể; production Wazuh event-chain, CSV local save, Narrator speech và owner acceptance chưa đạt. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 chưa mở.

## Revalidation — 2026-12-25 06:52 UTC

- **GAP-10 — Manager/Agent transport PASS:** Agent 001 is active at `2026-12-25T06:52:29Z`; Manager service has zero restarts in the owner read-only snapshot and one established host-only 1514 connection. No service or firewall change was made.
- **GAP-10/GAP-13 — production ingestion PARTIAL:** `cyberlab/public`, loopback, head `20261221_03`; 2,450 alert rows, zero incidents/notifications/enabled policies. Pinned SFTP generation matches the checkpoint and five valid complete tail records were observed, but the persisted gap flag remains true and none of those records came from Windows Agent 001/FIM.
- **GAP-11 — event-to-incident/notification chain OPEN:** policy remains disabled; current schema supports only a global threshold, not one-agent/path scope. No marker or policy was created. A fresh explicit authorization is needed for the next production write.
- **GAP-12 — UAT observation PASS:** existing UAT Audit page shows 85 records in `cyberlab_test`; no write was submitted. Previously completed role/browser tests were not repeated. Narrator speech remains NOT RUN.
- **GAP-11/GAP-14 — lifecycle/owner gates NOT RUN:** no exact test VM/action was selected for this checkpoint. No real VM power change occurred. Local CSV save and final owner acceptance also remain open.
- M03–M06 remain ACCEPTED; M07–M14 remains NOT READY; M15 is unopened.

## Revalidation — 2026-12-25 06:34 UTC

- **Transport hiện tại PASS:** Wazuh API xác nhận Agent 001 active (heartbeat `2026-12-25T06:33:47Z`). Owner-provided Manager snapshot ghi service active, không restart, accept queue 1514 `0/128` và một kết nối host-only established. Điều này supersedes trạng thái disconnected/full queue của các snapshot cũ tại thời điểm mới; không xác định hồi tố nguyên nhân queue cũ.
- **Production ingestion đang tiến nhưng chưa clean:** target `cyberlab/public`, runtime `cyberlab_app`, loopback; Alembic `20261221_03`. Snapshot có 1,613 alerts, không có incident/notification/policy bật. Cursor offset/observed `1,178,500`, generation khớp source, nhưng `source_status=gap` và `gap_detected=true`; SFTP sample có 3 dòng JSON hợp lệ sau offset. Bản ghi gần nhất trong sample chỉ là alert level 3 của Manager, không phải FIM từ Windows Agent. Không áp dụng cursor baseline, clear gap, import history hoặc thay đổi database.
- **Incident gate vẫn mở:** schema/policy service hiện chỉ hỗ trợ ngưỡng rule level chung; policy level 5 không giới hạn một agent, rule hoặc FIM path. Không bật policy toàn cục hoặc tạo marker mới.
- **Browser UAT:** trang Audit UAT reload hiển thị 85 dòng; Dashboard có số liệu UAT. Không tính các alert/incident/notification này là production evidence.
- **Còn thiếu:** event FIM mới của Windows Agent và tuyến production downstream; lưu CSV production cục bộ; kiểm tra lời đọc Narrator; thao tác lifecycle qua ứng dụng với VM cụ thể và được duyệt; owner acceptance. M07–M14 vẫn **NOT READY**.

## Cập nhật Collector và Wazuh thật — 2026-12-25 06:11 UTC

- Restart có kiểm soát backend loopback production, bật Collector tường minh; worker VM-job/inventory/metrics vẫn tắt. Guard DB và kiểm tra health/OpenAPI/UI đạt.
- Agent 001 active. Snapshot chỉ đọc mới nhất ghi nhận 625 cảnh báo thật; cursor tiếp tục trong source generation hiện tại và vẫn `gap=true`; hiện có 0 incident/notification/policy bật.
- Mẫu phần đuôi hiện tại có rule 5501/5502/5715, mức 3, không có trường/nhóm `syscheck`; chưa thấy sự kiện FIM test thật. Không tạo marker hoặc policy.
- Chưa chạy kiểm tra trình duyệt production có xác thực vì tab không có phiên Admin. UI/CSV theo sự kiện, lưu file cục bộ, Narrator, VM lifecycle và nghiệm thu owner còn mở. M07–M14 NOT READY; chưa mở M15.

## Cập nhật production read-only — 2026-12-25 06:01 UTC

- Target DB `cyberlab/public`, runtime `cyberlab_app`, loopback; số liệu 394 cảnh báo, 0 incident, 0 notification, 0 policy bật. Số cảnh báo tăng 47 kể từ snapshot trước.
- Cursor theo source generation hiện tại tại offset 43.560, có `gap=true`; snapshot source 47.130 byte, còn bốn JSON hoàn chỉnh (3.570 byte) phía sau cursor. Không in nội dung bản ghi và không khẳng định phân loại FIM.
- `.env` ghi Collector bật; cờ runtime hiệu lực và nguồn tiến trình chưa xác minh. Không giả định Collector tắt hoặc dừng/restart khi chưa xác nhận worker active và phạm vi. Lần rà soát chỉ đọc này không ghi dữ liệu.
- **Còn mở:** xác định bản ghi pending có phải FIM thật và xác minh trạng thái lưu, rồi hoàn thiện luồng dựa trên sự kiện. Narrator, VM lifecycle qua ứng dụng và nghiệm thu owner còn thiếu; M07–M14 NOT READY, chưa mở M15.

## Cập nhật an toàn source generation — 2026-12-25 05:52 UTC

- Latest read-only Manager snapshot: TCP/1514 queue `0/128`, one established host-only session, service active and no restart. The earlier saturated queue is not present in this sample; root cause remains undetermined.
- Added and ran two isolated generation-gap regressions: missing old generation starts current source at byte zero while flagging the gap; PostgreSQL persistence retains the gap marker after accepting current-generation fixture data. Parser 36/36, PostgreSQL Collector 2/2, Ruff PASS.
- **Open:** production cursor still references a different generation. Collector is disabled; no current-generation production records have been imported. A new scoped owner authorization is required before any real production alert/cursor write. The event-backed acceptance chain, Narrator, app-mediated VM lifecycle and owner acceptance remain open. M07–M14 is NOT READY; M15 is unopened.

**Mốc rà soát cuối:** 2026-12-25 05:52 UTC
**Kết luận:** M07–M14 vẫn **NOT READY**; M03–M06 giữ trạng thái `ACCEPTED`, M15 chưa mở. Production PostgreSQL vẫn revision `20261221_03`, 347 alert / 0 incident / 0 notification / 0 policy bật. Agent 001 hiện được Manager API xác nhận `active` lúc `05:35:55Z` và TCP/1514 đã có kết nối; đây là phục hồi quan sát được, chưa phải nguyên nhân gốc đã sửa. Wazuh source generation đã đổi trong khi cursor còn ở EOF generation cũ; adapter báo `gap=true`, có 29 JSON record ở lần đọc sau và chưa có syscheck record. Không import, skip hay chạy Collector. UAT được khởi động an toàn trên `cyberlab_test`; Audit/Dashboard đã tải trong browser, và dữ liệu UAT không đại diện production Wazuh. Production UI/API cũng được khởi động trên loopback với mọi background worker tắt. Event-specific production chain, Narrator và app-mediated VM lifecycle còn mở.

**Service revalidation 2026-12-25 05:45 UTC:** guarded production start completed on loopback with Collector, VM worker, inventory sync and metrics disabled through process-only environment overrides. Production health/OpenAPI/UI and UAT health/UI return HTTP 200; `.env` is unchanged and no production mutation occurred.

**Revalidation 2026-12-25 05:41 UTC:** owner-run pinned Manager API reports Agent 001 active; read-only guest socket snapshot is `ESTAB`, listener `Recv-Q=0/Send-Q=128`. Guarded read-only cursor check confirms the database remains unchanged but the source generation differs and contains a growing file. Collector remains off. The exact UAT schema guard passes and the browser can read Audit/Dashboard. No production data or cursor mutation occurred.

**Revalidation 2026-12-25 02:29 UTC:** owner-run guarded start returned `STARTED` for `CyberLab-Wazuh`; strict SSH works. Manager API still reports Agent 001 disconnected. Windows Agent is `SYN_SENT` to TCP/1514; guest listener reports `Recv-Q=129/Send-Q=128`, and host probes to 1514 fail. `wazuh-control status` and the root-owned Manager log need interactive sudo. Production cursor remains healthy at EOF with zero new bytes; UAT health remains HTTP 200. No Manager restart, firewall/configuration change, policy/event, production write or acceptance occurred.

**Trạng thái verifier — 2026-12-24 23:38 UTC:** verifier do owner chạy lần đầu trả `manager_key_read` do lỗi argv, trước khi đọc key file. Wrapper đã sửa, regression vị trí đối số **PASS**. Owner chạy lại và nhận `KEY_MATCH=PASS`, xác nhận key khớp; blocker còn lại là TCP/1514/service, không phải key mismatch.

**Owner diagnostic update — 2026-12-24 09:02 UTC:** the latest screenshot shows mount unit `disabled`/`inactive`, `mount=not-mounted`, source metadata size 18,852,518 bytes and mode/owner `640 wazuh:wazuh`. In the restricted tree, directory traversal passes, but `alerts.json` is missing and file read fails. This is evidence of the current visibility gap, not evidence that no alert exists in the Manager source; raw payload was not read.

**Cursor guard recheck — 2026-12-24 08:42 UTC:** owner output again confirms Manager alert files exist and JSON output is enabled. Pinned SFTP remains unable to see the file; SSH read-only mountpoint check returns `not-mounted`. Production cursor state is now directly observed as `degraded/source_unavailable`, still at offset/file size 0 with no alerts or quarantine. Software guard was fixed to admit only this exact empty failure sentinel for a future EOF baseline; isolated PostgreSQL suite passes 36/36 and targeted Ruff/Mypy pass. Live preflight remains blocked at source visibility; no mount, checkpoint apply, Collector, policy, marker or production data mutation occurred. Owner's cursor-history approval and guest mount permission output are still pending.

**Current checkpoint — 2026-12-23 19:22 UTC:** strict host-key-pinned SSH and read-only guest checks passed. The mount-order fix is applied and verified, but automatic activation is disabled and the bind mount remains inactive. The source is present for root on the Manager, with 6,743 valid JSON lines and five records referencing the approved FIM path; the restricted SFTP view remains unmounted. A read-only PostgreSQL query confirms `cyberlab/public`, runtime `cyberlab_app`, loopback, zero alerts/incidents/notifications, and the unchanged missing-file sentinel at offset 0. No production record was ingested. Current-source Admin UAT in a guarded `cyberlab_test` schema passed login, Dashboard and keyboard navigation to Roles. The existing alert history still needs an owner-approved bounded cursor strategy before collection can resume.

**Cursor tooling checkpoint — 2026-12-23 19:35 UTC:** a guarded one-time initial-history skip tool now has read-only default behavior and requires `--apply` for the single cursor write. It also requires the Collector advisory lock to be free and rejects any checkpoint/alert/quarantine drift. The M07 PostgreSQL regression file passes 32/32; Ruff/Mypy pass. Its live read-only preflight is currently `BLOCKED` because SFTP visibility is intentionally off. No production cursor/data change occurred. An owner must approve the exact history skip and one new benign event before the mount is started.

**Current checkpoint — 2026-12-23 18:32 UTC:** Strict host-key-pinned SSH recheck passed. Guest facts: Ubuntu Server 24.04.5, kernel `6.8.0-155-generic`, 2 vCPU, about 3.0 GiB guest-available RAM, 44 GiB free on `/` and `/var/ossec`; `ens161` is NAT with the default route, and `ens193` is host-only. Guest listeners are 1514/55000 on host-only, 55001 on loopback, 1515 and SSH on all guest interfaces; UFW owner evidence plus host probes show NAT-port probes fail, but NAT egress remains available. Host has 6.49 GiB available and D: 111.65 GiB free. PostgreSQL service is Running. Production DB read-only guard: `cyberlab/public`, revision `20261221_03`; 0 Wazuh alerts; one disabled policy. Wazuh API reports two active agents. Pinned SFTP metadata still says source absent; DB cursor is the `source-not-created` sentinel. Root file metadata reports 2.64 MB, so restoring SFTP visibility could cause historical lines to be read from byte zero. A sudo-only read-only guest check is pending for source/chroot inode, mount options, SFTP-user permissions, and marker-name presence. Do not repair the mount, alter the cursor, enable policy, or create another marker before scoped review. Production/UAT loopback health remains HTTP 200. Chrome activation failed twice at 18:17; no additional browser actions occurred. Narrator and real app-mediated VM lifecycle remain NOT RUN. M03–M06 stay ACCEPTED; M07–M14 remain NOT READY.

**Browser refresh — 2026-12-23 15:53 UTC:** Chrome was open on a page unrelated to CyberLab; no UI action was sent. No Playwright/Cypress E2E harness is present in the frontend package. Prior Browser PASS evidence remains valid for its recorded source/time; Narrator speech remains NOT RUN.

**Current read-only refresh — 2026-12-23 08:37 UTC:** Manager and gateway remain active; strict pinned SSH and host probes to 22/1514/1515/55000 pass. The guest still has a NAT default route; 1515 binds `0.0.0.0`, and exact UFW rules remain unverified, so full isolation is not established. Host RAM is 1.70 GiB free. A read-only guard against the explicit test URLs confirms `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, distinct non-superuser runtime/migration roles, and four user rows. The temporary UAT tab reached `/login` without submitting credentials. `WazuhSvc` remains Stopped; XML-declaration-free source fix and two targeted tests pass but are not applied live. Production event, VM lifecycle, Narrator speech and owner acceptance remain open.

**Historical Agent update — 2026-12-23 08:42 UTC (superseded at 09:32):** At that time the wrapper had not enrolled the Windows endpoint. The 09:32 owner-run wrapper and subsequent live API checks confirmed connected/active; no stale blocker in this historical paragraph applies now.

Historical note, superseded by the verified 09:32 owner-run recovery: the signed Agent MSI was reused without reinstall; a fresh read-only Manager API check at 10:07 again reports the external Windows Agent active. Keep the approved FIM-only scope; no FIM event has been created.

## Baseline và phạm vi

- M03 và M04–M06 vẫn `ACCEPTED` theo xác nhận của project owner. Không mở lại các milestone này.
- M07–M10 và M11–M14 chưa được owner nghiệm thu end-to-end/live.
- Latest Git read-only status (2026-12-23 10:08 UTC): branch `feature/final-live-integration`, `HEAD=bcc9ca135613831267b81edbfb3e8b52105a03aa`, equal to `origin/feature/final-live-integration`; `origin/main...HEAD` is `0 1` (one commit ahead, zero behind). Working tree has 59 candidate files (36 tracked modifications, 23 untracked), 0 staged. The current uncommitted bundle was not approved for publication; do not stage, commit or push it.
- Working tree có thay đổi chưa commit về Dashboard/security, reset password, VM unregister/restart, metrics history, network inventory, asset taxonomy, UI/types/tests và tài liệu. RC r14/r6 đã stale. RC r17 local đã đạt package integrity cho 411 source files/412 entries; report-only edits sau đó chưa nằm trong archive, nên chỉ cần repackage nếu cần artifact chứa đúng report snapshot mới. Chưa deploy/publish.
- Production database was directly verified at `20261221_03`; this check was read-only. No migration is pending in this integration goal, and no fixtures were copied from `cyberlab_test`.
- Current-source UAT UI/API at `5176/8013` return HTTP 200; temporary `5175/8012` smoke pair was stopped after its test-schema-only browser check.
- Regression current working tree: backend 167 passed + 13 subtests, frontend 60/60, full-source strict typecheck/lint/build (1,619 modules), Ruff, MyPy 94 files, compileall và migration drift check PASS. Còn một Starlette/httpx deprecation warning.
- PostgreSQL service Running; `listen_addresses=127.0.0.1,::1`, port 5432; trực tiếp đọc `pg_hba.conf` cho thấy 4 host rules, không có `trust`, non-loopback rule hoặc include. `cyberlab_app` non-superuser, không có schema CREATE hoặc audit UPDATE/DELETE. Wazuh Windows services không có. Host snapshot 2026-12-20 20:51 UTC: RAM trống 5.25 GiB/15.19 GiB, CPU sample 34.0%, D: còn 127.63 GiB; guest-start threshold 6 GiB chưa đạt.
- Host/provider read-only refresh 2026-12-20 21:51:25 UTC: RAM trống 5.50 GiB/15.19 GiB; CPU 10.5%, 5.9%, 0.9% (mean 5.8%); D: còn 127.63 GiB; VMware và VirtualBox đều 0 running VMs, Wazuh Windows services 0. Guest chưa bật vì dưới 6 GiB. Chữ ký APT chưa verify: Gpg4win 5.1.2 chỉ được xem trong Winget metadata, chưa cài.
- Host snapshot mới nhất 2026-12-20 22:52 UTC: RAM trống 5.91/15.19 GiB; C: còn 22.74 GiB, D: còn 127.62 GiB. CPU sample không lấy được trong lượt resource-only check. VMware/VirtualBox lần kiểm tra trước đều báo 0 VM running, không có Wazuh service. Guest-start gate 6 GiB chưa đạt.
- Đối chiếu tài liệu Wazuh chính thức lúc 22:07 UTC: 4.14.11 là bản vá 4.x mới nhất được liệt kê; 5.0 yêu cầu Indexer credentials/certificates và đổi kiến trúc/lưu trữ. Adapter CyberLab hiện nhắm contract 4.x và `/var/ossec/logs/alerts/alerts.json`. Hướng dẫn 4.14 chưa xác nhận topology không Filebeat/Indexer, cần smoke-test cô lập.
- PostgreSQL guarded read-only check 22:28 UTC: `cyberlab`, PostgreSQL 18.7, `127.0.0.1/32:5432`, migration role `cyberlab_migrator`, revision `20261219_02`; bảy relation mới và `assets.group_id` absent. `db_migrate --verify-head` trả exit 1 vì production chưa ở local head `20261221_03`. Không ghi dữ liệu/migration.

## Khoảng trống theo yêu cầu gốc

| ID | Yêu cầu gốc / vùng | Tình trạng working tree | Bằng chứng hiện có | Còn lại / acceptance procedure | Trạng thái |
|---|---|---|---|---|---|
| GAP-01 | Dashboard dùng cùng nguồn authoritative cho alert, incident và source health | Dashboard/security aggregation dùng persisted `security_alerts` và `incidents`; permission filtering được giữ nguyên | PostgreSQL regression qua collector persistence path; full backend suite PASS | Deploy source qua quy trình được duyệt; xác minh alert thật khi Wazuh có nguồn | Software PASS; live BLOCKED |
| GAP-02 | Admin password reset | API admin-only, CSRF/Origin, Argon2id, revoke sessions và audit không chứa mật khẩu | Backend security regression và frontend contract test | Xác minh trên ứng dụng source mới sau deploy; không dùng credential production trong test | Software PASS; live NOT RUN |
| GAP-03 | VM unregister | DELETE route chỉ archive bản ghi CyberLab; chặn queued/running/uncertain job; provider VM không bị thay đổi | PostgreSQL test gồm active-job conflict, retained row, audit, RBAC và 404 lặp | Chạy qua UI sau khi source mới được deploy; chưa thử power action | Software PASS; live NOT RUN |
| GAP-04 | VM restart | Durable `restart` action đã có UI/API/job contract; worker dùng graceful shutdown → complete provider confirmation of stopped → start → verify running. Timeout/unknown never triggers an unconfirmed start; no hard reset/replay; Asset link not required | PostgreSQL fake-provider success/timeout/invalid-state/duplicate/auth/audit tests, frontend capability and idempotency tests PASS | Production migration `20261221_03` and current-source deployment require verified backup and exact owner approval; never use real VM for unattended tests | Software PASS; live NOT RUN; production migration BLOCKED |
| GAP-05 | Asset groups và tags | Đã có schema `asset_groups`, `asset_tags`, `asset_tag_links`, `assets.group_id`, CRUD API, assignment, validation, UI và Admin-only RBAC qua `inventory:manage` | PostgreSQL CRUD/duplicate/reference-conflict/RBAC/audit/least-privilege tests và frontend contract tests PASS; Alembic `command.check` PASS | Chỉ còn chạy migration production sau backup/review và exact owner approval; không copy fixtures | Software PASS; production migration BLOCKED |
| GAP-06 | Network inventory CRUD và IP validation | Đã có model/repository/service/API/UI cho network, interface, IP; migration `20261221_02` dùng native CIDR/INET, RBAC `networks:manage`, audit và strict subnet validation | 4 PostgreSQL integration cases PASS; isolated Browser UAT đăng nhập Admin, tạo network + VM interface + IP, cập nhật network và hủy delete; audit endpoint xác nhận event CRUD; schema test được xóa sau UAT | Cần review migration/backup và phê duyệt riêng trước khi chạy trên `cyberlab`; operator/viewer current-source browser checks chưa chạy | Software PASS; Admin network UAT PASS; production migration/deployment BLOCKED |
| GAP-07 | Historical CPU/RAM/disk | Working tree có model, repository, service, bounded API, opt-in sampler và additive migration `20261221_01` | Backend integration tests PASS; Alembic graph có một head; sampler mặc định disabled | Production migration cần backup đã xác minh và phê duyệt riêng; không tự migrate `cyberlab` | Software PASS; production migration BLOCKED |
| GAP-08 | Dashboard severity/time và open incident totals | `/api/v1/dashboard` đọc canonical `SecurityAlert` aggregates và source checkpoint; không dùng `LegacyAlert` | `test_dashboard_uses_collector_alerts_incidents_and_source_state` xác minh collector persistence → dashboard/alerts/status, timestamps, severity/time, incident totals và notification; `test_dashboard_hides_security_aggregates_without_summary_permission` xác minh RBAC. Full PostgreSQL suite đã PASS | UI live verify cần source/runtime mới và role UAT phù hợp; current backend process còn source cũ | Software PASS; current-source live NOT RUN |
| GAP-09 | Simulation evidence, latency và report consistency | M11–M14 metadata/session, correlation evidence, notifications, CSV và report workflows có isolated tests/UAT | UAT evidence cũ ghi role, CSV và metadata-only simulation; không có alert/incident giả | Đo latency bằng một event thật từ source được duyệt; xác minh mọi liên kết end-to-end | Software/metadata PASS; genuine pipeline BLOCKED |
| GAP-10 | Wazuh Manager, Agent và CyberLab Collector thật | Manager 4.14.11 is running; Manager API and the host-initiated read-only Collector integration are operational. Windows Agent is now reported disconnected; Manager's read-only inventory identifies the existing endpoint registration and says forced replacement is disabled. | Read-only production snapshot (17:00 UTC): 347 alerts, 0 incidents/notifications, policy disabled, healthy no-gap cursor at 19,218,693; existing genuine FIM rows are visible in Dashboard and CSV response/audit. A 3,835-byte source tail is incomplete and untouched. | Restore Agent heartbeat without replacing its identity; determine a safe handling for the incomplete tail before a new event; verify new-event downstream workflow only when safe. | Manager/Collector and existing-event UI PASS; Agent BLOCKED; new-event chain NOT RUN |
| GAP-11 | Hypervisor lifecycle qua ứng dụng | Wazuh guest is running, but that is not the app-mediated lifecycle test. No safe separate test VM/transition has been selected. | Current `vmrun list` confirms only `dedicated Wazuh VM`; fake-provider lifecycle regression remains prior software evidence. | Owner must identify a separate safe test VM and exact action; do not use the Manager guest or vulnerable guest for lifecycle tests. | NOT RUN |
| GAP-12 | Browser/accessibility acceptance | Prior role, dialog, CSV, simulation, responsive and keyboard assertions remain PASS in dated UAT evidence. Current-source Admin login/Dashboard and keyboard navigation to the Roles matrix were verified in isolated `cyberlab_test`; no production data was used. | Current UAT target guard passed for schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; no permission mutation occurred. | Narrator spoken output still needs an owner listening check; continue only acceptance assertions not already PASS. | Browser evidence PARTIAL/PASS by assertion; Narrator NOT RUN |
| GAP-13 | Production/source synchronization | Production DB target remains `cyberlab/public` at revision `20261221_03`; Collector is enabled, the read-only SFTP mount is active, and the checkpoint is healthy with `initial_history_skipped=true` and no gap. | Latest recorded production snapshot (16:18 UTC): 347 alerts; source generation matches the existing checkpoint; offset 19,218,693; 3,835-byte incomplete tail remains beyond the last complete record. No migration or UAT-fixture copy occurred. | Resolve or safely wait for completion of the incomplete source tail; validate current runtime/DB again before any new production event. | DB/cursor/Collector PASS; source tail BLOCKED; new-event/downstream NOT RUN |
| GAP-14 | M01 infrastructure guest routes/isolation | Ubuntu 24.04 amd64 guest has host-only `<WAZUH_MANAGER_HOST_ONLY_IP>/24` and NAT `<WAZUH_GUEST_NAT_IP>/24`; NAT remains default route. Owner-provided UFW output confirms active firewall, default deny inbound, allow outbound, routed traffic disabled, and only host-only peer `<WINDOWS_HOST_ONLY_IP>` allowed to TCP 22/55000/1514/1515. | Owner output and strict pinned SSH. Host-only inbound policy is verified; outbound NAT remains available. | Do not claim full egress isolation; no network/firewall changes occurred in this checkpoint. | Guest identity/topology/UFW inbound PASS; egress isolation NOT PROVEN |

## Gap closure bổ sung — 2026-12-20 21:43 UTC

- GAP-04 được khép ở software layer theo semantics có sẵn trong `docs/01-product.md`/`docs/04-api.md`: action `restart` chỉ nhận VM running có quan sát mới và capability tường minh; worker gửi graceful shutdown, chỉ gửi start sau khi provider discovery đầy đủ xác nhận stopped. Timeout/incomplete/unknown giữ trạng thái `uncertain`, không hard reset, không replay và không cần asset link. Fake-provider/PostgreSQL regressions bao phủ success, timeout/no-start, invalid state, duplicate request, RBAC, audit, one-attempt job và UI availability. Không có real VM operation.
- GAP-05 được khép bằng schema additive `20261221_03`, không sửa ngược baseline M03 hay quyền Operator: asset taxonomy CRUD vẫn Admin-only. Migration test chạy trên schema tạm của `cyberlab_test`, kiểm tra model/schema drift bằng `alembic command.check`, và không chạy lên `cyberlab`.
- Source verification mới: backend **167 passed + 13 subtests**, frontend **60/60**, strict full-source typecheck, ESLint, production build 1,619 modules, Ruff, MyPy 94 source files và migration drift check PASS. Một Starlette/httpx deprecation warning còn lại. Chi tiết được ghi trong final report / live results; production/live/owner gates không đổi.

## Xác minh cuối — 2026-12-20 22:30 UTC

- Alembic read-only graph vẫn có một head `20261221_03`, không có nhánh thiếu; không chạy migration lên production. `cyberlab` vẫn `20261219_02`, mọi relation mới còn absent.
- Runtime ports 8000/8011 và UI ports 5173/5174 đều trả HTTP 200, nhưng hai API cũ chưa công bố reset-password, resource-history hoặc network routes của working tree. Không restart process vì các service đang được dùng.
- Host hiện có 5.43/15.19 GiB RAM trống, dưới guest-start gate 6 GiB; VMware/VirtualBox không có VM running và không có Wazuh service. Không khởi động guest, cài package, đổi network hay thực hiện VM action.
- Custom secret scan mới nhất quét toàn bộ 93 candidate paths: không có private key, credential URL, GitHub/AWS/Slack token hoặc machine-specific user/workspace path. `git diff --check`, staged diff check và kiểm tra lockfile PASS; package lock không đổi.
- Không tạo commit/push cho working tree: phê duyệt 17 file/2 commits/push đã được đáp ứng trên remote; 92 candidate path-diffs hiện tại không khớp patch được duyệt. Không push HEAD vì sẽ mang theo 5 merge commit đã có trên `origin/main`.
- Browser helper không kích hoạt được Chrome window trong hai lần thử; current-source UI acceptance vẫn NOT RUN.
- Chốt Wazuh: 4.14.11 là candidate để kiểm thử cô lập trong guest; 5.0 không tương thích drop-in với path/API contract hiện tại và yêu cầu Indexer. Không cài Wazuh hay verifier trong lượt này.

## Recheck production/Git chỉ đọc — 2026-12-21 08:05 UTC

- Production target được guard là `cyberlab` trên `127.0.0.1:5432`; revision `20261219_02`, source head `20261221_03`. Bảy relation mới, `assets.group_id` và restart action check chưa có trong production. Per-table row counts/privilege facts được lưu cục bộ, không có row payload, tại ignored `logs/reviews/prod-pre-migration-20261221-074838Z.json` (hash nằm trong live report).
- Runtime role non-superuser, không membership/object ownership/schema CREATE hoặc audit UPDATE/DELETE. Migration role tách biệt. Không có database mutation.
- Đã tạo custom-format backup ở `%LOCALAPPDATA%\CyberLab\backups`, với ACL giới hạn current account/SYSTEM/Administrators. SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`; `pg_restore --list` 320 entries, giải nén data-only stream-to-NUL PASS. Snapshot gồm 32 bảng/125 dòng; không restore hoặc migrate. Thư mục repo `logs\backups` không dùng vì ACL BUILTIN Users đọc/ghi.
- Host RAM còn 4.31 GiB; không bật guest. Runtime UI/API còn source cũ. Wazuh/live guest gates vẫn BLOCKED.
- Working tree có 93 candidate paths (70 tracked, 23 untracked), 0 staged. High-confidence secret scan và `git diff --check` PASS. Approval 17-file/two-commit push đã hoàn tất và không bao phủ diff này. Không commit/push.
## Trạng thái live thay thế — 2026-12-21 11:39 UTC

Phần này thay các dòng cũ nói production còn ở `20261219_02` hoặc không có guest đang chạy. Bằng chứng cũ được giữ nguyên để truy vết.

| Gap | Trạng thái hiện tại | Bằng chứng / việc còn lại |
|---|---|---|
| GAP-05–07, GAP-13 — đồng bộ schema/source production | PASS về đồng bộ deployment | Kiểm tra production chỉ đọc: `cyberlab` ở `20261221_03`, 39 bảng cơ sở trong `public`, đủ bảy relation M04–M14. API 8000 và UI 5173 trả HTTP 200; OpenAPI production hiện có 78 path, gồm network inventory và resource history. Có 31 dòng metric host thật; sáu bảng inventory mới vẫn rỗng. Không chép fixture. |
| GAP-10 — nguồn/version/dung lượng Wazuh | PARTIAL; integration BLOCKED | Ubuntu Server 24.04.5 booted; host TCP/22 succeeds over NAT; Manager package remains uninstalled. 4.14.11 Manager floor is 2 GiB/2 CPU, recommended 4 GiB/8 CPU, and >=20 GiB free on `/var/ossec` before first start. Console reports `/` 27.86 GB, but exact free bytes/partition layout are NOT RUN. Manager signature/package checks PASS. Windows host is selected as separate Agent candidate: Windows 11 Pro x64/build 26300; official MSI 4.14.11-1 Authenticode **Valid**, SHA-512 match; no install. 16:37 UTC host sample was 2.54/15.19 GiB free and owner directed continuing without waiting for more RAM. Static Manager config enables indexer/vulnerability and agent/enrollment listeners by default; hardened config/runtime remain unverified. |
| GAP-12 — Browser UAT source hiện tại | PARTIAL | Current-source UAT chạy trong schema cô lập `cyberlab_test` ở head `20261221_03`, API/UI `8012/5175`; bốn role và workflows ghi trong `BROWSER-UAT.md` đã được kiểm tra. Login race đã sửa và browser retest tới Dashboard. 61/61 tests, lint/typecheck/build PASS. Spoken screen-reader output còn NOT RUN. |
| GAP-14 — guest routes/isolation | PARTIAL | Owner console shows Ubuntu Server shell; host TCP/22 probe reaches guest via VMnet8 and the ED25519 host key matches the console and is pinned. Exact guest interfaces/routes/listeners/egress and host-only path are not yet collected. |
| GAP-08–11 — nghiệm thu alert/notification/lifecycle thật | NOT RUN/BLOCKED | Chưa có Manager source/API identity, enrolled Agent, alert thật hoặc live lifecycle action. Không giả alert, bật VM worker hoặc đổi power state VM. |

## UAT và guest refresh — 2026-12-21 12:27 UTC

- Current-source Browser UAT ở schema disposable `cyberlab_test`, revision `20261221_03`, ports `8012/5175` loopback đã xác nhận bốn role và sửa login race. Sau sửa, Admin tới Dashboard ngay. `npm test` 61/61, lint, typecheck, build PASS. Temporary UAT services đã dừng; production 5173/8000 còn hoạt động.
- VMware inventory hiện cho một VM đang chạy do owner mở. VMX metadata: 4 GiB/2 vCPU, NAT + VMnet1; console hiển thị lock screen kiểu Windows dù inventory label là `Ubuntu 64-bit`. OS/version, free guest RAM/disk, routes/listeners/isolation và SSH identity vẫn BLOCKED; port 22 trước đây đóng.
- Wazuh 5.0 Manager minimum is 8 GiB/4 CPU and requires Indexer credentials/certificates; configured guest metadata does not meet it. Wazuh 4.14.11 has an officially documented Manager-only minimum of 2 GiB/2 CPU, recommended 4 GiB/8 CPU, and a 20 GB `/var/ossec` free-space requirement before first start; VM metadata meets only the minimum. Guest OS/disk/free RAM and actual isolation remain unknown. Package verification and live installation are NOT RUN. No Wazuh/SSH, firewall/network, or real-event change was made.
- Host sau khi dừng UAT có 3.34/15.19 GiB RAM trống. Không khởi động workload nặng hoặc VM khác. Production DB/source parity PASS theo kiểm tra trước đó; migration không chạy lại.
- Wazuh event chain, live VM lifecycle, spoken screen-reader test và owner acceptance còn NOT RUN/BLOCKED/PENDING. Recommendation cuối vẫn **NOT READY**; xem [LIVE-INTEGRATION-RESULTS.md](LIVE-INTEGRATION-RESULTS.md) và [OWNER-UAT.md](../m11-m14/OWNER-UAT.md).

## Wazuh sizing and guest follow-up — 2026-12-21 12:41 UTC

- GAP-10 remains **BLOCKED** on guest facts/isolation and package provenance. Wazuh 4.14 Manager-only requirements are 2 GiB/2 CPU minimum, 4 GiB/8 CPU recommended, plus 20 GB free at `/var/ossec` on first start. Configured VM metadata (4 GiB/2 vCPU) meets only the minimum. Actual guest OS/free storage and RAM are unknown; package signature/hash remains NOT RUN.
- VMware reports one owner-opened running guest; VirtualBox reports none; host available RAM was 4.01 GiB in a point-in-time read-only sample. Computer Use could not activate the VMware window twice and sent no input. No VM, Wazuh, SSH, firewall, network or database operation was performed.
- Follow-up `vmrun getGuestIPAddress` worked without exposing the returned address. Host TCP checks to guest ports 22 (SSH/SFTP) and 55000 (Manager API) both returned closed. This proves neither OS nor package state; both integration ports remain unreachable, and no security setting was changed.

## Package integrity update — 2026-12-21 13:14 UTC

- Official Wazuh 4.14.11-1 Ubuntu amd64 Manager and Agent package downloads both match their official SHA-512 sidecars (**PASS — checksum match**). No GPG signature verification occurred because `gpg`/`gpgv` are absent; no verifier was installed. The two public artifacts remain in `%TEMP%` only.
- GAP-10 remains **BLOCKED** for guest OS/resource/isolation and live topology evidence, not for the SHA-512 comparison. Manager installation, SSH/API reachability and genuine alert flow remain NOT RUN.

## Runtime and guest gate refresh — 2026-12-21 13:45 UTC

- GAP-05–07 and GAP-13 production source/schema parity remains **PASS**: read-only Alembic verification confirms `cyberlab` at `20261221_03`; API/UI 8000/5173 return 200, API has 78 paths, PostgreSQL is Running, and app listeners bind to loopback. No migration or row write occurred.
- GAP-10 remains **BLOCKED**: 4.14.11 Manager/Agent package SHA-512 comparisons PASS, but GPG signature is NOT RUN. Host free RAM is 3.78 GiB; guest-side OS, capacity, route/isolation and SSH host identity are not verified. No Wazuh/SSH install or API/source configuration occurred.
- Existing UAT 8011/5174 remains an older source (66 OpenAPI paths) connected to an isolated `cyberlab_test` schema at `20261219_02`; do not use it for current-source UAT. No UAT write occurred during this refresh.
- GAP-08–12 real-source/event, lifecycle and spoken screen-reader evidence remain NOT RUN/BLOCKED as listed above; M07–M14 are not owner-accepted. No VM, guest, service, network, production DB or Git mutation occurred.

## Dedicated Wazuh VM PCIe and boot checkpoint — 2026-12-21 16:04 UTC

GAP-10 remains **BLOCKED** for installing/starting Wazuh and the genuine event path, but the previous no-boot PCIe blocker is resolved. The exact `dedicated Wazuh VM` VM booted the official Ubuntu Server 24.04.5 installer after correcting PCIe root ports/slots. Host RAM before start: 4.07/4.06/4.05 GiB; after: 4.84/4.82/4.67 GiB. The installer awaits owner credentials and confirmation to install Ubuntu on the new 60 GB virtual disk. Guest storage/routes/isolation and SSH host-key facts are not yet available.

Wazuh Agent 4.14.11 embedded signature and signed member hashes/sizes now PASS, superseding the GPG NOT RUN statements. No package/service or database was changed. Only the new dedicated VM is running. Manager 4.14.11 remains a stable 4.x candidate (4.14.12 RC2; 5.0.0 latest overall); its 2 GiB/2 CPU floor and 20 GiB `/var/ossec` free requirement still need guest verification. Real Manager-only smoke, Agent, Collector, event, notification/incident/audit/CSV chain, lifecycle UAT and owner acceptance are still NOT RUN.
## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Guest evidence refresh — 2026-12-21 16:59 UTC

- **GAP-10 PARTIAL:** owner completed authenticated, read-only SSH collection against the dedicated guest. It is Ubuntu Server 24.04.5 LTS amd64, 2 vCPU/3.8 GiB RAM, with a 60 GiB thin disk. Root has 21.432 GB free and `/var/ossec` is not yet present. The signed Manager package declares 1,215,163 KiB installed size, leaving little space margin; verify after installation and grow the guest LVM volume within the existing virtual disk if needed before first Manager start. No package has been installed.
- **GAP-14 PARTIAL:** NAT and host-only NICs and routes are verified; the NAT interface owns the default route and host-only has no default route. The VMX has no bridge. Guest SSH/22 is reachable from the host on VMnet1, and Wazuh ports 1514/1515/55000 are closed. UFW service is active but its effective rules are unknown because no `sudo` output was available. This verifies absence of bridging, not absence of NAT egress.
- Exact private addresses and host-key fingerprint are held only in ignored `logs/reviews/wazuh-guest-facts-20261221.json`. No live route/firewall, database, service, package or VM power-state mutation occurred.
- Manager first start, Windows Agent installation/enrollment, least-privilege API/SFTP, genuine event pipeline, M11–M14 event-path UAT and owner acceptance remain NOT RUN/BLOCKED.

## Privileged guest preflight — 2026-12-21 17:03 UTC

- UFW is confirmed **inactive** (previous service `active` state did not prove it was enforcing rules). The existing `ubuntu-vg` has 28.47 GiB free and the root LV is 28.47 GiB; the 60 GiB disk can accommodate a 55 GiB root filesystem. No growth or firewall policy was applied.
- Before starting Manager: confirm new root free space remains at least 20 GB after package installation; enforce host-only source allowlists (Windows VMnet1 host only) for SSH/API/Agent ports; bind the supported listeners to VMnet1; then verify host-only success and NAT/other interface denial.
- **GAP-10/GAP-14:** host-only network identity and LVM capacity are now verified. Effective firewall remains open/inactive; secure service exposure and Wazuh live installation remain BLOCKED/NOT RUN.

## Guest storage completion — 2026-12-21 17:04 UTC

- **PASS:** owner expanded only the dedicated guest root LV to 55 GiB with online ext4 growth. Exact available bytes after the operation: 48,322,830,336. No data was deleted and no other VM or production database was touched.
- **REMAINING:** UFW remains inactive; no Wazuh services are installed. Before first Manager start, apply and verify VMnet1-only allow rules for host TCP 22, 1514, 1515 and 55000, default-deny incoming, and host-only binds. Manager package install, no-Indexer runtime and genuine event pipeline remain NOT RUN.

## Wazuh readiness refresh — 2026-12-22 02:25 UTC

- **PASS (local only):** 17 tests and script parsers passed; Manager package digest and SSH trust preflight passed. Read-only package inspection confirmed the service group and bootstrap now matches it. A staging cleanup regression was corrected and verified. No guest-side change was made.
- The initial Manager-only firewall plan now opens only host-only TCP/22 and gateway TCP/55000; 1514/1515 are deferred until a separate Agent endpoint is selected.
- A path-allowlisted TLS gateway was added to the planned setup because Wazuh 4.14.11 grants agent-key export under agent:read. Live denial tests are still mandatory before Collector enablement.
- **BLOCKED:** a pinned key-only SSH attempt was rejected because the guest does not yet authorize the local management key. No password was used and no authenticated guest command or mutation occurred. First key bootstrap and later sudo still require interactive owner authentication.
- **Compatibility check:** Wazuh 4.14.11 remains the latest release listed for 4.x, while 5.0.0 is the current major. The Collector's 4.x path/API contract has not been ported to 5.0; no official 4.x EOL date was found in the checked release/migration docs. Keep 4.14.11 as a candidate, not a claim of long-term support. Live Manager-only operation is still unverified.
- Manager runtime, SFTP, Collector, Agent, genuine FIM chain and owner acceptance remain NOT RUN/BLOCKED. Database cyberlab and cyberlab_test were untouched.

## Wazuh bootstrap/SFTP follow-up — 2026-12-22 03:05 UTC

- **GAP-10/PACKAGE:** Manager 4.14.11 artifact provenance remains PASS from prior signature/digest evidence. Current no-apply local provisioning preflight also PASS. This is not Manager runtime evidence.
- **GAP-14/GUEST:** owner-provided guest facts verify Ubuntu Server 24.04.5 amd64; NAT + host-only VMnet1; no bridged adapter; 55 GiB root with 48,322,830,336 bytes available; SSH host key is pinned. NAT outbound access remains, so no full egress-isolation claim.
- **SFTP software preparation:** 20/20 local tests PASS for route gateway and static SFTP bootstrap policy. Host-only TCP/22 responds, but key-only SSH auth is denied. The remote SFTP account/chroot/mount/drop-in have not been applied.
- **BLOCKED:** first guest authentication still requires the Ubuntu SSH and sudo prompts in a live local session. No credential received in chat was replayed. **NOT RUN:** manager start, external gateway TLS/RBAC tests, Collector read, real Agent, genuine FIM event, database ingest, live Browser UAT and owner acceptance.
- Existing production database, other VMs, networks/firewalls and service processes were not modified. No stage/commit/push.

## Current live integration status — 2026-12-22 04:42 UTC

This update supersedes older rows above that say the Manager, guest facts, SFTP, or Manager API had not been installed/verified.

| Gap | Current status | Evidence and remaining gate |
|---|---|---|
| GAP-10 — Wazuh Manager, Agent and Collector | **PARTIAL / BLOCKED** | Manager 4.14.11 is live and its CA-verified API identifies built-in agent `000:active`; pinned read-only SFTP returns metadata only and skips old alerts. The Windows 4.14.11 MSI is signature/hash verified but not installed because Windows elevation is unavailable; 1514/1515 remain closed. Collector worker is disabled, so no live alert is written to CyberLab. |
| GAP-11 — VM lifecycle via CyberLab | **NOT RUN** | Provider software and fake-adapter regression evidence are retained. No real VM start/stop action was issued; exact owner-selected VM and operation approval are still required. |
| GAP-12 — Browser/accessibility acceptance | **PARTIAL** | Current-source UAT evidence in `BROWSER-UAT.md` covers the four roles, safeguards, CSV, notifications, simulations, keyboard/focus and 390px responsive checks. Spoken screen-reader output remains NOT RUN because no compatible audio-input verification is available. |
| GAP-13 — Production/source synchronization | **PASS for DB head and service health; deployment parity PARTIAL** | Read-only verification confirms `cyberlab` at `20261221_03`; API health 8000/8011 returns 200; OpenAPI shows 78/66 paths. The 8011 UAT pair is older source. No migration or service restart was performed now. |
| GAP-14 — Guest topology/isolation | **PARTIAL** | Owner-provided Ubuntu 24.04.5, 55 GiB root and NAT + VMnet1/no bridge facts remain valid. API/SFTP host-only reads now pass. NAT egress remains; no full egress-isolation claim. |

Genuine FIM-to-production ingestion and its downstream UI chain remain BLOCKED on the scoped approval and external endpoint gate; no fabricated evidence or test-database records were used.

### Host-only reachability clarification — 2026-12-22 04:54 UTC

Guest sockets show 1514 bound to VMnet1, but a Windows TCP probe gets no response under the current firewall baseline. Ports 22/55000 are reachable; 1515 is not listening; 55001 is loopback-only. FIM configuration could not be read without sudo. No port, file, service or database mutation was performed.

### Genuine event and current gap status — 2026-12-22 05:44 UTC

| Gap | Current status | Evidence / remaining gate |
|---|---|---|
| GAP-10 — Wazuh Manager + Collector | **PASS in isolated live UAT; production PARTIAL** | Manager 4.14.11-1 active; API TLS/CA and SFTP host-key pin passed; one genuine Manager-local FIM alert 562/rule 554 passed through Collector and the isolated `cyberlab_test` schema into Dashboard, incident, notification, audit and CSV APIs. Production Collector stayed disabled. |
| GAP-11 — VM lifecycle through CyberLab | **NOT RUN** | No exact VM/action was approved and no real power command was issued. Use one owner-selected disposable VM and verify a single job/audit transition. |
| GAP-12 — browser and accessibility | **PARTIAL** | Previous Browser UAT still covers role matrix, safeguards, CSV, notifications, simulations, keyboard/focus and 390px. This turn did not repeat browser UI workflows. Spoken screen-reader output remains NOT RUN. |
| GAP-13 — production/database parity | **PASS for DB head and runtime health; source parity remains partial** | Read-only migration verification says `cyberlab` is at `20261221_03`; API health 8000/8011 returns 200 with 78/66 paths. Current-source UAT 8012/5175 was stopped after test-only evidence; production processes were not restarted. |
| GAP-14 — guest topology/isolation | **PARTIAL** | Ubuntu 24.04.5, root capacity, NAT + VMnet1/no bridge, pinned identity, private service binds and limited inbound policy are evidenced. NAT egress remains; not full isolation. Agent/enrollment ports are unavailable. |

The Wazuh test schema is not the production dataset. M08-006 remains BLOCKED because built-in manager agent `000` is not a separately enrolled endpoint; production one-event ingest and final owner acceptance remain open.

### Runtime parity follow-up — 2026-12-22 05:58 UTC

Controlled restart loaded the current working tree and verified the production DB target, runtime least privilege, health and loopback bindings. Alembic remains `20261221_03`; Collector remains disabled. GAP-13 is now **PASS for live runtime-to-working-tree parity** but remains **PARTIAL for durable release parity** because the current 42-file change set is unstaged and uncommitted. This does not close the production event, Agent, VM lifecycle, or owner acceptance gates.

### GAP-10 version/endpoint clarification — 2026-12-22 06:06 UTC

Manager 4.14.11-1 remains the verified live version and has passed the isolated Manager-local FIM-to-Collector chain. A newer 4.14.12 package/release page is available, but its package signature and Collector regression are not verified; no upgrade was applied. The upstream 4.x index still lists 4.14.11. Windows Agent remains blocked by the non-elevated host token and absent service. Production Collector remains disabled, so GAP-10 is still **PARTIAL**, not fully accepted.

### Host and guest network verification — 2026-12-22 06:18 UTC

- **PASS — guest facts:** pinned SSH read-only check confirms Ubuntu Server 24.04.5 amd64, 2 vCPU/4 GiB, about 3.02 GiB available guest RAM, 46.46 GB free on `/var/ossec`, active Manager 4.14.11-1 and API gateway. The VM uses NAT + VMnet1 with no bridge; NAT egress remains.
- **PASS — inbound control:** UFW is active with default deny incoming and allow outgoing. Only host-only TCP/22 and TCP/55000 are allowed from the Windows VMnet1 host. Read-only probes confirm both paths are reachable on VMnet1 and blocked on VMnet8/NAT. TCP/1514 is bound but filtered, TCP/1515 is not listening.
- **PARTIAL — GAP-10:** host Windows Agent remains absent because the current Windows process is not elevated; the signed MSI is not installed. Do not open 1514/1515 or install/enroll the Agent until an elevated installation session and scoped endpoint procedure are ready. Production Collector remains disabled; the genuine FIM chain passed only in isolated `cyberlab_test`.
- **NOT RUN/BLOCKED:** production event ingestion, live VM lifecycle, and spoken screen-reader acceptance. No production database or application state changed in this check.

### Browser target availability — 2026-12-22 06:31 UTC

- **PARTIAL — GAP-12:** Computer Use enumerated no browser window; current-source ports 5175/8012 are stopped. The prior 2026-12-21 current-source run remains evidence for its recorded role/session/CSV/simulation assertions; no fresh retest occurred. Actual screen-reader speech remains NOT RUN. No owner browser profile was opened.

### Read-only continuation update — 2026-12-22 15:44 UTC

- Current-source UAT UI/API are again available on loopback ports `5175/8012`; the health and OpenAPI GET checks returned 200. The launch-time database guard for the current backend verified the dedicated `cyberlab_test` schema and revision `20261221_03`; no UAT write was made in this continuation check.
- The single `dedicated Wazuh VM` VM remains running; pinned SSH verifies the Manager and API gateway active. Enrollment 1515 is still absent and 1514 remains unavailable to the Windows host under the current firewall. The signed Windows Agent MSI is present but not installed because the current Windows token is not elevated.
- GAP-10, GAP-11 and GAP-12 remain **PARTIAL/BLOCKED**, **NOT RUN**, and **PARTIAL**, respectively. This check does not close production ingestion, a real enrolled endpoint, VM lifecycle, spoken screen-reader output, or owner acceptance.
## Cập nhật endpoint Wazuh — 2026-12-22 16:29 UTC

- **PASS — enrollment gate:** owner đã chạy xong operator. Output xác nhận Manager 4.14.11-1 active, enrollment/Agent ports 1515/1514 sẵn sàng và nguồn được giới hạn. Read-only listener check thấy TCP/1514 chỉ bind host-only; authd/1515 bind wildcard, nhưng host probes tới guest NAT trên cả hai cổng đều bị chặn. Kết quả host-only tới 1514/1515 đều kết nối được.
- **PASS — local package preflight:** MSI còn nguyên, Authenticode Valid do Wazuh, Inc ký, SHA-512 khớp gói đã review; chưa có WazuhSvc hay thư mục Agent cài đặt.
- **PASS — installer preparation:** thêm script cài đặt và cấu hình Agent để cấu hình xong trước khi start service. Windows Event Log collectors, Syscollector, SCA, Rootcheck và Active Response bị tắt; FIM chỉ theo dõi thư mục dành riêng của repo. Thư mục hiện chưa tồn tại; script sẽ tạo rỗng và từ chối nếu có sẵn dữ liệu. Script xác minh route VMnet1, hai cổng TCP, chữ ký/hash, backup config, validator Wazuh và trạng thái kết nối. Không tự tạo FIM event.
- **PASS — local checks:** test PowerShell cô lập PASS cho phạm vi XML, backup/replace atomic, rerun idempotent và từ chối cấu hình mơ hồ; ba file PowerShell parse thành công. Đây chưa phải kết quả cài Agent thật.
- **BLOCKED — endpoint:** PowerShell hiện tại không elevated. Chưa chạy MSI, chưa tạo WazuhSvc, chưa enrollment/heartbeat, chưa ghi sự kiện vào production.
- **NOT RUN:** genuine production FIM event/Collector→PostgreSQL→UI, lifecycle VM và Narrator speech vẫn chờ các cổng tương ứng; M07–M14 chưa được nghiệm thu.

## Cập nhật CA pin và endpoint — 2026-12-22 16:45 UTC

- Enrollment TCP/1515 hiện hoạt động sau khi owner chạy operator đã duyệt. Pinned SSH xác nhận Manager/gateway active; host-only probes tới 1514/1515 thành công, NAT probes thất bại.
- Owner đọc cấu hình Manager: certificate enrollment là `etc/sslmanager.cert`, self-issued. Agent installer đã được sửa để buộc xác minh SHA-256 pin và CA constraints qua `server_ca_path`; chưa có bằng chứng CA bit từ chứng chỉ thật cho tới khi chạy wrapper.
- **PASS:** cấu hình Agent, PowerShell parsing và pin-reader test với CA hợp lệ/sai pin. **BLOCKED:** elevated Windows Agent install, certificate verification thực tế, Agent heartbeat và production Collector event.
- Host RAM 2.90 GiB khả dụng; Wazuh VM đang chạy sẵn. Current UAT UI/API trả HTTP 200. Không bật VM mới hoặc thay đổi production data.

### Cập nhật kiểm tra endpoint và Browser UAT — 2026-12-22 16:54 UTC

- **FIXED/PASS:** Agent installer xử lý đúng `SelectedSourceAddress` dạng CIM; helper live match địa chỉ với VMnet1. Regression PowerShell, parser, host-only route/port checks PASS. Lần cài trước dừng trước MSI; `WazuhSvc` vẫn absent. CA pin và `CA:TRUE` đã qua trước khi route lookup lỗi.
- **PASS:** Notification panel UAT có accessible names/status; Tab order và Escape focus restoration đúng, unread count không đổi.
- **NOT RUN:** nghe lời Narrator thực tế. Công cụ ghi loopback từ chối vì model không hỗ trợ audio input; cần owner nghe xác nhận.
- **OWNER ACTION REQUIRED:** chạy lại installer đã sửa từ PowerShell Administrator. Chưa có heartbeat Agent, production event, live VM lifecycle hoặc owner acceptance.

## Current endpoint recovery checkpoint — 2026-12-22 17:30 UTC

- **GAP — Windows Agent:** signed MSI is installed successfully at 4.14.11, but `WazuhSvc` remains Stopped. Installer’s post-MSI validator assumed Linux per-daemon binaries and failed before service start. `client.keys` is empty; no heartbeat is established.
- **FIXED in source:** a strict partial-install recovery path reuses the MSI installation without reinstalling, confirms service path/version/stopped state/empty key/baseline config hash, applies CA-pinned FIM-only scope and verifies state after service start. Targeted PowerShell tests and parser pass.
- **Remaining:** elevated recovery has not run. The current assistant process is not elevated and the available automation surface did not expose the owner’s open admin terminal. Production event, live VM lifecycle, actual Narrator speech and owner acceptance remain open.

## Windows Agent recheck — 2026-12-23 04:54 UTC

- **GAP-10 — Windows endpoint remains open:** the signed MSI is installed, but `WazuhSvc` is Stopped; the state file is absent and `client.keys` is empty. The Agent log/config are ACL-protected from the current process, so the stop cause is not yet known. A sanitized elevated read-only diagnostic is the next required evidence; do not rerun MSI.
- **FIXED in working tree:** recovery accepts the installer baseline or a configuration proven to match the approved scope; unrecognized drift remains rejected. Failure output now includes a bounded redacted log summary. Targeted PowerShell regression and parser checks PASS; no live retry occurred after the stop.
- **Infrastructure refresh:** Wazuh Manager/API gateway remain active on the pinned guest. Guest is Ubuntu 24.04.5 amd64, 2 vCPU, ~3.0 GiB available and ~46.5 GB free on `/var/ossec`; host-only service probes pass, NAT-address probes fail. Current UFW rules were not re-read because sudo requires guest authentication.
- Production Collector is still disabled. No new event, production data write, real VM operation, stage, commit or push occurred. M07–M14 are not owner-accepted.

## Live continuation status — 2026-12-23 05:43 UTC

- **PARTIAL — Wazuh host integration:** current `WazuhSvc` remains stopped; the XML `(1226)` cause is still unknown. Owner ACL output confirms SYSTEM and BUILTIN\Administrators Full Control. The elevated read-only config hash/XML/log diagnostic is still required; no reinstall or service start occurred.
- **PASS — guest start preflight:** exact approved Wazuh VM passes the guarded 6 GiB resource preflight with 6.43/6.43/6.45 GiB available. The helper made no changes; VMware authd remains stopped and `vmrun list` is empty.
- **PASS — limited regressions and health:** backend Wazuh parser 30/30, frontend API/route 13/13; isolated UAT health 8012 returned 200. The current-source UAT listener is up, while production ports 8000/5173 and older UAT 8011/5174 were not listening at this observation. Health alone does not prove source/database parity.
- **NOT RUN/BLOCKED:** genuine production Wazuh alert chain, live VM lifecycle, Narrator speech, and fresh browser interaction. Computer Use could not activate the captured Chrome window after one refreshed retry; it performed no UI actions. Existing PASS evidence was not invalidated. Final owner acceptance remains pending; no production write or Git publication occurred.

### Isolated regression update — 2026-12-23 05:49 UTC

- **PASS — software regression:** 29 PostgreSQL M07 security integration tests passed under explicit loopback `cyberlab_test` and unique-schema guards; one Starlette/httpx deprecation warning. Teardown completed normally. Wazuh parser 30 and frontend API/route 13 also remain PASS from the 05:42 checkpoint.
- This does not change the live gaps: Windows Agent stopped, Wazuh guest stopped, genuine production ingestion NOT RUN, VM lifecycle NOT RUN, Narrator NOT RUN, and M07–M14 owner acceptance pending.

### Wazuh heartbeat verified — 2026-12-23 09:32 UTC

- Windows Wazuh Agent 4.14.11-1 now reports `connected`; an independent read-only Manager API request confirms `<registered-windows-agent>=active` and Manager 4.14.11. This supersedes earlier Agent-stopped/heartbeat-pending entries.
- Strict host-key-pinned SFTP authentication succeeds, but the configured `alerts.json` is not present until a genuine event. Production Collector remains disabled. The production alert/notification/incident/audit/CSV chain is still NOT RUN pending owner approval for one real benign FIM event.
- Narrator spoken-output and real CyberLab VM lifecycle acceptance remain NOT RUN. Final M07–M14 status remains NOT READY.

### Collector source initialization fixed — 2026-12-23 09:37 UTC

- SFTP source now supports the initial state where Wazuh has not yet created `alerts.json`; its first later alert file is read from offset zero rather than skipped. A missing file after a real checkpoint remains an error.
- Targeted parser/SFTP tests 32/32 PASS. Live read-only Wazuh API reports the Windows Agent active; live SFTP reports no alert file yet. Collector is still disabled and no production checkpoint/event was written.
- Read-only production DB check confirms `cyberlab` at `20261221_03`, no `local-manager` checkpoint and zero security policies. Because an auto-incident threshold is global to all alerts at/above its level, production Collector/policy activation waits for owner approval.
- Read-only least-privilege audit PASS: exact column-level Agent status updates are granted without table-wide UPDATE/DELETE; audit logs remain INSERT-only. PostgreSQL Agent/RBAC regression 1/1 PASS on isolated test schema.

### Xác nhận lỗi danh tính TLS của Windows Agent — 2026-12-23 09:11 UTC

Lỗi enrollment Windows đã được chẩn đoán. Chứng thư Manager tự ký hiện tại được trình bày ở TCP/1515 và chuỗi CA khớp, nhưng cert có CN=Wazuh và không có SAN. Agent kết nối tới <WAZUH_MANAGER_HOST_ONLY_IP> nên xác minh IP thất bại; log Windows báo “Unable to verify server certificate”. Agent vẫn chưa enrollment (client.keys dài 0 byte). Không được tắt TLS verification.

Đã chuẩn bị và kiểm thử local quy trình recovery: xoay cert/key Manager có CN/SAN IP <WAZUH_MANAGER_HOST_ONLY_IP>, backup chính xác chỉ root đọc và rollback, restart Manager một lần, lấy cert công khai mới và kiểm DER pin, recovery service Windows chưa enrollment có guard. Chủ dự án đã phê duyệt. Trạng thái live vẫn BLOCKED chờ chủ dự án chạy SSH/sudo và wrapper Administrator; chưa được tuyên bố heartbeat/production ingest hoặc tạo FIM event.

### Xác minh cert Manager live sau helper fail-closed — 2026-12-23 09:25 UTC

Manager hiện đã trình bày trên TCP/1515 cert SHA-256 <current-Manager-certificate-fingerprint>, CN/IP SAN khớp <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint bật; TLS 1.3 và hostname/IP verification PASS. Cert Windows stage còn là cert cũ <previous-Manager-certificate-fingerprint> Helper xoay cert từ chối do baseline fingerprint cũ không còn khớp; lượt chạy đó không thay cert/key/config hay restart. Không chạy lại rotation. Chuyển thẳng sang wrapper Agent với pin mới; heartbeat vẫn chưa được xác minh, production event chưa chạy.

### Bổ sung bằng chứng UFW và UAT — 2026-12-23 16:31 UTC

- Owner xác nhận UFW guest đang active và chỉ cho <WINDOWS_HOST_ONLY_IP> kết nối inbound tới guest <WAZUH_MANAGER_HOST_ONLY_IP> trên 22/55000/1514/1515; routed traffic bị tắt. Outbound mặc định vẫn allow, nên chưa tuyên bố chặn NAT egress.
- Agent và Manager đã có bằng chứng CA-verified/heartbeat PASS ở checkpoint trước; bằng chứng mới này chỉ xác nhận firewall đang cho phép đường host-only. Collector production vẫn disabled và chưa phát sinh alert thật.
- UAT hiện dùng được trên 5177/8014, được guard về đúng cyberlab_test / schema m12_test_164f760d21a644baa506437ee4b6ab8a / revision 20261221_03. Cặp 5175/8012 cũng đang listen nhưng chưa xác minh target nên không dùng.

### Cập nhật integrity Wazuh và trạng thái live — 2026-12-23 16:47 UTC

- **PASS:** gói DEB 4.14.11-1 đúng SHA-256 đã pin, chữ ký nhúng _gpgbuilder và hash của toàn bộ thành viên được xác minh bằng gpgv với Wazuh key fingerprint 0DCFCA5547B19D2A6099506096B3EE5F29111145. Ghi chú cũ “GPG verification NOT RUN” là trạng thái lịch sử, hiện đã được đóng; không cài lại/nâng cấp.
- **PASS:** Manager 4.14.11-1 đang active trên Ubuntu 24.04.5, 2 vCPU, 3.8 GiB RAM, khoảng 44 GiB trống ở volume chứa /var/ossec. Host còn 0.93 GiB RAM; không start VM mới. Host-only inbound UFW đã xác minh, nhưng NAT outbound vẫn mở.
- **PASS:** credential migration role đã được xoay sau khi một diagnostic lỗi in URL trong tool output. URL mới chỉ nằm trong backend/.env ignored; production và test migration login đều đạt, runtime cyberlab_app vẫn đạt. Không thay đổi dữ liệu/schema, revision production vẫn 20261221_03.
- **Còn mở:** 4.14.12 là patch mới hơn và 5.0.0 đã phát hành; không tìm thấy ngày EOL OSS công khai trong tài liệu đã xem. Không nâng cấp vì không nằm trong phạm vi được duyệt.
- Production Collector và security policy vẫn chưa bật. Một policy min rule level 5 có tác dụng toàn cục lên mọi alert mới từ level 5 trở lên; cần owner duyệt rõ trước event thật. Narrator, VM lifecycle và owner acceptance vẫn chưa hoàn tất.

## Collector restart execution handoff — 2026-12-23 17:17 UTC

- Owner approval remains valid for the single production event workflow. The Admin policy page is authenticated and shows zero policies. The worker still requires backend startup with `CYBERLAB_SECURITY_COLLECTOR_ENABLED=true`.
- The direct agent process-control action is denied. A guarded script is ready and passed Windows PowerShell 5.1 parsing plus a read-only `-WhatIf` preflight. Owner execution is the next required step; after PASS, continue with policy creation, one marker file and end-to-end verification. Do not open M15.

## SFTP mount ordering diagnosis — 2026-12-23 19:00 UTC

- **Resolved diagnosis:** the expected mount unit is enabled but inactive. The target is not mounted and does not expose `alerts.json`; the current-boot journal identifies an ordering cycle with `local-fs.target`. Manager-root alert output is present and JSON output is enabled.
- **Prepared fix:** corrected unit ordering and a guarded helper are in the working tree. Local 19-test and shell/PowerShell syntax checks pass. The helper does not start the mount or touch database state.
- **Remaining gate:** owner must run the helper at interactive Ubuntu sudo. Production source remains hidden. Even after unit repair, the source must not be mounted until the byte-zero historical catch-up risk is bounded and approved. Event chain remains **FAIL/not verified**; downstream assertions are **NOT RUN**.

## Wazuh live recheck — 2026-12-24 08:15 UTC

- Current read-only host checks show only the exact `CyberLab-Wazuh` VM running and TCP 22/1514/1515 reachable. At the time of verification, HEAD `c3c1554585bb5749aedff3c0e16c90c517811dbd` matched origin; the report-only changes in this checkpoint are not yet committed.
- The 19:35 UTC owner-UAT checkpoint supersedes the earlier 19:00 instruction to apply the mount-order helper: the corrected unit is recorded as applied and deliberately disabled/inactive. The current SFTP probe still cannot see the alert file.
- The owner-provided guest output confirms Manager JSON output and guest-root alert files. A direct read-only probe through the configured pinned SFTP reader still returns a missing-source sentinel: zero visible bytes, zero bytes read, and no initial-history skip. This confirms the chroot/source visibility gap; it does not prove the marker is present.
- The read-only cursor preflight remains blocked and `--apply` was not used. No production cursor, alert, incident, notification, policy, guest mount, service, network, or VM state was changed by this recheck. Historical catch-up and the genuine end-to-end event remain gated; M07–M14 is still **NOT READY**.

## Production service recovery — 2026-12-24 08:28 UTC

- The production backend/UI were not listening. The guarded `scripts/start.ps1` restored them on `127.0.0.1:8000/5173` after its read-only least-privilege database check passed. Process-only overrides disabled VM jobs, inventory sync, Wazuh Collector and metrics; `backend/.env` was not changed. API health/UI return 200; OpenAPI has 78 paths.
- A read-only production database check passed for `cyberlab/public`, role `cyberlab_app`, loopback and revision baseline `20261221_03`. Wazuh alert, linked incident and linked notification counts are zero. The checkpoint is `sftp-v3:source-not-created`, offset/file-size 0, `degraded/source_unavailable`, last updated 06:30 UTC. A current direct SFTP metadata probe succeeds but reports the alert file absent to the restricted reader; the current Collector process is disabled, so the stored error is not refreshed. No cursor or application data was changed.
- Wazuh API read-only inventory currently reports two active agents. Production services are available, but the Collector remains disabled until the historical cursor baseline is approved.

## Windows Agent duplicate-IP record resolved — 2026-12-24 16:43 UTC

- Owner's interactive, pinned-SSH, read-only Manager inventory lists only the local Manager and one disconnected Windows Agent at the host-only address. Filtered Manager log entries say the existing Windows Agent registration will not be removed because forced replacement is disabled. This identifies the existing record involved; no additional conflicting agent record appears in the listing.
- Wazuh 4.14 guidance says an already-enrolled endpoint must use its existing key; a replacement enrollment requires removal of the existing registration or a Manager force policy. The project intentionally keeps force disabled. Neither route was used: no Manager registration was deleted, no key was read/replaced, and no force setting was changed. See [Wazuh 4.14 enrollment troubleshooting](https://documentation.wazuh.com/4.14/user-manual/agent/agent-enrollment/troubleshooting.html) and [auth configuration](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/auth.html).
- A local diagnostic defect was also corrected: `Format-List` in the nested Windows diagnostic caused the saved wrapper output to contain PowerShell formatting records instead of fields. The script now emits stable non-secret `key=value` lines. Focused PowerShell regression passed; the existing ignored diagnostic artifact predates this correction and must not be treated as a fresh service-state snapshot.
- **BLOCKED:** current Windows Agent heartbeat remains disconnected. Before choosing a recovery, refresh the elevated read-only diagnostic with the corrected serializer and compare only safe identity/connection metadata. Do not enable force, delete the existing Agent record, clear `client.keys`, change the service or create a new FIM marker without a separately scoped decision. Existing event/UI evidence and the 3,835-byte source-tail limitation remain as documented above.

## Production cursor and source-tail recheck — 2026-12-24 17:00 UTC

- **PASS — read-only target/state:** `cyberlab/public`, runtime role `cyberlab_app`, server loopback. Snapshot remains 347 security alerts, 0 incidents, 0 notifications, and 0 enabled security policies.
- **PASS — cursor integrity:** checkpoint remains `healthy`, source generation matches, offset 19,218,693, source size 19,222,528, no gap, `initial_history_skipped=true`, and no pending-line state.
- **BLOCKED — incomplete source tail:** the source adapter read 3,835 bytes after the cursor; none form a complete newline-terminated JSON record, and the trailing bytes do not parse as a JSON object. No source or cursor mutation occurred. Do not skip or rewrite these bytes; wait for a valid append/recovery decision before another event.

## Read-only live continuation — 2026-12-24 18:19 UTC

- **PASS — current runtime and guest observation:** production API/UI (`127.0.0.1:8000/5173`) and guarded UAT API/UI (`127.0.0.1:8014/5177`) returned HTTP 200. VMware read-only inventory shows the exact `CyberLab-Wazuh` guest already running; it was not started or otherwise changed. One host sample showed 6.25 GiB available; this is a single sample, not a stability claim.
- **PASS — pinned guest read-only check:** `wazuh-manager` is active; `findmnt` confirms the restricted alerts view is mounted read-only, while `systemctl is-active` returned `inactive` for the expected mount unit. The source itself remains reachable through SFTP. Ubuntu 24.04.5 has about 44 GiB free on the root volume; NAT remains the default route and complete egress isolation is not established.
- **PASS — production target/cursor/source:** read-only query confirmed `cyberlab/public`, role `cyberlab_app`, loopback, 347 alerts, 0 incidents, 0 notifications, and 0 enabled policies. Cursor is healthy/no-gap, history-skipped, and aligned at EOF 19,222,528; a pinned SFTP read at that offset returned zero new bytes.
- **BLOCKED — Windows Agent:** Manager API still reports Agent 001 disconnected. The current PowerShell process is not elevated. No service, key, enrollment, registration, firewall, source, cursor, policy, database, or VM mutation was attempted.
- **PASS — local verifier regression:** the tracked HMAC helper now uses a base64-transported multiline Python verifier; its focused PowerShell safety/parse test and the elevated-diagnostic test both pass. The owner-provided syntax-error output did not produce a live `KEY_MATCH`; no live key comparison is claimed.
- **BLOCKED — interactive browser refresh:** the Chrome window failed activation twice after refreshing the returned window handle. No navigation, login, form submission, or UAT assertion occurred in this refresh. Previously dated Browser PASS evidence remains unchanged.
- **NOT RUN:** a new post-cursor FIM event, event-specific incident/notification chain, local production CSV file-save confirmation, Narrator speech, and app-mediated VM lifecycle. Do not reuse the earlier one-event approval for a second production marker or re-enable the broad policy without a new scoped approval. M07–M14 remains **NOT READY**.

## Đính chính thời điểm policy tác động — 2026-12-24 18:31 UTC

- Audit DB production chỉ đọc xác nhận policy 1 (`min_rule_level=5`, `auto_incident=true`) được tạo lúc 2026-12-23 17:23:52 UTC và trường `enabled` đổi lúc 17:28:15 UTC. Trạng thái hiện tại là tắt, không có cập nhật policy audit nào sau đó.
- Alert FIM thật bản ghi 145 (rule 554, level 5, medium) phát sinh lúc 2026-12-24 09:23:34.963 UTC và được tiếp nhận lúc 09:23:37.103759 UTC, sau khi policy đã tắt. Alert không có incident tự động liên kết.
- Điều này giải thích số incident/notification bằng 0 và đính chính cách hiểu mơ hồ trước đó rằng policy “bị tắt sau bài test”. Đây không phải bằng chứng lỗi collector hay dịch vụ incident.
- Không thay đổi bản ghi production hoặc nguồn Wazuh. Muốn trình diễn incident tự động sau này, endpoint phải kết nối lại và owner phải duyệt một lượt policy/event giới hạn mới (phê duyệt một sự kiện trước đã dùng), hoặc duyệt riêng tính năng/migration policy có giới hạn phạm vi.

## Agent transport gap — kiểm tra mới nhất

- Host xác nhận `WazuhSvc` đang chạy, XML/scope hợp lệ, TCP/1515 tới Manager mở nhưng TCP/1514 thất bại; Agent log ghi duplicate-IP enrollment và mất kết nối.
- Guest read-only xác nhận Manager service active, process `wazuh-remoted` tồn tại và listener 1514; TCP loopback probe thất bại. Không có sudo trong SSH batch nên chưa thể xác minh trạng thái nội bộ, firewall hiện hành hoặc log root.
- **BLOCKED:** Agent 001 chưa kết nối; chưa thay key/registration hoặc restart service. Phải xác minh và khôi phục transport trước khi tiếp tục event chain thật.

## Continuation — 2026-12-24 23:46 UTC

- **PASS — HMAC identity:** owner-run corrected verifier returned `KEY_MATCH=PASS`; Agent ID/name/key match the Manager record. No identity or registration mutation occurred.
- **PASS — least-privilege boundary:** Collector-role `GET /manager/status` is denied with HTTP 403; no API role expansion was made. Read-only daemon/UFW/log details still require guest sudo.
- **BLOCKED — transport:** no new authenticated heartbeat is evidenced; the last verified host probes show TCP/1515 reachable and TCP/1514 failing. The key match rules out a Manager/Windows key mismatch but does not repair the transport.
- **NOT RUN — Browser UAT continuation:** UAT is reachable on loopback and its current tab is at `/login`; no authenticated assertions were run in this continuation. Owner sign-in is needed to proceed.
- One host resource snapshot showed 5.69 GiB available, 32% CPU load and 111.44 GiB free on D:. The exact `CyberLab-Wazuh` VM was already running; no VM start/stop action occurred. M07–M14 remains **NOT READY**.

## Listener queue read-only recheck — 2026-12-24 23:51 UTC

- Windows Agent service remains Running; TCP/1514 fails from host and TCP/1515 succeeds. Guest `wazuh-manager` is active.
- Pinned SSH `ss -lnt` reported 1514 Recv-Q 129 / Send-Q 128; state-filtered established and SYN-RECV counts were zero, and `wazuh-remoted` was present. Treat this only as a clue; root-level recent Manager logs are needed to diagnose it.
- No service, firewall, network, registration, source, cursor, policy, database, or VM state was changed.

## Production cursor preflight — 2026-12-24 23:55 UTC

- Guarded read-only query confirmed production `cyberlab/public`, runtime `cyberlab_app`, loopback. Counts remain 347 alerts, 0 incidents, 0 notifications, 0 enabled policies.
- Cursor is healthy and generation-matched at EOF `19,222,528`; history is skipped, gap and pending bytes are false/zero. SFTP returned zero new bytes. No source or production state was modified.

## Interactive UAT continuation — 2026-12-25 01:56 UTC

- Guarded UAT startup confirmed `cyberlab_test` / `m12_test_164f760d21a644baa506437ee4b6ab8a` / `20261221_03`; runtime is non-superuser. Collector and job workers were disabled.
- Admin Dashboard and Notification Center were exercised in the browser; live updates connected, one unread Medium notification appeared, and closing the panel preserved unread status.
- Local `cyberlab-alerts.csv` download succeeded and the UAT Audit page recorded `report.export` success with 2,408 rows. This is UAT data, not live production evidence. The production cursor remains at EOF with no fresh event; the Wazuh acceptance gate is still open.

## Kiểm tra lại guarded guest-start — 2026-12-25 04:14 UTC

- **BLOCKED — Wazuh/guest live:** helper khởi động đúng VM do owner chạy đã dừng ở cổng RAM khả dụng 4 GiB, trước lệnh `vmrun start`. Output không có số RAM từng mẫu. Không đổi power state guest, service, database, cursor, policy, source, network hoặc firewall.
- Bằng chứng cursor production lúc 04:10 UTC vẫn healthy/no-gap tại EOF `19,222,528`, không có byte source mới; nghiệm thu event production downstream vẫn NOT RUN.
- Bằng chứng UAT Dashboard/Notification/CSV cô lập trước đó vẫn PASS và không chạy lại. Narrator, VM lifecycle qua ứng dụng, event chain production và owner acceptance còn thiếu; M07–M14 vẫn **NOT READY**.

## Xác minh chỉ đọc sau khi guest sẵn sàng — 2026-12-25 04:25 UTC

- **PASS — guest/Manager:** đúng VM `CyberLab-Wazuh` đang chạy; pinned SSH xác nhận Ubuntu 24.04.5, Wazuh Manager 4.14.11-1 active. Guest có 3.1 GiB RAM available, root volume còn 44 GiB. NAT vẫn là default route.
- **FAIL — Agent transport:** Agent `cyberlab-windows-host` disconnected; TCP/1514 listener queue `129/128`. Chưa có root log để xác định nguyên nhân; không restart hoặc chỉnh Manager.
- **PASS — DB/cursor chỉ đọc:** production target `cyberlab/public`, 347 alerts và không có incident/notification/policy đang bật; cursor healthy/no-gap ở EOF `19,222,528` và source không có byte mới.
- **PASS — runtime:** production và UAT loopback surfaces trả 200; UAT đúng `cyberlab_test` và revision `20261221_03`, Collector/workers tắt. Production background workers cũng tắt ở tiến trình hiện tại.
- Event chain thật mới, Narrator, VM lifecycle qua ứng dụng và owner acceptance vẫn open. M07–M14 chưa READY; M15 chưa mở.

## Owner-run Agent transport diagnostic — 2026-12-25 04:31 UTC

- Owner-run sudo read-only output confirms required Wazuh Manager daemons are running and the recent systemd warning/error journal is empty. `wazuh-remoted` still listens on host-only TCP/1514 with kernel accept queue `129/128`; authd is listening on TCP/1515.
- The Manager log repeatedly rejects automatic enrollment for existing Agent 001/IP because force replacement is disabled; it explicitly keeps the old record. Windows elevated diagnostic reports `WazuhSvc=Running`, `AgentStateStatus=disconnected`, valid XML and approved FIM scope. The previously verified HMAC match remains PASS. Windows log has both duplicate-IP enrollment rejection and TCP/1514 connection timeouts.
- **FAIL/BLOCKED:** this establishes repeated rejected auto-enrollment and a saturated 1514 listener, but not why `wazuh-remoted` is not draining its TCP accept queue. No force, deletion, key rotation, restart, configuration or firewall change was made. Do not create another event until a connected heartbeat and safe source tail are verified.
- Wazuh 4.14 reference says the agent enrollment `enabled` setting controls enrollment, and Manager force settings can replace an existing record. Any change must preserve Agent 001 and its matching key. Treat Wazuh internal `remote queue_size` separately from the OS TCP listen backlog; no queue tuning is justified by the present evidence.
## Collector generation-gap fail-closed fix — 2026-12-25 09:13 UTC

- **GAP-10 — FAIL / data-integrity regression confirmed:** production held 8,336 authentic Wazuh alerts at the latest snapshot: 7,989 associated with the newly observed source generation and 347 with the previous generation. The prior Collector detected rotation but still ingested the new generation from byte zero. No new-generation syscheck event was present. This historical import was unintended; rows were preserved and were not fabricated.
- **GAP-10 — BLOCKED / checkpoint recovery:** checkpoint remains gap=true, with the prior generation/offset 7,493,750; source size at the read-only snapshot was 7,500,416. Cursor apply did not run because its existing-data sentinel correctly rejects the non-empty production state. No reset, delete, re-import, source modification or migration was performed.
- **GAP-10 — PASS / guard correction:** local code now records generation discontinuity without advancing the old cursor, blocks source reads while the persisted gap remains, and rejects direct batch persistence across a gap. Isolated PostgreSQL regression subset: 18 passed, 22 deselected; Ruff and diff checks passed.
- **GAP-11/GAP-13 — NOT RUN:** no new FIM marker was produced; incidents, notifications and enabled policy count remain zero. Event-specific production Dashboard/CSV evidence is not available.
- **GAP-12 — NOT RUN:** the UAT tab was observed on /login; no authenticated Browser UAT or Narrator speech assertion ran in this continuation.
- **GAP-14 — PASS:** the previously verified production inventory contains five VMs, five assets and five links; the app-mediated asset link was already recorded. No lifecycle action was issued.
- Overall M07–M14 remains NOT READY. M03–M06 remain accepted; M15 is unopened.
## Collector paused; non-destructive rebaseline dry-run — 2026-12-25 09:25 UTC

- **GAP-10 — PASS:** guarded helper paused the production Collector, verified cyberlab/public + cyberlab_app + loopback, and health remained HTTP 200.
- **GAP-10 — PASS, read-only:** the dedicated gap-rebaseline preflight confirmed checkpoint/source guards and two matching metadata reads. It reported 8,336 alerts and 2 quarantine rows preserved and EOF 7,512,427. No checkpoint/data write occurred.
- **BLOCKED — apply:** source size advanced from an earlier dry-run EOF of 7,505,012. Apply must rerun the stable-EOF check under the Collector advisory lock, and requires a fresh verified backup plus owner approval. The apply path preserves all alerts/quarantine rows.
- No incident, notification, policy, marker, migration, VM or network change occurred.


## Revalidation after owner UAT sign-in — 2026-12-25 09:37 UTC

- **GAP-10 — PASS, read-only preflight:** production target remains `cyberlab/public`, runtime role `cyberlab_app`, loopback. Collector flag is disabled. The latest `--rebaseline-after-gap` run returned READY with `apply=false`, preserving 8,336 alert rows and 2 quarantine rows; stable EOF for that run was 7,540,972. A prior metadata pair saw 7,537,404, so the source advanced between separate checks. The apply path must acquire the Collector advisory lock and revalidate immediately before changing the checkpoint.
- **GAP-10 — PASS, backup readiness:** a fresh local Git-ignored custom-format dump was verified with 387 `pg_restore --list` entries, 1,000,855 bytes and SHA-256 `d9a02df60aa931470d9f1ca19e05f82dab24c15da418afc0d0291ab0c438eea0`. No restore or database write occurred.
- **GAP-11 — PASS, Agent status only:** CA-verified Manager API reports Windows Agent 001 active. This does not prove a new FIM event or its downstream processing.
- **GAP-12 — PASS, partial UAT:** guarded read-only target is `cyberlab_test` / schema `m12_test_164f760d21a644baa506437ee4b6ab8a` / revision `20261221_03`; user is signed in and Dashboard renders. No prior PASS assertions were repeated; dashboard records are isolated UAT data.
- **BLOCKED:** owner approval is still needed for the checkpoint-only rebaseline. No apply, event, policy, incident, production CSV, Narrator or VM lifecycle operation occurred. M07–M14 remains NOT READY.


## Production VM linkage read-only snapshot — 2026-12-25 09:45 UTC

- **GAP-14 — PASS, inventory/linkage only:** read-only production query found five non-archived VMs and five VM-asset links. State totals are one running, three stopped, one suspended; no persisted observation is stale.
- **NOT RUN — lifecycle:** no app or CLI power action was issued. Owner-selected VM/action and the active goal's resource gate remain required before lifecycle acceptance.

## Active-goal refresh — 2026-12-25 11:14 UTC

- **PASS — production/Wazuh read-only:** PostgreSQL head `20261221_03`; production counts 8,967 alerts / 1 incident / 1 notification / 0 enabled policies. Windows Agent 001 is active. The read-only cursor is healthy/no-gap at EOF `8,150,949`, with zero pending bytes and no source tail after the cursor.
- **PASS — guest and inbound host-only boundary:** pinned SSH confirms Ubuntu 24.04.5, 2 vCPU, 3.8 GiB RAM, 55 GiB root LV with about 43 GiB free, Manager 4.14.11-1, and read-only alerts mount. Owner-provided UFW evidence confirms host-only scoped inbound rules; NAT remains default route and outbound isolation is not proven.
- **PASS — isolated UAT:** 390px responsive layout and notification Escape/focus restoration were verified without writes. Narrator speech remains NOT RUN because no usable Narrator window/audio capture was available.
- **BLOCKED — lifecycle acceptance:** no exact non-vulnerable VM/action is selected; latest host RAM sample was 2.58 GiB, below the current goal's stable ≥4 GiB/three-sample gate for starting a guest. No lifecycle operation occurred.
- **Overall:** M07–M14 remains **NOT READY**; M03–M06 accepted; M15 unopened. No production write, migration, network edit, package upgrade or VM power change occurred.

## Latest read-only verification — 2026-12-25 11:23 UTC

- **PASS:** production preflight transaction is read-only and confirms `cyberlab/public`, loopback and `cyberlab_app`. Counts are 8,979 alerts / 1 incident / 1 notification / 0 enabled policies. Cursor remains healthy/no-gap/history-skipped at EOF `8,161,940`, pending 0, no newer source bytes.
- **PASS:** direct CA-verified Manager API lists Windows Agent 001 active through `11:23:00Z`; Manager package `4.14.11-1` is active over strict pinned SSH and source view is `ro`.
- **OPEN:** aggregate alerts increased, but this sample did not independently classify those records as FIM; no new marker or policy was created. App-mediated lifecycle and Narrator speech remain NOT RUN. Host RAM is 2.71 GiB in one sample, below the active start gate.

## Collector catch-up verified — 2026-12-25 11:24 UTC

- **PASS:** two valid source records were observed after the cursor; five seconds later the already-running Collector had advanced to the new EOF and no bytes remained. Alert total moved from 8,982 to 8,985.
- **PASS — classification:** latest 12 alert metadata rows were Manager agent `000`, rules `5501/5502/5715`; `syscheck` count 0. The increase is real Manager status telemetry, not a new FIM event. No payloads were selected and no explicit marker/policy/DB write was issued; the background Collector persisted source records as designed.
- Lifecycle and Narrator remain open; the host has not met the RAM start gate.
