## 2027-01-02 — xác minh production UI, Alert 9081 và inventory live

- **PASS — live Dashboard/deep link:** production Admin Dashboard trả 9.083 `security_event`, 4 `system_status`, 0 `unclassified` (9.087 Wazuh records tổng); nguồn đang degraded. Nút “View Security events” mở `/alerts?event_category=security_event` và bộ lọc được khôi phục.
- **PASS — Alert/CSV/Audit:** Alert 9081 là rule 554, severity medium, category `security_event`, mô tả “File added to the system.” CSV lọc security-event + medium tải 42 dòng và có Alert 9081; PostgreSQL ghi `report.export` thành công, 42 dòng. Alert 9081 hiện chưa có incident/notification links; không gán downstream chain cho event này.
- **PASS — inventory live:** `Refresh providers` hoàn tất qua CyberLab UI; 5 VM, 1 running (`CyberLab-Wazuh`), 4 stopped; VMware và VirtualBox đều available; 5 asset links. Không đổi power state trong refresh.
- **BLOCKED — Wazuh source/cursor:** Collector đã pause an toàn, Manager API 4.14.11 và Windows Agent active. Snapshot guest mới xác nhận source `alerts.json` 104.202 byte, nhưng bind target không mounted và SFTP target không có file. Checkpoint `degraded/source_unavailable`, offset/observed 72.459, gap false, không partial; không `--apply`, không bật Collector, không tạo event/policy.
- **PASS — recovery implementation:** thêm rebaseline an toàn cho `degraded/source_unavailable`, có giữ số alert/quarantine, two-read EOF stability và advisory lock. Toàn bộ PostgreSQL M07 security regression 49/49 PASS trên `cyberlab_test`; Ruff/MyPy PASS; production chưa apply.
- **PASS — demo handover:** cập nhật `docs/reports/m11-m14/DEMO-SCRIPT.md` theo Dashboard, Alert 9081/CSV/audit, inventory và giới hạn Wazuh/Simulation live hiện tại.
- **Bước kế tiếp — live mount:** bật lại mount `ro` đã được owner duyệt, xác nhận target metadata rồi chạy mode `--rebaseline-after-source-unavailable` read-only.

## 2027-01-02 — Dashboard category breakdown và deep links

- **PASS — implementation:** `/api/v1/dashboard` trả counts riêng cho `security_event`, `system_status`, `unclassified`; quyền summary bị giới hạn thì category counts cũng trả `null`. Dashboard nói rõ severity/ngày là tổng Wazuh event và có link lọc trực tiếp sang Alerts.
- **PASS — isolated regression:** PostgreSQL targeted dashboard/classifier tests 5/5 trên test schema; frontend 70/70; ESLint, strict typecheck, Vite build 1,622 modules, Ruff và MyPy PASS.
- **PASS — runtime:** Controlled project restart qua database target/least-privilege guard; health `ok`, UI HTTP 200, OpenAPI có `DashboardAlerts.by_category`; listener giữ loopback `127.0.0.1`.
- **PASS — live authenticated Dashboard:** owner session verified real category counts and category deep link; details are in `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.

## 2027-01-02 — sửa phân loại sự kiện Wazuh

- Đính chính: các rule `5501/5502/5715` là PAM/SSH authentication hoặc session events, không phải Wazuh service status; rule `554` có `syscheck` groups là FIM evidence.
- **PASS — implementation/regression:** API và CSV trả/truy vấn `event_category`; Alerts và Reports có filter. Chỉ metadata rule/group allowlist nhận `system_status`/`security_event`; trường hợp khác giữ `unclassified`. PostgreSQL targeted tests 5/5 trên `cyberlab_test`, frontend 68/68, lint/typecheck/build, Ruff và MyPy PASS.
- **PASS — production read-only/runtime:** `scripts/start.ps1` target guard qua trên `cyberlab/public`/`cyberlab_app`, loopback. Category aggregate: 9,083 security events, 4 system-status rows; rules 502/503 là status, 5501/5502/5715 là PAM/SSH auth/session, rule 554 là FIM. Health `ok`, OpenAPI có filter, UI 200. Không migration, policy change hoặc manual/fixture production DB write; preconfigured Collector tiếp tục normal ingestion.
- **NOT RUN — authenticated browser:** source runtime đã đồng bộ nhưng click-through `/alerts` và CSV cần Admin session trên production port 5173. Không dùng UAT fixture làm production evidence.

## 2026-12-28 — kiểm tra đường lab liên-hypervisor

- Đã thử và rollback an toàn cấu hình NIC phụ của Kali để nối vào VMware VMnet1. VirtualBox không nhận VMnet1 là interface bridge; cấu hình sau rollback vẫn giữ NIC host-only chính và NAT cable-off như trước.
- Kết luận: chưa có đường host-only chung đã xác minh giữa Kali và Ubuntu target. Windows desktop/guest console hiện khóa hoặc không truy cập được; chưa cài Agent, chưa thay firewall/routing và chưa chạy Simulation thật. M07–M14 vẫn chờ nghiệm thu.

## 2026-12-27 17:35 UTC — kiểm thử lifecycle thật và sửa timeout

- **PASS — live Start:** từ trang Virtual machines, job thật `50a3d918` trên Ubuntu 64-bit được VMware xác nhận `stopped → running` trong 18 giây.
- **Lỗi tìm thấy khi Restart thật:** `vmrun stop soft` được dispatch nhưng timeout bởi giới hạn mặc định 8 giây; provider refresh sau đó xác nhận VM đã stopped. Job `2e6b2691` không được báo success, được đóng unconfirmed qua endpoint mới, audit `vm.job.resolve_unconfirmed` ghi `completion_confirmed=false`. Không retry.
- **Đã sửa mã và triển khai:** timeout 30 giây áp dụng thống nhất cho start/shutdown/suspend/resume của VMware và VirtualBox; graceful restart vẫn đòi quan sát stopped rõ ràng trước khi start. M04 adapter tests 43/43 PASS; full backend 192 passed + 13 subtests, Ruff và MyPy 119 files PASS. Controlled restart thành công; health 200 và unauthenticated `/auth/me` 401 đúng thiết kế. Browser UAT còn ở màn hình sign-in; live Restart retest chờ owner đăng nhập lại, không tự động nhập credentials.
- **Wazuh runtime đang BLOCKED:** VMware read-only inventory có 0 VM đang chạy; Collector phát `source_error` liên tiếp. Đã thử script được duyệt để bật đúng `CyberLab-Wazuh`, nhưng nó trả `Administrator_required`; không khởi động guest hoặc thay đổi VM/network nào.
- Các VM khác và Wazuh Manager không bị thay đổi; không chạy lệnh trong guest. Không đổi cấu hình mạng hoặc database schema.

## 2026-12-27 17:10 UTC — VM job recovery được triển khai

- **Đã triển khai:** job `uncertain` có thể được người có `vm:operate` đóng thành `failed/unconfirmed` sau khi provider sẵn sàng và VM có trạng thái cụ thể được refresh sau thời điểm job kết thúc. API không suy ra success, không retry, không phát lệnh hypervisor; lưu audit riêng và giải phóng unique active-job lock.
- **UI/API:** endpoint mới yêu cầu Origin/CSRF và acknowledgement literal; UI hiện provider availability và chỉ mở nút sau quan sát mới, cụ thể, còn hạn 2 phút. Không cần schema migration.
- **Targeted checks:** PostgreSQL test isolated 1/1 PASS; frontend suite 63/63 PASS; lint, full JSX/TypeScript typecheck và build 1,621 modules PASS.
- **Regression:** backend 192 passed + 13 subtests; frontend 63/63; ESLint, strict typecheck, Vite build 1,621 modules, Ruff và MyPy 119 files PASS. Full run đầu tiên phát hiện bootstrap HTTP test tranh advisory lock với Collector production; test nay tắt job, inventory, Collector và metrics workers trong app probe. Full run thứ hai PASS; Collector production không bị dừng hoặc thay đổi.
- **Live state:** production inventory có 5 VM; link thật cho Wazuh Agent 001 → Windows host asset #6 và Manager Agent 000 → CyberLab-Wazuh asset #5 đã được lưu và audit. Không có VM power action hoặc migration trong lượt này. Job uncertain cũ vẫn chưa được đóng trong production; live VM lifecycle cần owner chọn VM/action.

## 2026-12-27 16:33 UTC — đo latency bằng evidence đã lưu

- **PASS — Simulation latency:** correlated result dùng timestamp UTC trong DB; session-start → alert-event và alert-event → Notification row sớm nhất. API từ chối latency correlated do client tự gửi. Thiếu/naive/negative interval vẫn Unknown/null. PostgreSQL regression cô lập 1/1 và frontend Simulation regression 3/3 PASS; Ruff/Mypy PASS.
- Nhãn giao diện chỉ ra rõ mốc đầu/cuối, không gọi timestamp tạo notification là thời điểm browser nhận thông báo.
- **PASS — regression/runtime:** backend 191 tests + 13 subtests; frontend 62/62; lint, typecheck, 1,620-module build, Ruff và MyPy PASS. Sau controlled restart, health=`ok`, OpenAPI có suggestion/confirm routes và Vite đang phục vụ nhãn latency mới.
- Read-only runtime config hiện thấy `CYBERLAB_JOB_WORKER_ENABLED=true`; production `vm_jobs` có `succeeded=1`, `uncertain=1`, không có `queued/running` tại snapshot này. Không có power action nào được gửi.
- **Còn mở:** live Simulation evidence chưa ghi vào production; live VM job chưa thực hiện vì cần chọn VM/action cụ thể; Linux target có Agent và mạng lab được cô lập hoàn toàn chưa được nghiệm thu. M03–M06 ACCEPTED; M07–M14 chờ nghiệm thu; M15 chưa mở.

## 2026-12-27 16:08 UTC — hoàn thiện luồng bảo mật lõi

- **PASS — production Wazuh:** Manager và Agent 001 active. Sau lần Manager khởi động làm đổi generation, cursor đã rebaseline tới EOF theo phê duyệt; không đọc lại lịch sử. `cyberlab/public` giữ nguyên 9,019 alert/2 quarantine tại thời điểm apply; Collector nhập 16 alert thật phát sinh sau EOF và hiện healthy/no-gap.
- **PASS — genuine FIM chain:** marker lành tính được tạo đúng scope đã duyệt. Alert 9039, rule 554, severity medium được lưu; policy tạm id 2 tạo incident 2, một notification và một audit success; policy đã tắt lại, hiện 0 policy bật.
- **PASS — Simulation core:** thêm gợi ý chỉ khi thời gian và asset identity khớp; manager xác nhận mới được liên kết; `correlated_alert` bị từ chối khi chưa có linked confirmed alert. PostgreSQL integration test 1/1, frontend Simulation test 3/3 và frontend typecheck PASS.
- **PASS — owner Browser UAT:** owner xác nhận Narrator đọc nhãn Notifications và focus quay lại nút sau Escape.
- Production UI/API health HTTP 200; OpenAPI chứa hai route mới. Full regression: backend `190 passed + 13 subtests`, frontend `62/62`, lint, full JSX/TS typecheck, production build (1,620 modules), Ruff và MyPy PASS. Không migrate hay ghi fixture vào production DB. Commit `a81a693b00055b40c9178e9d349b9e3740f5be1d` đã push lên `origin/feature/final-live-integration`; không merge `main`. VMware/VirtualBox power state chưa đổi, VM job worker tắt và Collector bật.
- M07–M14 chưa được owner nghiệm thu; M03–M06 vẫn ACCEPTED; M15 chưa mở.

## 2026-12-25 11:01 UTC — UFW và runtime sau Manager restart

- **PASS — owner screenshot:** Manager active, TCP/1514 host-only `0/128`; UFW active với deny inbound, allow outbound, forwarding disabled và đúng bốn rule inbound host-only TCP/22/55000/1514/1515.
- **PASS — runtime read-only:** `cyberlab/public`, `cyberlab_app`, loopback; Agent 001 active; cursor healthy/no-gap tại EOF `8,142,684`, pending 0. Production/UAT UI và API HTTP 200.
- Alert count 8,958, tăng 9 so với snapshot 10:52; 1 incident, 1 notification, 0 enabled policies. Không gọi snapshot mới là quiet-window.
- Egress isolation còn chưa xác minh (outbound allow + default route VMware NAT). RAM không còn là gate theo chỉ đạo owner; thao tác VM vẫn cần owner chọn chính xác VM/action. Narrator và owner acceptance còn mở; M07–M14 **NOT READY**, M15 chưa mở.

## 2026-12-25 10:52 UTC — production DB/Collector recheck

- **PASS — DB guard/head:** read-only connection confirms `cyberlab/public`, `cyberlab_app`, loopback; `db_migrate --target app --verify-head` reports `20261221_03`.
- **PASS — Collector/Agent:** checkpoint healthy, no gap, history skipped, pending bytes 0; Windows Agent 001 active with latest keepalive at 10:51:20 UTC.
- **PASS — no recent ingestion churn:** 8,949 production alerts remained unchanged across two read-only snapshots 35 seconds apart; no new DB row was produced in that interval.
- Existing live lifecycle/RAM, UFW active-rule verification, full NAT egress isolation, Narrator speech and owner-acceptance gates remain open; no migration or infrastructure change.

## 2026-12-25 10:47 UTC — xác minh guest và boundary mạng

- **PASS — read-only guest/SSH:** Ubuntu Server 24.04.5 LTS, Manager active, 2 vCPU, 3.8 GiB guest RAM, 43 GiB free trên volume chứa `/var/ossec`; SSH host key pin khớp identity đã review.
- **PASS — host-only/NAT probes:** TCP 22/1514/1515/55000 truy cập được qua host-only và đều thất bại qua địa chỉ NAT của guest. Alert mount hiện `ro`. 1514/55000 bind host-only; 1515/22 bind wildcard.
- **PARTIAL — network isolation:** UFW defaults đọc được là DROP inbound/ACCEPT outbound/DROP forwarding; active rules/status chưa đọc được vì cần sudo tương tác. Guest còn NAT default route, nên full egress isolation không PASS; không thay route/firewall.
- **BLOCKED — VM lifecycle:** RAM host hiện 2.54 GiB, dưới ngưỡng ≥4 GiB ổn định; chưa có exact VM/action được owner chọn. Không tạo job. UAT và production liveness vẫn PASS.

## 2026-12-25 10:36 UTC — Browser UAT và điều kiện lifecycle còn lại

- **PASS — liveness:** production UI/API `5173/8000` và isolated UAT UI/API `5177/8014` đều HTTP 200. UAT Dashboard đang mở trong `cyberlab_test`; chỉ kiểm tra hiển thị, không ghi dữ liệu.
- **BLOCKED — live VM lifecycle:** host preflight một mẫu cho thấy RAM trống 2.41 GiB, thấp hơn điều kiện ≥4 GiB ổn định của goal; chưa có VM/action cụ thể được owner chọn. Không tạo job hoặc đổi power state. Cần chọn VM/action, sau đó đạt ngưỡng RAM qua ba mẫu và chạy action có xác nhận qua app.
- **NOT RUN — Narrator:** không có đầu ra lời đọc thực tế; accessibility tree không được tính là bằng chứng screen-reader. Owner cần nghe và xác nhận focus/name của heading, nút Notifications và panel trên UAT.
- **Git:** checkpoint `cd4e94060e894bd6085feb2a2702d7d42632429a` đã push; working tree sạch, feature branch khớp origin. `main` vẫn phân kỳ (feature ahead 23, behind 2); không merge/rebase.
- M07–M14 vẫn **NOT READY**; owner acceptance chưa có. M03–M06 **ACCEPTED**; M15 chưa mở.

## 2026-12-25 10:32 UTC — Wazuh production event chain qua browser

- **PASS — live event chain:** alert thật `8521` (rule 554, FIM `added`, Agent `cyberlab-windows-host`) hiện trong production Alerts, Incident #1 liên kết Alert #8521, Notification Center có thông báo medium chưa đọc, Audit detail hiển thị `alert_id=8521`, và CSV Medium tải được 39 dòng, bao gồm Alert #8521 đúng một lần. `report.export` audit success; file 5,763 bytes, SHA-256 `816513DDAF302D4ABC10BA0D37630037B0EE1C7132129031E15CA48C7C84BCA8`. Notification không bị đánh dấu đã đọc.
- **PASS — cursor/runtime:** target `cyberlab/public`, `cyberlab_app`, loopback; revision vẫn `20261221_03`; Collector bật, API health `ok`, Agent active; cursor healthy/no-gap tại `8,125,234`, pending 0.
- **FIX/PASS — Collector SSH churn:** SFTP session được tái dùng thay vì login mỗi 3 giây. Targeted tests: parser/SFTP 37/37; M07 PostgreSQL 43/43 trên test schema; Ruff/Mypy PASS. Sau controlled restart, hai read-only DB snapshots cách 35 giây đều có 8,939 alerts và snapshot mới không có alert trong 45 giây gần nhất.
- **Browser scope:** UAT `5177` remains a distinct test session; production proof came from authenticated `5173`. Narrator speech chưa chạy; app-mediated VM lifecycle và owner acceptance chưa hoàn tất.
- Không migrate database, không cài/nâng Wazuh, không đổi network/firewall hoặc VM power. Git ở HEAD `dd2bd4859426786cec08b854fda1cc0241e7d8d2`; 18 paths đang modified, không staged/commit/push trong checkpoint này.
- M03–M06 giữ **ACCEPTED**; M07–M14 vẫn **NOT READY**; M15 chưa mở.

## 2026-12-25 08:47 UTC — đồng bộ đủ năm VM và liên kết asset production

- **PASS — runtime reload:** `.env` đã có root VM mới nhưng backend production chạy từ trước khi cấu hình đó được lưu. Restart đúng process API/frontend được PID tracker quản lý bằng `scripts\stop.ps1` và `scripts\start.ps1`; health `8000` trả `ok`, UI `5173` trả HTTP 200.
- **PASS — discovery và persist:** discovery sau restart hoàn tất 4 VMware + 1 VirtualBox; Admin làm mới provider trong `/vms`, production có 5 VM. `CyberLab-Wazuh` được quan sát running; 3 VM VMware còn lại stopped; Kali suspended.
- **PASS — asset link:** Admin tạo Asset #5 từ record `CyberLab-Wazuh`; UI xác nhận association đến đúng VM. Read-only guard sau ghi xác nhận `cyberlab/public`, `cyberlab_app`, loopback và 5 VM/5 asset/5 link. Audit ghi `inventory.sync`, `assets.create_from_vm`, `inventory.vm_asset.link` thành công.
- Hostname/IP của asset giữ unknown vì chưa probe guest identity. Không chạy lifecycle action hoặc migration; còn một VM job `uncertain` lịch sử nhưng không có job queued/running lúc restart.
- M07–M14 vẫn **NOT READY** vì event-specific Wazuh downstream, CSV lưu cục bộ, Narrator, lifecycle app-mediated theo VM/action owner chọn và owner acceptance còn mở. M03–M06 **ACCEPTED**; M15 chưa mở.

## 2026-12-25 08:31 UTC — phát hiện VM thứ năm chưa đồng bộ production

- **PASS — provider discovery chỉ đọc:** VMware báo inventory complete với 4 VM; VirtualBox complete với 1 VM. `CyberLab-Wazuh` đang Running, CentOS/Ubuntu/Metasploitable2 đang Stopped, Kali VirtualBox Suspended.
- **PASS — DB guard:** production vẫn là `cyberlab/public` qua loopback bằng `cyberlab_app`; có 4 VM records và cả 4 đã liên kết asset.
- **GAP — VM thứ năm:** provider xác nhận `CyberLab-Wazuh` thật nhưng production table chưa có row cho máy này. Vì chưa đồng bộ row nên cũng chưa có VM-asset link thứ năm. Lượt này chỉ discovery/SQL read-only; không gọi provider sync, không tạo asset, không đổi power state.
- Để đồng bộ đúng qua API được RBAC bảo vệ và tạo/link asset, cần phiên Admin production. Không dùng SQL trực tiếp để bỏ qua audit. Wazuh incident/notification, cursor gap, Narrator, VM lifecycle owner-gate và owner acceptance vẫn mở; M07–M14 **NOT READY**.

## 2026-12-25 08:23 UTC — recheck Wazuh và event FIM đã lưu

- **PASS — production guard/liveness:** read-only truy vấn xác nhận `cyberlab/public`, `cyberlab_app`, loopback; 6.401 alert, 0 incident, 0 notification, 0 policy bật. API `8000/health` trả `ok`, UI `5173` trả HTTP 200. Manager API báo hai agent active; Windows Agent last seen `08:17:14Z`.
- **PASS — alert thật đã lưu:** alert 145/146 được xác nhận là syscheck do `cyberlab-windows-host`, khớp marker benign đã duyệt; rule 554 level 5 và rule 550 level 7. Đây là bằng chứng upstream alert persistence; chưa chứng minh incident, notification, audit event chi tiết hoặc CSV tương ứng.
- **BLOCKED — integrity/cursor:** checkpoint vẫn `gap=true`, `initial_history_skipped=true`, offset/observed `5,675,906`; nguồn cùng generation có 2.819 byte mới, 3 record hoàn chỉnh hợp lệ và không có tail dở dang. Read-only `wazuh_cursor.py --skip-existing-history` bị guard từ chối vì checkpoint/alert table không còn là sentinel rỗng. Không chạy `--apply`, không reset cursor, không stop/restart Collector và không ghi production.
- **Còn mở:** event-specific incident/notification/audit/CSV trên UI và tải CSV về máy; Narrator speech thật; thao tác lifecycle qua ứng dụng trên VM/action owner chọn; owner acceptance. M07–M14 **NOT READY**, M03–M06 **ACCEPTED**, M15 chưa mở.

## 2026-12-25 08:10 UTC — nối asset cho inventory production hiện có

- **PASS — target guard:** trước ghi xác nhận `cyberlab/public`, runtime `cyberlab_app`, loopback; 4 VM đang hoạt động, 0 asset, 0 link.
- **PASS — tạo và nối qua API thật:** dùng route `POST /api/v1/inventory/vms/{vm_id}/asset` dưới Admin, có RBAC/CSRF. Đã nối CentOS 8 64-bit, Metasploitable2-Linux, Ubuntu 64-bit và Kali VirtualBox. Chỉ dùng tên từ inventory; type `other`, criticality `unknown`; không tự thêm hostname/IP.
- **PASS — xác minh:** API và truy vấn chỉ đọc xác nhận 4 asset/4 link. Audit có 4 `assets.create_from_vm` và 4 `inventory.vm_asset.link` thành công bởi Admin. Không chạy provider sync, không thao tác VM và không chạm Wazuh/cursor/policy.
- **Trạng thái goal:** M07–M14 vẫn **NOT READY**; production event chain, CSV save, Narrator, lifecycle qua ứng dụng cho VM/action được chọn và owner acceptance còn mở. M15 chưa mở.

## Production cursor và Narrator recheck — 2026-12-25 08:01 UTC

- **PASS — production target/read-only:** preflight xác nhận `cyberlab/public`, `cyberlab_app`, loopback; 5.411 alert, 0 incident, 0 notification, 0 policy bật.
- **BLOCKED — cursor integrity:** generation hiện khớp, offset và observed size cùng `4,745,952`; checkpoint vẫn `gap=true` và `initial_history_skipped=true`. Đọc giới hạn có 2.813 byte, 3 JSON record hoàn chỉnh hợp lệ, 0 record lỗi và không có bytes dở dang. Không apply, không điều khiển Collector, không ghi production.
- **NOT RUN — Narrator speech:** danh sách app/cửa sổ Computer Use không cung cấp Narrator window để kiểm tra tiếng nói. Không suy ra kết quả từ accessibility tree.
- Lệnh đầu tiên chạy từ sai working directory bị lỗi import; chạy lại từ repo root bằng virtualenv đúng và preflight hoàn tất. Không in credential. Event/CSV production, lifecycle thật và owner acceptance còn mở.

## Runtime liveness và acceptance report — 2026-12-25 07:57 UTC

- **PASS — service liveness:** production API/UI và isolated UAT API/UI đều trả HTTP 200 trên loopback `8000/5173` và `8014/5177`.
- **PASS — evidence report:** cập nhật `FINAL-ACCEPTANCE-REPORT.md` với browser evidence asset links, focus sau Escape/Cancel và regression 62/62 cùng lint/typecheck/build.
- Không ghi production, thay Collector/cursor/policy, chạy lifecycle command hoặc đổi VM. M07–M14 vẫn **NOT READY**; các gate live event, production CSV, Narrator, lifecycle và owner acceptance còn mở.

## UAT asset links và keyboard focus — 2026-12-25 07:51 UTC

- **PASS — liên kết asset:** xác nhận lại trên `5177/vms`, cả 5 VM đều hiện asset đã liên kết và nút `Unlink asset`. 5 asset/5 link đã được tạo trước đó trong schema UAT có guard; lượt này không tạo link trùng và không ghi `cyberlab` production.
- **FIX/PASS — xác nhận lifecycle bằng bàn phím:** hộp thoại Start lưu trigger trước khi nút bị disable trong lúc kiểm tra host. Cả Escape và Cancel đều đóng hộp thoại và trả focus về nút Start. Không bấm Queue Start, không tạo lifecycle job và không đổi power state VM.
- **PASS — frontend regression:** `npm.cmd test` **62/62**, `npm.cmd run lint`, `npm.cmd run typecheck` và `npm.cmd run build` đều thành công.
- Production Wazuh cursor vẫn có `gap=true`; không chạy apply, không điều khiển Collector và không ghi production trong lượt này. Production event chain, lưu CSV cục bộ, Narrator speech, lifecycle job được owner chọn và nghiệm thu cuối còn mở. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 chưa mở.

## UAT VM asset links — 2026-12-25 07:32 UTC

- **PASS — isolated asset linking:** owner asked to link the five current VM records. Before writing, separate read-only guards verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback, non-superuser runtime/migration roles. Via UAT UI, created and linked one asset per VM; kept hostname/IP unset, type `other`, criticality `unknown`.
- **PASS — verification:** UAT page shows every VM linked. A post-action read-only query confirms 5 assets, 5 `vm_assets` links, five successful `assets.create_from_vm` audit rows and five successful `inventory.vm_asset.link` rows. Production `cyberlab` was not modified. M07–M14 remains **NOT READY**; M03–M06 accepted; M15 unopened.

## Wazuh cursor and transport recheck — 2026-12-25 07:22 UTC

- **PASS — Agent transport recovered:** owner-run, read-only guest snapshot shows Manager active, `wazuh-remoted` has 27 threads and no restarts, TCP/1514 queue `0/128`, and one established host-only Agent connection. CA-verified API reports Agent 001 active (last heartbeat `2026-12-25T07:18:52Z`). No service, key, enrollment, firewall or network change.
- **PASS — current source metadata, with unresolved gap:** read-only guard confirms production `cyberlab/public`, role `cyberlab_app`, loopback. The persisted cursor has `gap=true`; its source generation matches the current read, and the SFTP read reports no new gap. Three complete records follow the offset; all are level-3 Manager-agent records (`5715`, `5501`, `5502`), with zero syscheck/FIM records. No cursor apply, Collector control, or DB write was performed.
- **PASS — Browser UAT observation:** current `5177/vms` view shows five persisted VM observations (three VMware stopped, CyberLab-Wazuh running, Kali suspended); actions are available without asset links. No lifecycle button was clicked. Actual Narrator speech, a fresh production FIM event/downstream chain, local production CSV save, selected-VM lifecycle and owner acceptance remain open. M07–M14 is **NOT READY**; M03–M06 remain **ACCEPTED**; M15 is unopened.

## VMware state và WebSocket cleanup — 2026-12-25 07:10 UTC

- **PASS — read-only host discovery + UAT:** bổ sung VMX root cục bộ còn thiếu trong `backend/.env` bị Git ignore. `hypervisor_smoke` nay xác nhận inventory VMware hoàn chỉnh: 1 running (`CyberLab-Wazuh`), 3 stopped; VirtualBox inventory hoàn chỉnh với Kali suspended. Không chạy lệnh đổi trạng thái VM.
- **PASS — giao diện UAT hiện hành:** guard xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`. Khởi động lại riêng API UAT `8014`, Collector/job worker tắt; bấm Refresh providers trên `5177/vms`. UI hiển thị đúng 3 VMware stopped với Start, Manager running, Kali suspended với Resume. Các VM chưa link asset vẫn có action phù hợp. Ghi inventory/audit chỉ vào schema UAT.
- **FIX — WebSocket giữ transaction lâu:** phát hiện socket notification UAT có transaction PostgreSQL `idle in transaction`; auth-only query cuối là permission lookup. WebSocket nay rollback sau mỗi lần xác thực/revalidate để đóng transaction trước khi chờ. PostgreSQL WebSocket test **2/2 PASS**, toàn bộ M07 PostgreSQL file **38/38 PASS**, Ruff và Mypy **PASS**; sau restart, UAT không còn kết nối `idle in transaction`. Hypervisor regression **43/43 PASS**.
- **Không đổi production DB/cursor/policy, Wazuh, network hoặc nguồn điện VM.** Production backend không restart; Git-ignored `.env` không stage. Còn mở: event FIM mới và downstream production, CSV lưu cục bộ, Narrator speech, một thao tác lifecycle qua ứng dụng trên VM/action owner chọn, owner acceptance. M07–M14 vẫn **NOT READY**; M03–M06 **ACCEPTED**, M15 chưa mở.

## Wazuh live revalidation — 2026-12-25 06:52 UTC

- **PASS — Agent/Manager transport:** CA-verified Manager API reports Agent 001 active, Wazuh 4.14.11, last keepalive `2026-12-25T06:52:29Z`. Owner-provided read-only guest output reports Manager active with `NRestarts=0`, `wazuh-remoted` 27 threads, TCP/1514 listener `0/128`, and one established host-only connection. The older saturation cause remains unknown.
- **PASS — production target/schema:** database guard confirms `cyberlab/public`, `cyberlab_app`, loopback. `db_migrate --verify-head` using the migration role confirms head `20261221_03`; no migration ran. Production and isolated UAT API/UI endpoints return HTTP 200.
- **PASS with integrity warning — live source:** read-only DB snapshot contains 2,450 real alerts, zero incidents, zero notifications and zero enabled policies. Cursor/source generation match, but the stored state remains `gap=true`; the cursor has skipped earlier history. A bounded tail read found five complete JSON records, no quarantined or partial lines, and zero Windows Agent/FIM records. No raw alert content was printed.
- **PASS — isolated UAT view:** the existing UAT Audit page on `127.0.0.1:5177` rendered 85 records. No form was submitted and no UAT or production write occurred.
- **NOT RUN / OPEN:** no new genuine Windows FIM event or event-specific production Dashboard/Notification/Incident/Audit/CSV chain; production CSV local-save evidence, actual Narrator speech and app-mediated lifecycle for an exact selected VM remain open. The policy is disabled; its current threshold applies globally, so it was not enabled for this check.
- **M07–M14 remains NOT READY.** M03–M06 remain ACCEPTED; M15 remains unopened. This was documentation and read-only verification only; no database, cursor, source, policy, VM power, network or Wazuh configuration changed. No source tests were rerun because source code did not change.

## Wazuh / UAT recheck — 2026-12-25 06:34 UTC

- **PASS — Agent và Manager:** CA-verified Wazuh API báo Agent 001 `cyberlab-windows-host` `active`, version 4.14.11, heartbeat lúc `2026-12-25T06:33:47Z`. Owner-provided guest snapshot cùng thời điểm cho thấy Manager `active`, `NRestarts=0`, `wazuh-remoted` 27 threads, listener 1514 `0/128` và một kết nối host-only established. Không restart/chỉnh dịch vụ, key, enrollment, firewall hay network.
- **PASS — runtime/schema:** production API/UI và UAT API/UI trả HTTP 200. Migration role xác nhận `cyberlab/public`, loopback, Alembic `20261221_03`. Không chạy migration.
- **PASS — live source progress, còn gap:** production read-only snapshot có 1,613 alerts, 0 incidents, 0 notifications, 0 enabled policies. Cursor ở generation hiện tại, offset = observed `1,178,500`, `source_status=gap`, `gap_detected=true`, history-skipped, pending 0. SFTP cùng generation có 2,813 byte/3 JSON records sau offset, 0 invalid; đọc nguồn báo gap=false. Bản ghi gần nhất trong DB và source sample đều là rule 5501/5502/5715 của Manager, level 3, không có `syscheck`. Không xóa/rewind cursor hoặc nhập lịch sử.
- **PASS — UAT Audit refresh:** trang Audit của UAT đã reload thành công và hiển thị 85 bản ghi; Dashboard hiển thị dữ liệu `cyberlab_test` (2,408 alerts, 1 incident, 0 unread notifications tại snapshot mới). Đây là dữ liệu UAT, không phải production evidence; không gửi form/ghi UAT.
- **NOT RUN / OPEN:** chưa có FIM mới từ Windows Agent trong sample, không có incident/notification production vì 0 policy bật; chưa có event-specific production UI/CSV. Narrator speech không thể xác minh vì audio capture của CUA không hỗ trợ phiên model và Narrator không có cửa sổ điều khiển. App-mediated VM lifecycle vẫn chưa được kiểm thử trên VM đã chọn/được duyệt. M07–M14 vẫn **NOT READY**, chưa owner-accepted; M03–M06 giữ **ACCEPTED**, M15 chưa mở.
- Policy hiện chỉ giới hạn bằng `min_rule_level`, không hỗ trợ lọc theo rule/agent/path; vì vậy policy mức 5 sẽ áp dụng toàn cục cho mọi alert mới đạt ngưỡng. Không bật policy hoặc tạo marker trong lần xác minh này.

## Khởi động lại Collector và thu thập Wazuh thật — 2026-12-25 06:11 UTC

- Sau khi xác minh PID, thời điểm khởi chạy và listener loopback, chỉ khởi động lại backend/frontend production đã theo dõi. Cấu hình runtime bật Collector đã được duyệt và giữ tắt worker VM-job, inventory-sync, metrics. Guard database/quyền tối thiểu đạt; health API, OpenAPI và UI root production trả HTTP 200. UAT trên 8014/5177 vẫn chạy.
- Wazuh API xác nhận Agent 001 `cyberlab-windows-host` active lúc `2026-12-25T06:07:36Z`. Snapshot Manager chỉ đọc trước đó cho thấy Manager active, một phiên TCP/1514 host-only đã established và hàng đợi listener `0/128`.
- Collector đang tiến cursor production bằng dữ liệu thật: truy vấn mới nhất ghi nhận **625 cảnh báo**, 0 incident, 0 notification và 0 policy bật; source generation khớp cursor, offset 259.370, trạng thái/cờ vẫn là `gap`, kích thước source 263.466 byte. Snapshot có bốn alert hoàn chỉnh và 209 byte dở dang sau offset. Không in raw payload.
- Kiểm tra metadata phần đuôi source ghi nhận rule mức 3: 5501/5502/5715; mẫu này không có trường/nhóm `syscheck`. Không tạo FIM marker hoặc policy tự động. Cờ generation gap cũ vẫn được giữ rõ ràng.
- Tab production mở tại `/login`; không có phiên Admin, không nhập credential, nên kiểm tra UI Dashboard/Audit/CSV có xác thực vẫn **NOT RUN**. M07–M14 vẫn **NOT READY**; M03–M06 đã nghiệm thu; chưa mở M15.

## Rà soát cursor và dữ liệu production — 2026-12-25 06:01 UTC

- Truy vấn chỉ đọc xác nhận `cyberlab/public`, role `cyberlab_app`, kết nối loopback: **394 cảnh báo**, 0 incident, 0 notification và 0 policy bật. Số cảnh báo tăng 47 so với snapshot 05:41.
- Cursor hiện ở source generation hiện tại tại byte 43.560, có `source_status=gap`, `gap=true`, không có dòng pending. SFTP báo 47.130 byte, còn 3.570 byte chưa đọc: bốn JSON hợp lệ hoàn chỉnh, không có phần đuôi dở dang. Lần đọc này không kiểm tra hay khẳng định có sự kiện FIM.
- `backend/.env` đặt cờ Collector là `true`; chưa xác minh được giá trị hiệu lực của tiến trình live. Không dựa vào nhận định trước đó rằng Collector đang tắt. Cursor và số cảnh báo đã tăng ngoài các lệnh chỉ đọc trong lần tiếp tục này; chưa xác định tiến trình/hành động gây ra. Không dừng/restart hoặc ghi production thêm.
- Regression và checkpoint Git lúc 05:52 vẫn hợp lệ. M07–M14 vẫn **NOT READY**: chưa có incident/notification; kiểm tra Dashboard/CSV theo sự kiện, Narrator, VM lifecycle và nghiệm thu owner vẫn còn mở. M03–M06 đã nghiệm thu; chưa mở M15.

## Wazuh socket recheck and generation-gap regression — 2026-12-25 05:52 UTC

- Owner-provided read-only snapshot: Manager unit active with `NRestarts=0`; `wazuh-remoted` is sleeping in normal wait states, RSS about 16.4 MiB, and has 27 threads. TCP/1514 accept queue was `0/128` with one established host-only connection. This does not establish a root cause for the earlier full queue; no service or network setting changed.
- Added regression coverage for unavailable prior SFTP generation and PostgreSQL ingestion that persists current-generation alerts while retaining `source_status=gap`, `source_gap`, and `gap_detected=true`.
- **PASS:** Wazuh parser suite 36/36; targeted PostgreSQL Collector regression 2/2 on disposable schemas in `cyberlab_test`; targeted Ruff PASS. Existing Starlette/httpx deprecation warning remains.
- Production Collector stays disabled. Production source generation still differs from the saved cursor; no cursor apply, alert import, FIM marker, policy change, database write, or VM operation occurred. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 remains unopened.

## Production loopback runtime restored — 2026-12-25 05:45 UTC

- Restored production UI/API at `127.0.0.1:5173/8000` with `scripts/start.ps1`. The production DB target/least-privilege guard passed.
- Process-only overrides disabled Collector, VM job worker, inventory sync and metrics; `.env` was not changed. Production UI/API and isolated UAT UI/API are HTTP 200.
- No production database/cursor/source write or VM action occurred. Keep Collector off while the source generation differs from the checkpoint. M07–M14 remains NOT READY.

## Wazuh reconnect and isolated Browser UAT — 2026-12-25 05:41 UTC

- Owner-run pinned Manager API now reports Agent 001 `active` with a fresh heartbeat. A read-only guest snapshot shows an established TCP/1514 connection and listener queue `0/128`; no service/configuration change was made.
- Production DB remains `cyberlab/public`, revision `20261221_03`, with 347 alerts and no incidents, notifications or enabled policies. The cursor still points at EOF `19,222,528` in the previous source generation. Current Wazuh source generation differs and was growing (29 valid JSON records in the latest metadata-only sample, no syscheck record); no source/cursor/DB write or import occurred.
- Restarted only isolated UAT using the guarded `cyberlab_test` schema and disabled Collector/worker/metrics. Browser Audit and Dashboard loaded; UAT record counts are isolated test data, not production evidence. Production API/UI were not restarted.
- M07–M14 stays **NOT READY**. The event-specific production chain, source-generation recovery, Narrator speech, app-mediated VM lifecycle and owner acceptance remain open. M03–M06 stay `ACCEPTED`; M15 remains unopened.

## Focus indicator correction and SFTP owner evidence — 2026-12-24 09:02 UTC

- Browser UAT on the isolated `cyberlab_test` runtime verified visible keyboard focus on the Sign in button. Replaced the old translucent outline with solid `#244eb7`; measured contrast against white is **7.37:1**. Frontend tests **62/62 PASS**, lint **PASS**, build **PASS** after the change. No form or database write occurred.
- Owner's latest read-only Ubuntu output confirms the alerts bind mount unit remains `disabled`/`inactive` and `not-mounted`. Manager source metadata is **18,852,518 bytes**, mode `640`, owner/group `wazuh:wazuh`; the restricted SFTP tree has no `alerts.json`. Directory traversal passes, but file read fails. No mount or data was changed.
- Production event ingestion remains blocked by source visibility and the pending one-time history-skip decision. Narrator speech and app-mediated VM lifecycle remain NOT RUN; M07–M14 remains NOT READY.

## Browser login accessibility smoke — 2026-12-24 08:55 UTC

- Opened isolated UAT login at `127.0.0.1:5177/login` in a temporary in-app browser tab. UAT remains on `cyberlab_test`; no production tab or DB was touched.
- Accessibility tree and read-only DOM confirm the Sign in heading/button, associated required Username and Password labels, and password input type. Tab/Shift+Tab focus order passes.
- Did not submit a form or enter credentials. Visual focus-ring contrast and actual Narrator speech remain NOT RUN; M07–M14 is still NOT READY.

## Khôi phục guard cursor từ lỗi nguồn — 2026-12-24 08:42 UTC

- Output Ubuntu do owner gửi xác nhận Manager JSON output bật và `alerts.json`/`alerts.log` hiện có. Metadata chỉ đọc trước đó cho biết `alerts.json` khoảng 2.64 MB; không đọc raw payload.
- Kiểm tra từ host qua SSH pinned xác nhận alerts bind mount vẫn `not-mounted`; SFTP adapter báo thiếu nguồn, 0 bytes. Read-only production query: `cyberlab/public`, `cyberlab_app`, loopback, revision `20261221_03`, 0 alert/quarantine; checkpoint còn sentinel tại offset 0 với `degraded/source_unavailable`.
- Sửa cursor guard để chấp nhận đúng sentinel rỗng ở trạng thái `healthy/no error` hoặc `degraded/source_unavailable`; các trạng thái khác, partial cursor, alert/quarantine vẫn bị từ chối. M07 PostgreSQL suite **36/36 PASS**, targeted Ruff và Mypy **PASS**.
- DB guard production read-only **PASS** với role `cyberlab_app`; CLI preflight vẫn **BLOCKED** do SFTP source chưa hiện ra. Không chạy `--apply`, không start mount/Collector, không tạo policy/marker và không ghi production data.
- Còn chờ output owner-run kiểm tra mount/SFTP quyền đọc và phê duyệt riêng việc đặt cursor tới EOF để bỏ qua lịch sử trước khi thu alert mới. Wazuh event-chain, Narrator, app-mediated VM lifecycle và acceptance M07–M14 vẫn chưa hoàn tất.

## SFTP initial-cursor race guard — 2026-12-23 19:54 UTC

- Hardened initial history-skip metadata collection: it rechecks file size, mtime and first-line generation after the first identity read and fails closed if the source changed during inspection.
- Added a fake-SFTP rotation regression. Parser/SFTP tests passed **33/33**; M07 PostgreSQL security/Collector tests passed **32/32**; targeted Ruff and Mypy passed.
- No live SFTP mount, production cursor apply or database write occurred. Owner approval to skip the existing alert history is still pending.

## Guarded Wazuh cursor preflight — 2026-12-23 19:35 UTC

- Added an explicit one-time cursor baseline tool; default mode is read-only and `--apply` is separately gated. It refuses if the exact production checkpoint has drift, if alerts/quarantine exist, or while the Collector advisory lock is held.
- The isolated PostgreSQL security/collector test file passed **32/32**; targeted Ruff and Mypy passed. No Alembic migration was added.
- Live read-only preflight is **BLOCKED** because the SFTP alert path is deliberately unmounted. `--apply` was not run; production counts and offset remain unchanged.
- Next live gate: owner approval for skipping current Manager history and emitting one new benign marker after a guarded baseline. Narrator, real app-mediated VM lifecycle and final owner acceptance remain open.

## Git checkpoint and runtime recheck — 2026-12-23 19:43 UTC

- Reviewed, secret-scanned and pushed the 11-path cursor guard/test/evidence update as `c3f42e9baa52e9aae23a5399d022067828067c4b` to `origin/feature/final-live-integration`; remote hash matches and working tree is clean.
- Follow-up at 19:46 UTC: production API `8000` and UAT API `8014` `/api/v1/health` both returned HTTP 200; UAT UI `5177/` returned HTTP 200. Both live backend PIDs exactly match the project PID file start ticks, including the listener on port 8000; no process was stopped or restarted.
- Production cursor baseline is still unapplied. The owner approval and elevated process-identity check remain outstanding; no production records were added.

## Wazuh SFTP source and UAT continuation — 2026-12-23 19:22 UTC

- Applied and read-only verified the scoped Wazuh alert bind-mount ordering fix over strict pinned SSH. Unit verification passed; auto-activation is disabled and no mount was started.
- Root-side source summary found 6,743 valid JSON lines and five references to the approved FIM directory. The restricted SFTP view remains unmounted; no raw alert content was printed.
- Read-only production DB check confirms `cyberlab/public`, `cyberlab_app`, loopback, 0 alerts/incidents/notifications and the unchanged `source-not-created` cursor at offset 0. Starting the mount now could trigger broad historical catch-up; bounded cursor approval is required first.
- Current-source Admin UAT in the guarded `cyberlab_test` schema passed login, Dashboard and keyboard navigation to Roles. No permission change or production write occurred. Narrator and app-mediated VM lifecycle remain open; M07–M14 remain unaccepted.

## Post-owner Wazuh VM and Agent revalidation — 2026-12-23 16:06 UTC

- Owner's `vmrun list` output identifies the exact `dedicated Wazuh VM.vmx`; current strict SSH, Manager service and CA-verified Manager API all pass. Windows endpoint is active on Wazuh 4.14.11.
- Pinned SFTP metadata still reports no `alerts.json` and no event. Production Collector remains disabled. Production and isolated UAT health endpoints return HTTP 200.
- No RAM measurement, firewall/network change, database write or VM restart was performed. UFW verification, event approval, Narrator, app lifecycle target and owner acceptance remain open.

## Live Wazuh integration refresh — 2026-12-23 16:00 UTC

- Exact `dedicated Wazuh VM` VM is running. Strict pinned SSH succeeds; Ubuntu 24.04 amd64 and Wazuh Manager service are active. CA-verified read-only Manager API reports Wazuh 4.14.11, two agents, and `<registered-windows-agent>=active`.
- Metadata-only host-key-pinned SFTP confirms `/var/ossec/logs/alerts/alerts.json` does not exist and no payload/event was read. Production Collector remains disabled; no production DB write occurred.
- Host-only ports 22/1514/1515/55000 are reachable; NAT-address probes fail. Guest default route still uses NAT; UFW status needs interactive sudo and egress isolation is not claimed.
- Production and isolated UAT UI/API return HTTP 200. Owner requested skipping RAM measurement; no RAM was checked. Remaining: UFW evidence, genuine production event approval, Narrator listening, separate VM lifecycle target/action, and owner acceptance.

## Wazuh live integration continuation — 2026-12-23 15:53 UTC

- Latest owner-run Windows Agent wrapper reports version `4.14.11-1`, service Running/connected and approved FIM-only scope; no event was created and MSI was not rerun.
- Current host recheck found zero running VMware/VirtualBox guests, `VMAuthdService=Stopped`, and strict SSH to the Manager timed out. The previously approved exact `dedicated Wazuh VM.vmx` start returned `Unknown error`; starting VMAuthd from the non-elevated process was denied. No VM files/configuration or database were changed.
- Owner instructed skipping RAM measurement. Current production UI/API `5173/8000` and isolated UAT UI/API `5175/8012` return HTTP 200 on loopback; production workers and Collector remain disabled. Production DB's last read-only verification is revision `20261221_03`.
- Next: owner Administrator PowerShell is required to start `VMAuthdService` and the exact Wazuh VM, then reverify Manager/Agent. Production event/policy/Collector, Narrator, live VM lifecycle and owner acceptance remain open. No M15 or Git publication.
- Browser continuation: Chrome is open on a non-CyberLab page, so no UI action was sent; there is no Playwright/Cypress E2E harness. Existing role/CSV/dialog/keyboard/responsive PASS evidence remains dated, and Narrator speech is still NOT RUN.

## Wazuh endpoint verification — 2026-12-23 09:54 UTC

- Owner-run elevated wrapper: Agent `4.14.11-1`, WazuhSvc Running/Automatic, connection `connected`; FIM remains limited to the approved test directory; Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. No event was generated.
- Independent read-only Manager API check: Manager `4.14.11`, two agents, and the Windows endpoint is `active`.
- Production Collector remains disabled. No checkpoint, policy, alert, incident, notification or audit record was written to production. A genuine event and policy still require the pending owner decision because a minimum level 5 policy applies to every alert at level 5 or higher.
- No Git action, VM lifecycle operation, production migration, or M15 work occurred.

## Current Wazuh connection checkpoint — 2026-12-23 10:47 UTC

- **PASS:** owner-run elevated wrapper confirms Windows Agent `4.14.11-1`, service Running/connected, and FIM only at the approved `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test` path; MSI was not rerun and no file/event was created.
- **PASS:** independent CA-verified read-only Manager API reports `Wazuh v4.14.11`, 2 agents, and `<registered-windows-agent>=active`.
- **PASS:** focused regression results are parser 32/32, Wazuh helper tests 40 passed + 23 subtests, and both Agent PowerShell checks PASS.
- **PASS:** read-only GET checks confirm production UI/API and UAT UI/API all HTTP 200; production OpenAPI has 78 paths. Host-key-pinned SFTP metadata read has zero bytes and yielded no alert payload.
- Host RAM available is 2.83 GiB at the latest sample. No VM was started or changed. Production Collector remains disabled; no production event/policy/checkpoint or database row was written.
- **OPEN:** explicit approval for one genuine production event and global level-5 policy; guest UFW readout; Narrator manual listening; VM lifecycle target/action; Git review and owner acceptance. M07–M14 remain NOT READY; no M15.

## Read-only runtime recheck — 2026-12-23 10:51 UTC

- Manager API remains CA-verified at Wazuh 4.14.11 with 2 agents and the Windows endpoint `active`; pinned SFTP source is still 0 bytes with no payload.
- Production and UAT UI/API GET checks remain HTTP 200. No production write or Collector activity occurred.

## Production DB least-privilege check — 2026-12-23 10:53 UTC

- **PASS:** runtime role `cyberlab_app` was correctly denied `alembic_version` read (SQLSTATE 42501) inside a read-only transaction; no privilege was changed.
- **PASS:** separate migration-role read-only guard verified production `cyberlab`/`public`, revision `20261221_03`, and zero security policies/checkpoints for `local-manager`.
- No DB mutation occurred; Collector remains disabled pending the owner gate.

## Live Wazuh gateway ACL check — 2026-12-23 10:55 UTC

- **PASS:** CA-verified gateway denied the agent-key route with HTTP 403 and refused POST to the read-only agents route with HTTP 405 using a dummy bearer. No secrets or response payload were printed.
- Production Collector and DB remain untouched; no live event was generated.

## Wazuh Manager-only deployment readiness — 2026-12-22 02:25 UTC

- **PASS — local preflight:** the signed Wazuh Manager 4.14.11-1 amd64 package digest, pinned Ubuntu host key, local SSH tools, guest setup scripts and host-only adapter matched the reviewed deployment profile. A pinned key-only SSH attempt was rejected; no authenticated session or guest mutation occurred.
- **PASS — local tests:** 17 isolated deployment/security tests passed, including a regression for staging cleanup across package-install success/failure. PowerShell parser, Bash syntax and Python compile checks passed. Read-only inspection of the verified DEB postinst confirmed its service group is wazuh; the guest bootstrap now uses that actual package identity.
- Closed an unnecessary exposure before deployment: initial guest firewall rules now allow only host VMnet1 traffic to SSH/22 and the read-only API gateway/55000. Agent listener/enrollment traffic is not opened until a separate endpoint is selected and verified. Staging files are removed only from the validated task-generated temporary directory.
- Wazuh 4.14.11 RBAC maps agent-key export to the broad agent:read action. The prepared design confines the Wazuh API to guest loopback and places a TLS gateway on host-only 55000; route policy allows only authentication, manager info and bounded agent-list reads. Agent-key, configuration, write and unrecognized API routes are denied. This is code/test evidence only; the guest gateway is not installed.
- **BLOCKED — interactive guest credentials:** Manager package installation, service startup, live API negative tests, restricted SFTP, Collector configuration, Agent choice/enrollment and genuine FIM evidence have not run. The owner must enter Ubuntu account/sudo credentials in the PowerShell prompts when available; no password was placed in source or logs.
- Host snapshot: 2.28/15.19 GiB free RAM, average CPU load 27%, D: 115.3 GiB free; only the dedicated dedicated Wazuh VM VM is running. The owner waived the earlier headroom delay. No other VM, database, process or host network was changed.

## Live integration recheck — 2026-12-23 08:37 UTC

- **PASS — Manager online:** strict pinned SSH succeeds; `wazuh-manager` and the read-only API gateway are active. Host-only TCP probes to SSH/22, Agent/1514, enrollment/1515 and gateway/55000 succeed. The guest retains NAT egress and 1515 listens on `0.0.0.0`; without a fresh privileged UFW read, do not claim complete network isolation.
- **PASS — isolated test target, read-only:** explicit test runtime/migration URLs resolve to loopback `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, head `20261221_03`; distinct non-superuser roles. Four user rows currently exist. No application data was written. The temporary in-app browser reached `/login`; no credentials were entered and no login request was submitted.
- **FAIL — Windows Agent still stopped:** the approved wrapper has not yet applied the XML-declaration-free writer to the installed Agent. Local targeted config and diagnostic regressions PASS; `WazuhSvc` is Stopped/Automatic. Owner must run the already provided one-line Administrator recovery command to establish native parser acceptance and Manager heartbeat.
- Host free RAM measured 1.70 GiB/15.19 GiB. No other VM or intensive workload was started. Production `cyberlab`, the production Collector, real VM lifecycle, Git index/history and M07–M14 acceptance remain unchanged/open.

## Wazuh Agent state after owner retry — 2026-12-23 08:42 UTC

- **PASS — read-only status:** `WazuhSvc` is Running/Automatic and `wazuh-agent.state` exists. The Wazuh read-only API returns exactly one agent, internal Manager agent `000` active; the Windows endpoint is not present, so external enrollment/heartbeat is not PASS.
- **SAFE STOP — wrapper guard:** the owner retry stopped with “partial-install recovery is allowed only while WazuhSvc is stopped.” The wrapper rejected before it rewrote config or restarted the service. Do not rerun it while service is Running.
- **NEXT:** run the elevated read-only diagnostic `scripts/diagnose-wazuh-windows-agent.ps1` to capture XML parse, approved-scope status and redacted logs. Then decide whether a controlled stop/config rewrite/start is safe from actual state. No MSI reinstall or FIM event.
- Current official release notes list 4.14.12 after the deployed 4.14.11-1. Keep the selected 4.14.11 profile; no patch upgrade was performed. No public OSS EOL date was found.

## M08 agent placement finding — 2026-12-21 16:08 UTC

- Wazuh 4.14.11 Manager and Agent DEBs are mutually conflicting; Agent must be installed on a separate supported target. The current Manager guest stays Manager-only. No suitable agent target has been selected; inventory names alone are insufficient proof. Keep Metasploitable2 excluded.
- Future Agent connection requires an approved, verified host-only path and minimum listener/enrollment exposure to the chosen endpoint. No guest firewall, listener, agent, service, VM or database was changed.
- Installer remains at guest profile handoff. Package-manager dependency resolution and runtime smoke remain NOT RUN.
## Resource gate update — 2026-12-21 16:06 UTC

- Ubuntu Server installer vẫn chờ owner ở Profile configuration. RAM host ổn định 2.14/2.14/2.14 GiB (mẫu tức thời 2.27 GiB), trên 2 GiB floor nhưng chưa đủ dư địa cho build/install nặng. D: còn 116.39 GiB; VMware `vmem` 4 GiB, VMDK mới khoảng 0.01 GiB.
- Hoãn Manager/Agent deployment và các workload nặng đến khi có thêm RAM/guest facts. Chỉ VM `dedicated Wazuh VM` đang chạy; không dừng tiến trình owner.
## Wazuh VM PCIe recovery and installer — 2026-12-21 16:04 UTC

- Sửa riêng VMX `dedicated Wazuh VM` sau lỗi `No PCIe slot available for Ethernet0`: thêm PCIe root ports, sửa slot cho NAT/VMnet1 và USB. Workstation Settings và runtime log xác nhận 4096 MiB/2 vCPU; UI summary có stale 1 GB nhưng runtime log ghi 4095 MB.
- Host RAM 4.07/4.06/4.05 GiB trước khi start; đúng VM duy nhất boot qua Ubuntu Server 24.04.5 ISO. Sau boot RAM 4.84/4.82/4.67 GiB; D: còn 119.8 GiB. Installer dừng ở Profile configuration. Chưa nhập credential, chưa cài lên VMDK, không khởi động VM khác.
- Wazuh Agent `4.14.11-1` DEB: GPG `_gpgbuilder` Good signature theo official fingerprint; signed MD5/SHA1/size của ba inner members match (**PASS**), checksum sidecar PASS trước đó. Không cài.
- 4.14.11 vẫn latest stable 4.x listed; 4.14.12 RC2, Wazuh 5.0.0 latest overall. Manager-only 4.14 floor 2 GiB/2 CPU, recommendation 4 GiB/8 CPU; cần >=20 GiB free trên `/var/ossec` trước first start.
- Chờ owner hoàn tất tài khoản local và xác nhận cài Ubuntu lên đúng virtual disk mới 60 GB, bật OpenSSH. Sau đó xác minh guest OS/resources/routes/listeners/isolation và pin SSH host key trước khi thay đổi cài đặt dịch vụ. Wazuh runtime, Collector, genuine event, live lifecycle và acceptance còn BLOCKED/NOT RUN. No production DB, other VM, network or Git operation.
# Tiến độ CyberLab Manager

## Checkpoint trước — Wazuh VM riêng (2026-12-21 15:35 UTC; đã superseded)

- Không triển khai Wazuh trên Ubuntu 26.04 guest hiện tại. Đã tạo file cấu hình VM mới `dedicated Wazuh VM` ngoài repo: Ubuntu Server 24.04.5 amd64 ISO, 2 vCPU, RAM 4096 MiB, VMDK growable 60 GB trên D:, EFI Secure Boot, VMware NAT + host-only VMnet1, không bridged. Không sửa định nghĩa NAT/VMnet1 của host và không động tới VM hiện có.
- Ubuntu signed `SHA256SUMS.gpg` verify PASS; ISO SHA-256 matches signed entry (`97f3d7ff...f0fd8`). Wazuh key fingerprint matches official docs; 4.x APT `InRelease` verify PASS; `wazuh-manager=4.14.11-1` amd64 size/hash matches signed repository metadata; embedded `.deb` signature and member hashes verify PASS. Không cài hoặc chạy package.
- Tài liệu Wazuh 4.14 liệt kê Ubuntu 24.04; Manager min 2 GB/2 CPU, recommended 4 GB/8 CPU; cần >=20 GB free ở volume `/var/ossec` trước first start. VM đề xuất đạt minimum nhưng chưa đo guest free space. Wazuh 4.14.11 là latest listed 4.x patch, 5.0.0 là current overall; OSS maintenance window không được xác định public và commercial entitlement phụ thuộc hợp đồng.
- RAM host samples sau download: 5.75/5.79/5.79 GiB, latest 5.92; cổng khởi động ổn định 6 GiB chưa đạt, nên VM vẫn tắt. D: còn 123.8 GiB. No Wazuh/SSH/firewall service or guest config was installed/changed.
- **BLOCKED:** guest OS installation, no-Indexer Manager startup, secure API/SFTP and Collector live smoke. **NOT RUN:** Agent install, genuine benign alert, production DB write/migration, existing VM power change, and Git write. Owner manual steps are limited to RAM gate, interactive Ubuntu installation/local account/OpenSSH, and returning sanitized guest facts. See [M07 dedicated VM report](docs/reports/m07-m10/M07-WAZUH-DEDICATED-VM.md).

## VMware console observation — 2026-12-21 13:53 UTC

- Read-only capture of the owner-opened VMware window shows a desktop background but no terminal or OS/resource facts. No input, login or guest command was sent; the VM label is not OS evidence.
- Checked PATH and standard GnuPG locations; no `gpg`/`gpgv` found. The project venv lacks `pgpy`/`openpgp`. No verifier installed; package signature remains NOT RUN while SHA-512 comparisons PASS.
- Guest facts remain blocked on the owner running the read-only command block in `OWNER-UAT.md`. No VM/service/network/DB changes occurred.

## Runtime and production recheck — 2026-12-21 13:45 UTC

- PostgreSQL service Running; read-only production Alembic verification PASS at `20261221_03`.
- UI/API 5173/8000 and older UAT UI/API 5174/8011 return HTTP 200. OpenAPI counts: production 78 paths, older UAT 66 paths. All listeners are loopback-only; existing processes were not restarted or stopped.
- Exact-target guarded read-only UAT evidence identifies `cyberlab_test` and separate non-superuser runtime/migration roles; the older UAT schema is at `20261219_02`. No test/production writes occurred.
- Host free RAM is 3.78 GiB. Ubuntu is owner-opened/running, but guest-side OS/resource/network/listener facts and SSH identity remain unverified. Wazuh remains uninstalled; package SHA-512 matches PASS, GPG signature NOT RUN.
- No guest, VM, service, network, production DB, or Git-history mutation occurred. M07–M14 are not owner-accepted; no M15 work started.
- Git recheck: branch `feature/final-live-integration` at `bcc9ca135613831267b81edbfb3e8b52105a03aa`, 19 modified paths/0 staged, diff checks PASS, 0 high-confidence secret matches. Cleanup of the two verified temporary DEBs was rejected by host policy; both remain outside the repository, and no workaround was used.

## Wazuh trust and package review — 2026-12-21 13:34 UTC

- Source review confirms Collector requires CA-verified HTTPS and strict known-host SFTP; it performs manager/agent reads and bounded `alerts.json` reads, and is disabled by default. No live connection has been verified.
- Offline DEB inspection found an embedded `_gpgbuilder` signature. SHA-512 sidecar matches PASS; embedded GPG signature/member checks remain NOT RUN because the host has no verifier. No package was executed or installed.
- Wazuh 4.14 API default listens on all interfaces. A deployment plan now requires host-only bind, matching certificate SAN/CA, host-only firewall access, loopback Agent traffic, and separate least-privilege API/SFTP identities. Guest details and live authorization remain pending.

## Guest reachability — 2026-12-21 13:37 UTC

- Read-only host checks found the guest address without logging it; TCP/22 and TCP/55000 remain closed. Ignored `backend/.env` has no Wazuh configuration, and the application source default disables the collector; the running process environment was not inspected. No guest or service change occurred.

## Ubuntu guest resource recheck — 2026-12-21 13:25 UTC

- Owner báo guest Ubuntu đã mở. VMware read-only inventory xác nhận đúng VM `Ubuntu 64-bit`; VMX metadata: 2 vCPU, 4096 MiB, NIC NAT và VMnet1. Đường dẫn VMX riêng của host không được ghi vào tài liệu. Đây chưa phải bằng chứng guest-side OS, RAM/disk trống, routes, listeners hay isolation.
- Host snapshot: 3.87/15.19 GiB RAM trống; C: 21.67 GiB và D: 123.61 GiB trống. Không bật/tắt VM. Không có host listener trên Wazuh 1514/1515/55000.
- Đang chờ owner chạy read-only guest inventory block ở `docs/reports/m11-m14/OWNER-UAT.md`. Chưa SSH/login, cài package, đổi cấu hình, ghi database hoặc tạo event thật.

## Git integrity check — 2026-12-21 13:22 UTC

- Branch `feature/final-live-integration`, HEAD `bcc9ca135613831267b81edbfb3e8b52105a03aa` vẫn bằng `origin/feature/final-live-integration`. Có 19 path thay đổi, 0 staged; `git diff --check` PASS và high-confidence secret-pattern scan có 0 matches.
- Chưa stage, commit hoặc push. Các path hiện tại vượt tập 93-path bundle đã được duyệt trước đó nên cần exact review/approval mới cho Git writes.

## Production Alembic head — 2026-12-21 13:18 UTC

- Chạy `backend\.venv\Scripts\python.exe -B -m app.tools.db_migrate --verify-head`. Lệnh chỉ xác minh, không migration/write; output xác nhận `cyberlab` ở supported head `20261221_03` (**PASS**). Không cần áp dụng lại migration.

## Wazuh package checksum verification — 2026-12-21 13:14 UTC

- Tải package Wazuh 4.14.11 Manager và Agent từ kho `packages.wazuh.com` vào `%TEMP%` để kiểm tra, không cài. Kích thước lần lượt 642,427,378 và 13,673,850 byte; SHA-512 mỗi file khớp sidecar chính thức (**PASS — checksum/integrity**).
- Tải Manager bị reset tại 584,991,892 byte; HEAD xác nhận `Accept-Ranges: bytes`, tải tiếp thành công từ offset đó. `gpg`/`gpgv` không có trên host nên chữ ký GPG **NOT RUN**. Không cài verifier.
- Package files vẫn nằm trong `%TEMP%` (không nằm trong repo) do tool policy từ chối thao tác xóa temp artifact; không được thực thi. Guest facts, topology/live service và approval vẫn cần thiết trước triển khai.

## Production loopback smoke — 2026-12-21 13:07 UTC

- Read-only GET tới UI `127.0.0.1:5173/`, Health API `127.0.0.1:8000/api/v1/health` và OpenAPI đều trả HTTP 200; OpenAPI có 78 paths. Listener của cả hai port chỉ bind `127.0.0.1`.
- Đây là availability/API-surface smoke, không tự chứng minh kết nối DB hay Wazuh. Không có application write hoặc migration; database vẫn theo lần kiểm tra read-only gần nhất ở `20261221_03`.

## Guest host reachability recheck — 2026-12-21 13:05 UTC

- Sau khi owner báo đã mở Ubuntu, lệnh chỉ đọc VMware xác nhận một guest đang chạy và VMware Tools trả được guest address (không in/lưu địa chỉ). TCP 22 và 55000 vẫn đóng; host còn 3.95/15.19 GiB RAM. Không đăng nhập hoặc gửi lệnh vào guest.
- Guest OS/tài nguyên/routes/listeners/packages chưa có bằng chứng từ guest console. Cần owner chạy block chỉ đọc trong `docs/reports/m11-m14/OWNER-UAT.md`; không có Wazuh/SSH/network/VM/DB mutation.

## Wazuh provenance và frontend regression — 2026-12-21 13:06 UTC

- Tài liệu packages list phiên bản 4.14 xác nhận các artifact Ubuntu amd64 `wazuh-manager_4.14.11-1_amd64.deb` và `wazuh-agent_4.14.11-1_amd64.deb`, mỗi gói có sidecar SHA-512 trên kho chính thức. Chưa tải artifact, chưa so hash/chữ ký; package provenance vẫn **NOT RUN** do OS, architecture và storage guest chưa có bằng chứng.
- Regression current-source frontend: `npm.cmd --prefix frontend test` **61/61 PASS**; `npm.cmd --prefix frontend run typecheck` **PASS**; `npm.cmd --prefix frontend run lint` **PASS**; `npm.cmd --prefix frontend run build` **PASS** (1,619 modules). Trước build còn 4.11 GiB RAM trống; không khởi chạy thêm workload.
- Guest đã mở theo owner; vẫn cần chạy block chỉ đọc trong guest để xác minh release, tài nguyên, routes/listeners/packages/services. Không có package/service/firewall/network/DB/VM power hoặc real-alert mutation.
- Git baseline vẫn `bcc9ca135613831267b81edbfb3e8b52105a03aa` khớp remote; 14 file working tree chưa stage. Thay đổi hiện tại chưa được stage/commit/push.

## Bổ sung Wazuh và guest — 2026-12-21 12:41 UTC

- Đối chiếu tài liệu chính thức Wazuh 4.14.11: riêng Wazuh Manager có tối thiểu 2 GiB/2 CPU, khuyến nghị 4 GiB/8 CPU, và yêu cầu 20 GB trống ở volume `/var/ossec` trước lần start đầu. Quickstart all-in-one 1–25 agents khuyến nghị 8 GiB/4 vCPU/50 GB. VM metadata 4 GiB/2 vCPU chỉ đạt Manager floor; guest OS và dung lượng trống thực tế vẫn chưa xác minh.
- Wazuh 4.14 liệt kê Ubuntu 16.04–24.04, cho phép bỏ cấu hình Indexer khi không dùng vulnerability detection, và ghi alert mặc định vào `alerts.json`. Manager + Agent + local-file Collector không có Indexer/Filebeat vẫn cần smoke test live sau khi guest và phạm vi được duyệt. Hash/GPG package check **NOT RUN**; không tải/cài package.
- VMware read-only inventory hiện có một guest đang chạy (được owner mở), VirtualBox 0; host còn 4.01/15.19 GiB RAM tại một snapshot. Không khởi động/tắt VM. Computer Use không kích hoạt được cửa sổ VMware (`failed to activate captured window`) ở hai lần chọn; không gửi phím hoặc input. Cần owner mở terminal/đăng nhập guest và gửi kết quả chỉ đọc đã khử địa chỉ.
- Git vẫn ở `feature/final-live-integration` / `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 12 changed files, 0 staged. `git diff --check` PASS; custom high-confidence secret scan 0 matches. Không tạo commit hoặc push.
- M03/M04–M06 vẫn ACCEPTED; M07–M14 còn pending. Không thay đổi production database/runtime, Wazuh/SSH/network/firewall, alert dữ liệu thật hoặc Git history.
- **12:51 UTC read-only follow-up:** VMware Tools returned a guest address (withheld); host TCP 22 and 55000 checks both returned closed. No credential was attempted. This confirms the Collector cannot currently reach guest SSH/API from the host, without implying package state. No config was changed.

## Cập nhật FINAL LIVE INTEGRATION — 2026-12-21 12:27 UTC

- Xác minh lại trên branch `feature/final-live-integration`; baseline vẫn là `bcc9ca135613831267b81edbfb3e8b52105a03aa`. Production database/source đã ở revision `20261221_03` theo kiểm tra trước đó; không chạy lại migration, không ghi production và không thay đổi runtime production.
- Current-source Browser UAT dùng schema disposable `cyberlab_test` ở head `20261221_03`, API/UI loopback `8012/5175`. Regression login bị tái hiện trước sửa: POST login và session API thành công nhưng UI vẫn ở `/login`. Đã thêm generation guard cho auth requests và ngăn `401` của session probe cũ phát sự kiện unauthorized toàn cục. Sau sửa, Admin vào Dashboard ngay trên trình duyệt.
- Frontend verification tuần tự: `npm test` **61/61 PASS**, `npm run lint` **PASS**, `npm run typecheck` **PASS**, `npm run build` **PASS** (Vite 1,619 modules). Không thay dependency hoặc lockfile.
- Dừng đúng hai process UAT do agent khởi chạy ở 8012/5175; production listeners 8000/5173 còn nguyên. Host snapshot sau đó là 3.34/15.19 GiB RAM trống, CPU 6%, C: 22.30 GiB và D: 123.60 GiB trống. Không khởi chạy thêm VM/service.
- VMware báo một VM đang chạy do owner mở. `vmrun` inventory và VMware window title ghi `Ubuntu 64-bit`, nhưng console đang hiển thị màn hình khóa kiểu Windows, không phải terminal Linux; actual guest OS chưa xác minh. Do đó OS, free RAM/disk, routes, listeners, isolation và SSH host identity vẫn **BLOCKED**; TCP/22 trước đây đóng. Không cài SSH/Wazuh, không đổi mạng/firewall hoặc power state.
- Tài liệu Wazuh 5.0 hiện hỗ trợ Manager trên Ubuntu 24.04/26.04, yêu cầu tối thiểu 8 GiB RAM/4 CPU cho chính Manager và yêu cầu Indexer password/certificates để Manager khởi động. VM khai báo 4 GiB/2 vCPU chưa đáp ứng. Wazuh 4.14.11 chỉ còn là candidate; Manager-only support/sizing chưa xác minh. Package checksum/GPG signature chưa kiểm trên guest. Không tải/cài package hoặc tạo alert thật.
- M03 và M04–M06 vẫn ACCEPTED. M07–M14 chưa owner-accepted. Genuine Wazuh event chain, live VM lifecycle và spoken screen-reader test chưa có bằng chứng; recommendation **NOT READY**. Không commit/push, merge hoặc tạo tag.

## Checkpoint live hiện tại — 2026-12-21 11:39 UTC

- Production `cyberlab` được xác minh trong transaction read-only ở Alembic revision `20261221_03`, có 39 bảng cơ sở trong `public` và đủ bảy relation M04–M14. `resource_metrics` có 31 dòng; sáu bảng inventory mới rỗng. Không chép fixture/UAT data.
- API/UI production trên loopback cổng 8000/5173 trả HTTP 200; OpenAPI production có 78 path, gồm network inventory, resource history và security agents. Cặp UAT 5174/8011 trả HTTP 200 nhưng backend UAT còn source cũ, OpenAPI 66 path và thiếu network/history; không dùng làm current-source UAT. PostgreSQL/runtime least privilege và loopback posture được xác minh trước đó; không thay quyền database lần này.
- VMware đọc-only thấy một guest Ubuntu đang chạy, VMX khai báo 4 GiB RAM, 2 vCPU, NAT + VMnet1; console đang khóa PIN. TCP/22 của guest đóng, chưa pin SSH host key. Snapshot host: 3.76/15.19 GiB RAM còn trống, CPU 20%, C: 22.3 GiB, D: 123.6 GiB trống. Chưa đọc được OS, tài nguyên guest, routes/listeners hay isolation.
- Wazuh 5.0.0 là bản hiện hành nhưng Manager cần Indexer trust/credentials; không hợp contract Manager-only/no-Indexer. Wazuh 4.14.11 là bản 4.x mới nhất, alerts.json mặc định và connector có thể disabled; còn phải xác minh OS/tài nguyên và topology thực tế. Không cài Wazuh/SSH, đổi network, tạo alert hoặc power-operate VM.
- Git branch `feature/final-live-integration` tại `bcc9ca135613831267b81edbfb3e8b52105a03aa`. Sáu file tài liệu unstaged (`TASKS.md`, `PROGRESS.md`, `CHANGELOG.md` và ba báo cáo); `git diff --check` PASS, high-confidence secret-pattern scan 0 match. Không commit/push.
- M03 và M04–M06 giữ trạng thái ACCEPTED. M07–M14 chưa owner-accepted; guest facts/isolation BLOCKED, current-source Browser UAT NOT RUN, genuine Wazuh pipeline NOT RUN. Chi tiết ở `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`, `MVP-GAP-REGISTER.md` và `docs/reports/m11-m14/OWNER-UAT.md`.

## Checkpoint cuối M00–M14 — 2026-12-20 22:39 UTC

- M03 và M04–M06 vẫn `ACCEPTED`; M07–M10 và M11–M14 chưa owner-accepted. Không mở lại các milestone đã được nghiệm thu.
- GAP-04/05 (VM restart, asset groups/tags) hoàn tất ở software layer với migration `20261221_03`; full PostgreSQL tests dùng schema cô lập trong `cyberlab_test`. Production `cyberlab` vẫn ở `20261219_02`, không ghi dữ liệu.
- Full verification 22:39 UTC: backend 167 passed + 13 subtests, frontend 60/60, strict TypeScript/JSX, ESLint, build 1,619 modules, Ruff, MyPy 94 files, Alembic migration tới head `20261221_03` trong disposable `cyberlab_test` schema PASS; còn một deprecation warning. Compileall mặc định gặp WinError 5 khi replace `.pyc`; compileall với cache ngoài source PASS.
- Alembic local có một head `20261221_03`. Bảy relation mới, `assets.group_id` và restart constraint chưa có ở production. Ports 5173/8000 và 5174/8011 trả HTTP 200 nhưng các backend chưa expose API routes của source mới.
- Host read-only: RAM 5.50/15.19 GiB trống, CPU samples 10.5/5.9/0.9% (mean 5.8%), D: 127.63 GiB trống; VMware/VirtualBox 0 running VMs; Wazuh services 0. RAM dưới ngưỡng guest-start 6 GiB nên guest không bật.
- Custom scan 91 candidate paths: không có high-confidence credentials, key/token, hoặc user/workspace path. `git diff --check`, staged diff check PASS; lockfile không đổi. Working tree có 91 paths (68 modified, 23 untracked), 0 staged.
- Read-only resource/backup preflight 22:52 UTC: RAM 5.91/15.19 GiB free (dưới guest gate 6 GiB); C: 22.74 GiB free; D: 127.62 GiB free. PostgreSQL `pg_dump`/`pg_restore` 18.7 available. No archive created. CPU sample unavailable.
- Read-only runtime/provider recheck 22:56 UTC: UI 5173/5174 and health 8000/8011 return 200; UAT origin preflight 127.0.0.1:5174 is allowed by 8011. Both APIs remain at 66 paths and lack current routes; no restart/login/write. VMware/VirtualBox report zero running VMs; PostgreSQL is Running and no Wazuh service is present.
- Browser UAT current source chưa được rerun sau head 03; operator/viewer/accessibility, production parity/migration, guest/Wazuh, genuine event chain, real VM lifecycle và owner acceptance còn mở.
- Git branch `feature/final-live-integration`, HEAD `2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`. Approval trước đó cho 17 paths/2 commits/push `feature/m07-wazuh` không khớp tập hiện tại; không stage/commit/push.
- Git scope review: tree của HEAD trùng tree remote `feature/m07-wazuh` ở `406a802797ebe8e3eb0ed7db28fe5f372676af86`; 17 path lịch sử sau `2b0de015` đã nằm trong branch. Push HEAD thẳng sẽ chỉ đưa 5 merge commits từ main; không dùng cách đó. 91 working-tree paths cần phê duyệt phạm vi riêng. Nếu được duyệt, tạo 2 commit trên local M07 branch cùng tree rồi push fast-forward, không merge main.

## Xác minh Wazuh và host — 2026-12-20 22:11 UTC

- Đối chiếu tài liệu Wazuh chính thức: 4.14.11 là bản vá 4.x mới nhất được liệt kê và phù hợp nhánh contract hiện tại của collector; Wazuh 5.0 yêu cầu Indexer credentials/certificates khi Manager khởi động nên không phải bản thay thế trực tiếp. Hướng dẫn 4.14 mô tả server gồm Manager + Filebeat; mô hình không Filebeat/Indexer chưa được xác nhận hỗ trợ và phải smoke-test cô lập.
- Quickstart Wazuh 4.14 khuyến nghị 4 vCPU/8 GiB/50 GB cho all-in-one 1–25 agents; đây không phải mức tối thiểu Manager-only. Không suy ra VM Ubuntu 4 GiB/2 vCPU đủ tải.
- Snapshot host chỉ đọc 22:11 UTC: RAM trống 5.62/15.19 GiB, CPU 3 mẫu 2.2%, 10.5%, 4.7% (trung bình 5.8%), ổ D: trống 127.62 GiB; VMware và VirtualBox đều báo 0 VM đang chạy, không có Windows Wazuh service. RAM dưới cổng guest-start 6 GiB; không bật VM, cài package, thay đổi network hoặc service.
- Không có `.deb` tải xuống hay package signature được xác minh; GPG verifier chưa có. Wazuh 4.14.11 chỉ là candidate cho smoke test sau khi xác minh guest OS/architecture, nguồn package và topology.
- Git vẫn có 91 paths, 0 staged, trên `feature/final-live-integration`. Phê duyệt 17 paths/2 commits/push `feature/m07-wazuh` không bao phủ state hiện tại; chưa ghi Git history.

## Recheck runtime, database và Browser UAT — 2026-12-20 22:30 UTC

- Runtime GET chỉ đọc: UI `5173/5174` trả 200; OpenAPI `8000/8011` mỗi bên có 66 route, thiếu Admin reset-password, `/api/v1/networks` và `/api/v1/monitoring/history`. Runtime cũ, không restart.
- `db_migrate --target app --verify-head` exit 1 vì schema production chưa ở local head. Guarded read-only query xác nhận `cyberlab`, `cyberlab_migrator`, `127.0.0.1/32:5432`, revision `20261219_02`; cả bảy relation mới và `assets.group_id` vắng mặt. Không có write/migration.
- Host snapshot 22:28:40 UTC: RAM trống 5.43/15.19 GiB, CPU mẫu 8.2%, 8.7%, 2.2% (mean 6.4%), D: còn 127.62 GiB; không có Wazuh service/VM running. Guest-start gate 6 GiB chưa đạt.
- Computer Use không kích hoạt được đúng Chrome window: `failed to activate captured window` cả lần đầu và sau khi refresh app/window list. Dừng theo skill; không điều hướng hay gửi input. Current-source Browser UAT vẫn NOT RUN.
- Artifact r15-final đã package-integrity verified, nhưng log cập nhật lần này sẽ yêu cầu gói snapshot r16 trước deployment. Git vẫn 91 candidate paths và 0 staged; không commit/push.

## Historical live-integration snapshot — 2026-12-20 21:15:41 UTC; superseded above

- Đo host chỉ đọc: 5.68/15.19 GiB RAM trống; CPU 3 mẫu 11%, 9%, 22% (trung bình 14%); ổ D: còn 127.63 GiB. VMware báo 0 VM đang chạy, VirtualBox báo 0, không có Windows service Wazuh. Ngưỡng 6 GiB để khởi động guest chưa đạt; không khởi động VM.
- Xác nhận lại Git: `feature/final-live-integration` tại `2829c97818fe24d0a44c0862bfce3942f659fa77`, bằng `origin/main`; 71 candidate paths (51 tracked modifications, 20 untracked), 0 staged. Chấp thuận trước đây nêu 17 file/2 commit/push trên `feature/m07-wazuh`, không khớp branch và tập thay đổi hiện tại; không stage, commit hoặc push.
- Chữ ký GPG của metadata APT Wazuh vẫn NOT RUN: Windows chưa có GPG/GPGV. Winget có metadata package Gpg4win 5.1.2 nhưng chưa cài công cụ và chưa xác minh chữ ký. Không có VM, service, package, network, production DB hay Git history nào bị thay đổi.

## Wazuh/package và resource follow-up — 2026-12-20 21:07:24 UTC

- Tài liệu versioned 4.14 cho phép cài riêng Manager package và tắt Indexer connector; server guide định nghĩa Wazuh Server là Manager + Filebeat, chưa xác nhận Manager không Filebeat là topology được support. Local-file Collector plan cần isolated smoke test. APT index metadata báo amd64 package 4.14.11-1 kích thước 642,427,378 bytes; signed index/package checksum verification chưa chạy vì GPG/GPGV không có.
- Snapshot read-only 21:07:24 UTC: 5.79/15.19 GiB RAM free; CPU 3 mẫu là 2.85%, 3.48%, 0.91% (mean 2.41%); D: còn 127.63 GiB; không có Windows `Wazuh*` service. RAM dưới preflight 6 GiB nên guest chưa được bật. Chi tiết ở `docs/reports/m07-m10/M07-PROVISIONING-GATE.md` và `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.
- Không cài package, xác thực guest/SSH, đổi network, gửi VM power command, chạy production migration hoặc cập nhật Git history.

## Tiếp tục Browser UAT — 2026-12-20 20:47 UTC

- Đã thử khởi chạy lại current-source UAT chỉ trên `cyberlab_test`, schema tạm ở revision `20261221_02`, loopback `8012/5175`; health API trả 200.
- Desktop Windows đang khóa, Chrome không cho vào Guest mode; dừng UI trước login và không có thao tác app nào được gửi. Operator/Viewer current-source UAT vẫn NOT RUN, cần mở khóa desktop rồi tạo lại schema/process UAT cô lập.
- Hai process do lượt này khởi chạy đã dừng; schema chính xác do agent tạo đã được drop sau khi target guard xác minh DB/loopback/owner/revision. Không chạm `cyberlab`, port UAT cũ, VM, network hoặc Git history.
- Git read-only review sau cập nhật evidence: 69 candidate paths (49 tracked modifications, 20 untracked), 0 staged; HEAD vẫn bằng `origin/main`. Custom high-confidence scan trên 408 file: 0 credential/token/private-key và 0 user/workspace-specific path hits. RAM mới nhất 5.25 GiB free, CPU 34%; chưa đạt guest-start gate.

## Bổ sung xác minh current-source — 2026-12-20 20:27 UTC

- M03 và M04–M06 tiếp tục `ACCEPTED`; không thay đổi trạng thái nghiệm thu của M07–M14.
- Current-source Browser UAT Admin dùng schema ngẫu nhiên trong `cyberlab_test`: login, network create, VM interface link, IP assignment, network update, delete cancellation và audit actions PASS. Schema tạm được xóa bằng guard buộc đúng test database/loopback/migration role; process 5175/8012 được dừng. UAT process cũ trên 5174/8011 còn 3 established connections nên được giữ nguyên.
- Current-source Browser UAT Analyst PASS cho sampled authorization: navigation không hiện Users/Roles, direct `/users` hiển thị Access denied, Reports/Profile mở thành công. Operator/Viewer checks trên source mới vẫn NOT RUN. Schema tạm riêng của lượt này đã được drop sau khi xác minh `cyberlab_test`, loopback và migration role; 5175/8012 không còn listener.
- Phát hiện UI Audit chưa cung cấp entity filters/labels cho network/interface/IP; đã bổ sung entity options, action labels và regression assertion. Frontend 57/57 tests, lint, full-source typecheck và production build đều PASS sau sửa.
- Backend suite trước thay đổi UI: 163 passed + 13 subtests, 0 failed; Ruff, MyPy 74 files, compileall và Alembic graph PASS. Backend source không đổi trong targeted fix này.
- Production `cyberlab` vẫn ở `20261219_02`; Alembic head local `20261221_02`. Không chạy production migration, không nhập test data, không cài Wazuh, không đổi VM/network, không ghi Git history.
- RAM snapshot 20:27 UTC: 5.47/15.19 GiB free, CPU 2.3%, D: 127.63 GiB free; thấp hơn guest-start gate 6 GiB. Ubuntu guest chưa được khởi động.
- Working tree: branch `feature/final-live-integration`, HEAD `2829c97818fe24d0a44c0862bfce3942f659fa77` bằng `origin/main`, 68 candidate paths (48 tracked modifications, 20 untracked), 0 staged. Approval trước đây cho 17 paths/2 commits/push `feature/m07-wazuh` không khớp snapshot này; chưa stage/commit/push.

## Cập nhật gap closure sau acceptance M06

- M03 và M04–M06 tiếp tục giữ `ACCEPTED`; nội dung dưới đây là đóng khoảng trống MVP độc lập, không mở lại biên bản nghiệm thu cũ.
- GAP-06 network inventory đã được triển khai end-to-end trong working tree: PostgreSQL `CIDR`/`INET` tables, Alembic `20261221_02`, API CRUD networks/interfaces/IP, `networks:manage` Admin/Operator, server-side subnet validation, audit và React UI gọi API thật. Không có command thay đổi Windows/guest/hypervisor network.
- Verification hiện có: PostgreSQL integration 4/4 PASS trên schema ngẫu nhiên trong `cyberlab_test`; frontend 57/57 PASS; strict full-source typecheck PASS. Migration `20261221_02` chưa áp dụng vào `cyberlab`; production UAT/source deployment chưa chạy.
- Asset groups/tags và composite VM restart vẫn là gap riêng; Wazuh guest/source/benign event, production source/schema parity, real VM lifecycle và owner acceptance M07–M14 vẫn chưa hoàn tất. Kết luận dự án vẫn NOT READY.

## Snapshot trước current-source Browser UAT — 2026-12-20 UTC (đã supersede bởi cập nhật phía trên)

- M03 và M04–M06 giữ trạng thái ACCEPTED. M07–M10 và M11–M14 chưa được owner nghiệm thu; live acceptance còn mở.
- Dashboard security-source consistency, Admin password reset, VM unregister/archive và historical resource metrics đã có implementation/test trong working tree. Chi tiết gap và giới hạn production nằm tại `docs/reports/final-integration/MVP-GAP-REGISTER.md`.
- PostgreSQL `cyberlab` là revision `20261219_02`; Alembic head trong working tree là `20261221_02`, chưa áp dụng vào DB thật. Bốn relation `resource_metrics`, `networks`, `network_interfaces`, `ip_addresses` chưa tồn tại production. Runtime role least-privilege và loopback/HBA kiểm tra PASS.
- UI/API 5173/8000 và UAT 5174/8011 trả HTTP 200, nhưng OpenAPI trên cả hai backend thiếu route reset-password, resource-history và network inventory. Không restart/deploy process hoặc migrate DB trong lần rà soát này. UAT có 3 established TCP connections, nên giữ nguyên listeners/schema.
- Working tree branch `feature/final-live-integration`, HEAD bằng `origin/main` (`2829c97818fe24d0a44c0862bfce3942f659fa77`), 65 candidate paths (45 modified, 20 untracked), 0 staged. Phê duyệt Git gần nhất nêu tập 17 file/2 commit/push trên `feature/m07-wazuh`, không khớp state hiện tại.
- Backend regression 163 passed + 13 subtests; frontend 57/57; typecheck/lint/build, Ruff, Mypy 74 files, compileall ngoài source và Alembic graph PASS. Một warning Starlette/httpx còn lại.
- Host snapshot 19:53 UTC: 15.19 GiB total, 5.87 GiB free, CPU sample 10%, D: free 127.63 GiB; Wazuh Windows service count 0. Guest preflight yêu cầu >=6 GiB free nên chưa khởi động Ubuntu. Không có VM power/network/service/production DB mutation.
- Chờ owner chọn phương án Asset groups/tags, network write RBAC và composite VM restart contract. Wazuh genuine event pipeline, production migration/deploy, screen-reader speech và final owner acceptance tiếp tục BLOCKED/NOT RUN theo đúng lý do.
- Báo cáo cuối: `docs/reports/final-integration/FINAL-ACCEPTANCE-REPORT.md`; bước tiếp tục: `docs/reports/final-integration/RESUME.md`.

Các snapshot r14 và lịch sử bên dưới không được dùng làm bằng chứng cho source/runtime parity hiện tại.

## Snapshot r14 lịch sử — 2026-12-21 local (superseded)

- **Baseline:** M00 và M03–M06 vẫn owner-accepted. M01 guest routes/isolation chưa được xác minh. Không mở lại acceptance đã hoàn tất.
- **M07–M10:** software gate vẫn có bằng chứng PASS; 16 assertion rows còn BLOCKED vì thiếu guest/source/owner UAT; các milestone chưa được owner nghiệm thu. Không giả lập alert hoặc live event.
- **M11–M14:** 29 ticket VERIFIED, 4 IMPLEMENTED, 4 BLOCKED; 112 assertion rows: 97 PASS, 15 BLOCKED, 0 FAIL/NOT RUN; owner acceptance PENDING. Exact notification incident/alert links and summary-safe incident filtering are covered by frontend checks and isolated PostgreSQL RBAC tests. Tóm tắt tại `docs/reports/m11-m14/PROGRESS.md`.
- **Browser UAT:** PARTIAL trong Incognito trên `5174`/`8011`, chỉ dùng schema cô lập `cyberlab_test`. Admin/Analyst/Operator/Viewer, sampled UI/API RBAC, role matrix, CSV, notification empty state, session persistence, metadata simulation, Admin guard, validation, duplicate-submit và disable/enable đã được xác minh. Browser automation kiểm tra chính xác 390 CSS px trên 16 routes; keyboard traversal khớp cả 282 điểm focus hiển thị/bật trên 16 routes, cùng menu/notification focus. Chỉ lời đọc screen reader còn chưa xác minh. Frontend rerun 51/51 tests, lint và typecheck PASS; production build PASS ở lần kiểm tra trước. UAT không thay đổi `cyberlab`. Evidence: `docs/reports/m11-m14/BROWSER-UAT.md`.
- **Database:** trước thay đổi 2026-12-19, `cyberlab` revision `20261218_03`; custom-format backup được kiểm tra (280 archive entries, SHA-256 trong report). Theo chỉ đạo xử lý blocker, app migration chuẩn của dự án nâng lên `20261219_02`. Row counts của 27 bảng hiện hữu không đổi; thêm một catalog scenario cố định, không có alert/incident/notification/simulation row thật mới. Không import SQLite.
- **Runtime security:** runtime `cyberlab_app` và migrator vẫn tách biệt. Runtime SELECT/INSERT trên các bảng notification/simulation, chỉ update các cột được cấp, không DELETE và không sửa `notifications.event_key`; migration owner/grants đã được xác minh.
- **Runtime:** PostgreSQL 18 đang listen trên `127.0.0.1`/`::1`; backend `http://127.0.0.1:8000` và frontend `http://127.0.0.1:5173` đã khởi động lại bằng PID records của dự án sau read-only xác nhận không có VM job queued/running. Health/UI/Swagger trả HTTP 200; OpenAPI hiện có filter `incident_id` đúng với source; hai VM job counts cũ không đổi. Wazuh Windows service không có; VMware và VirtualBox read-only running-list đều trả 0 VMs.
- **Đồng bộ production 2026-12-21:** source code working tree khớp RC r14; archive SHA-256 sidecar và 386/386 manifest entries PASS. `cyberlab` xác minh ở Alembic head `20261219_02`; `alembic check` không thấy migration còn thiếu, schema 31 ORM tables khớp. Không chạy migration và không copy fixture từ `cyberlab_test`.
- **Dependency runtime:** venv dự án ban đầu có Paramiko 4.0.0; đã đồng bộ lên 5.1.0 theo constraint `>=5.0,<6.0`, `pip check` sạch và Wazuh parser regression 28/28 PASS. Frontend `npm ls --depth=0` PASS; Node 24.14.0/npm 11.9.0.
- **Wazuh live gate:** Manager/Agent/Collector chưa cài hoặc cấu hình. Host hiện còn 3.74 GiB RAM trống, guest Ubuntu vẫn tắt và chưa xác minh OS/SSH identity. Không boot guest, thay network, mở port, hay tạo alert thật. Chi tiết và SSH plan tại `docs/reports/final-integration/ENVIRONMENT-SYNC-2026-12-21.md`.
- **Hiệu năng M11–M14 đã ghi nhận:** API isolated sample trước đây 30 mẫu p50 11.33 ms/p95 12.00 ms/max 83.23 ms; notification fixture commit-to-WebSocket 10 mẫu p50 13.25 ms/p95=max 54.35 ms. Đây không phải Wazuh/live SLA; kiểm thử r14 đầy đủ được ghi ở mục Final QA bên dưới.
- **Git:** checkpoint M07–M14 nằm trên branch riêng `feature/m07-wazuh`; chưa merge `main` và chưa được xem là owner acceptance. Branch ancestry khác `origin/main` từ merge base; không rewrite lịch sử. Wazuh live slice còn BLOCKED; browser UAT PARTIAL; xem handover và `BROWSER-UAT.md`.

### Final QA rerun — release candidate r14 (snapshot lịch sử 2026-12-20)

- Backend clean environment: `153 passed`, `13 subtests passed`, 0 failed/skipped; còn 1 Starlette/httpx TestClient deprecation warning. Ruff, Mypy 63 files, compileall, `pip check`, `pip-audit --strict` và Alembic single-head/history PASS. Mọi DB integration chạy trong schema tạm của loopback `cyberlab_test` bằng runtime/migration roles riêng, không superuser; không còn schema test tạm sau suite.
- Frontend clean `npm ci` thêm 180 packages từ lockfile; 51/51 test PASS, full JS/JSX typecheck, ESLint, production build (1,618 modules) và `npm audit --omit=dev --audit-level=high` (0 vulnerabilities) PASS.
- Xử lý phát hiện dependency: nâng Paramiko constraint từ `<5.0` lên `>=5.0,<6.0`; fresh resolver cài 5.1.0 và Python audit không còn advisory đã phát hiện ở 4.0.0.
- RC `logs/releases/cyberlab-m11-m14-rc-20261219-r14.zip`: 386/386 file trong manifest khớp, SHA-256 sidecar khớp, không có path traversal, `.env`, database/dump. Source scan high-confidence: 0 finding trong 13 working-tree paths và 9,626 file đã giải nén/cài dependencies.
- Runtime sample cuối: CPU trung bình 3.3% trong 3 giây; free RAM 4.45→4.40 GiB (không xuống dưới ngưỡng 2 GiB); bốn process giữ listener CyberLab có tổng working set 208.2 MiB; D: còn 127.6 GiB. 20 yêu cầu loopback trước đó đều HTTP 200, latency p95 API 3.42–3.78 ms và UI 3.75–3.76 ms; đây là liveness sample, không phải tải chuẩn.
- Browser UAT đã được tiếp tục bằng tab Chrome Incognito do Computer Use cung cấp; không khởi chạy process/profile Chrome riêng. Responsive 390 px, duplicate-submit, disable/enable, roles, exports, simulation metadata, route sweep và keyboard order cho 282 điểm focus trên đủ 16 route được ghi trong `BROWSER-UAT.md`. Screen-reader speech là NOT RUN vì phiên hiện tại không hỗ trợ audio capture và Narrator không cung cấp accessibility state đọc được. Frontend chưa cấu hình axe/Playwright/Cypress scanner.
- Git không đổi history: branch `feature/m07-wazuh`, HEAD `2b0de0152915dfd28a9f9b8ce2286cf71a2812d9`, 0 staged; `origin/main` ahead 4 và local branch ahead 1. Chưa commit/push/merge. Báo cáo cuối: `docs/reports/final-integration/OVERNIGHT-QA-REPORT.md`.

## Cập nhật hiện tại — M07–M10 (2026-12-18)

### Rà soát chéo M00–M10 — 2026-12-18 23:14 UTC

- M00 và M03–M06 giữ trạng thái đã nghiệm thu; không mở lại hoặc thay baseline. M01 vẫn có hai việc cần owner/guest access: topology Metasploitable2 chưa thống nhất và xác minh route/isolation trong guest chưa hoàn tất.
- M02 từng ghi NOT RUN cho clean-room setup, pytest, lint/type-check. Rà soát hiện tại đã cài requirements-dev trong Python 3.14.3 venv dùng một lần ngoài repo; pip check, Ruff, Mypy (56 files), compileall với bytecode cache ngoài repo và full pytest đều PASS. Pytest: 144 passed + 13 subtests, 1 deprecation warning; chỉ schema tạm trong cyberlab_test. Frontend đã qua npm ci từ lockfile trong bản sao cô lập, typecheck, lint, 38 tests và production build. Đây là xác minh bổ sung sau M02, không viết lại kết quả lịch sử tại thời điểm M02.
- Theo phê duyệt giới hạn, VMware Ubuntu 64-bit được start một lần để quan sát read-only rồi soft-stop thành công. Guest tới màn hình GNOME login; VMware Tools hoạt động và có DHCP lease. Không nhập credential. Guest OS release, free RAM/disk, routes/listeners và egress vẫn chưa xác minh; NAT có khả năng outbound. VMware running list hiện bằng 0; Kali VirtualBox đang ở trạng thái saved (không chạy) sau lần kiểm tra start.
- Điều tra lỗi VirtualBox RPC cũ: VBoxSDS/VBoxSVC đang hoạt động và log hiện tại không có mã RPC. Một lần VBoxManage start Kali thành công (VM hiện không chạy qua UI); ACPI shutdown không tắt guest, nên đã lưu trạng thái bằng VirtualBox savestate để tránh hard-off. Kali hiện `saved`, không `poweroff`, và sẽ tiếp tục phiên đó ở lần mở kế tiếp. CyberLab button/API path chưa kiểm tra vì ghi job/audit vào DB thật.
- M07–M10 còn chặn ở provisioning Wazuh/guest facts, agent và alert thật, migration/data-write vào cyberlab, owner UAT, Narrator audio và Git publish. Các bước an toàn đã chạy; chi tiết prerequisite và thủ tục còn lại ở docs/reports/m07-m10/BLOCKERS.md và TEST-RESULTS.md. Không bắt đầu M11.

### Tiếp nối rà soát ticket và host — 2026-12-18 23:27 UTC

- Đối chiếu test evidence với trạng thái từng ticket: M09-010 và M10-003 có toàn bộ software assertions PASS, nên chuyển header từ IMPLEMENTED sang VERIFIED. Tổng ticket headers hiện là 22 VERIFIED, 3 IMPLEMENTED, 10 BLOCKED; 159 assertion rows vẫn 143 PASS, 0 FAIL, 16 BLOCKED, 0 NOT RUN. M07–M10 live/owner gates không đổi.
- VBoxManage read-only version/showvminfo/list và VMware running-list queries đều exit 0; Kali vẫn saved, không provider nào có VM đang chạy. Snapshot 23:27 UTC: 7.18 GiB RAM trống, PostgreSQL loopback-only Running, app ports đóng, Wazuh absent. VBoxSDS thấy Stopped ở snapshot đầu rồi Running (Manual) ở snapshot sau; không gọi lệnh service-control hoặc VM-power. Evidence TV-44.

- **Nhánh/nguồn:** `feature/m07-wazuh`, dựa trên baseline M03–M06 đã được nghiệm thu; HEAD ban đầu `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`. Mọi thay đổi hiện tại còn local/uncommitted; chưa stage, commit hoặc push.
- **Software:** vertical slices M07–M10 được triển khai; PostgreSQL tests chạy trên `cyberlab_test` và schema tạm, không migration hoặc ghi dữ liệu vào `cyberlab`. Frontend gọi API thật; UI không có alert/incidents mẫu.
- **Final verification:** backend full suite `144 passed, 13 subtests passed, 0 failed/skipped` (một Starlette/httpx deprecation warning); frontend Node suite `38 passed`; strict JS/JSX typecheck, ESLint, Vite production build (1,612 modules), Ruff, Mypy (56 source files), `pip check`, compileall dùng cache ngoài workspace đều PASS. Ticket matrix hiện có 143 PASS, 0 FAIL, 16 BLOCKED, 0 NOT RUN trên 159 assertion rows; M07-003-T01 được phân loại BLOCKED vì chưa đo footprint Manager-only thực tế. AlertsPage browser checks verified loading/empty/error/pagination/filters/forbidden/XSS/cancel; duplicate triage and Agent ID validation defects found in review were fixed and regression-tested. Incident persistence qua FastAPI app recreation PASS trên schema test cô lập.
- **Database bảo toàn:** chỉ đọc `cyberlab` qua migration role xác nhận revision `20261218_01`, chưa có các bảng M07–M10; không chạy migration lên DB thật. Runtime role không được quyền đọc Alembic metadata (least privilege expected). Không import SQLite.
- **Live gates:** Wazuh service/Manager/agent were not installed or changed. The latest provider/run-state sample (2026-12-18 15:14:13 UTC) showed 12 logical CPUs, 15.19 GiB visible RAM, 2.16 GiB free, CPU average 78.7% across five 1-second samples; PostgreSQL 18 Running, no Windows Wazuh service, and both hypervisors reported 0 running VMs. A separate resource-only sample at 15:36:58 UTC showed 2.20 GiB free and 80.7% mean CPU across three one-second samples; it did not refresh provider/service/disk state. Disk was last measured at 15:03 UTC. Three VMware configs and one VirtualBox VM are registered, none selected/guest-verified; no guest OS/resources/routes were read. M07-002/003/006/007, enrollment, benign alert, real ingestion and real alert→incident UAT remain BLOCKED.
- **Low-resource execution:** frontend Node tests use `--test-concurrency=1`; after a 2.43 GiB preflight, the frontend suite passed again (38/38, 1.67 s). The subsequent 15:43:02 UTC sample showed 1.68 GiB free and 84.5% mean CPU, below the 2 GiB floor, so work was deferred at that point. The backend suite was later rerun after its own preflight (see below). No temporary service/VM was started; no user-owned process was stopped. Recheck RAM before each intensive command; below 2 GiB defer it and release only agent-started temporary resources.
- **Resume resource sample:** 15:52:33 UTC had 2.18 GiB free and 88.1% mean CPU across three one-second readings. This resource-only sample did not refresh provider/service/disk state and is just 0.18 GiB above the floor after RAM previously fell below 2 GiB; intensive work remains deferred pending steadier headroom.
- **Sequential regression rerun:** after CPU counter cross-check at 22:35:58–22:36:00 UTC showed 10.9–11.4% CPU and 7.07 GiB free RAM, clean isolated frontend `npm ci`, JS/JSX typecheck, ESLint, 38 frontend tests, Vite build (1,612 modules), and full backend pytest all passed. Backend: 144 tests + 13 subtests, one deprecation warning, 34.97 s. Post-suite at 22:40:04 UTC had 6.96 GiB free RAM and 2.0% mean CPU. No live service/VM state was changed.
- **CPU attribution:** read-only counters at 22:24:39 UTC showed 100% total CPU and `MsMpEng` led the aggregate process counter at 1131.8%; no process/service was stopped. By 22:35:58–22:36:00 UTC, Processor(_Total) was 10.9–11.4%, corroborated by formatted CIM at 7%. CPU had eased; sequential frontend/backend regressions then passed without stopping or reconfiguring Defender.
- **Latest resource sample:** at 22:40:04 UTC free RAM was 6.96 GiB and mean CPU was 2.0% after the regression runs. The 22:34:21 host refresh found no running VMs or Wazuh Windows service, PostgreSQL Running, and C:/D: free space 25.97/129.72 GiB. No process, service, VM, or security setting was changed.
- **Wazuh version/topology:** Owner says latest overall is unnecessary and wants a light footprint. Official versioned 4.14 docs confirm the Manager package can be installed separately and the Indexer connector disabled; plan candidate is `wazuh-manager=4.14.11-1` from the official 4.x APT repository, no Filebeat/Indexer/Dashboard, local `alerts.json`. Quickstart's 4 vCPU/8 GiB/50 GB covers all central components, not Manager-only; no tested Manager-only sizing floor or explicit 4.14 maintenance duration is published. Guest, lifecycle, package signatures and isolation remain unverified. This is a component plan, not live-install approval. At 15:14 host free RAM was 2.16 GiB and CPU samples averaged 78.7%; this does not justify starting a guest now.
- **Wazuh actual services:** không tìm thấy service Windows Wazuh; VMware `vmrun -T ws list` không có running VM; VBox `showvminfo` cho Kali `poweroff`. Không đổi power state hay guest network. App Health/UI local trả HTTP 200 theo lần check trước; không đăng nhập hoặc ghi dữ liệu.
- **Continuation review (2026-12-18):** Existing Admin session was used for a read-only `/dashboard` view (TV-22): PostgreSQL-backed view showed four persisted VM observations, no configured security source and zero recorded alerts; no refresh/action/write was performed. Narrator was launched for an actual screen-reader attempt, but the native accessibility API could not read its state and audio capture was unsupported; TV-B06 remains NOT RUN. Narrator was then closed and its process absence verified. Corrected historical M07-stop wording and source notes to reflect owner acceptance of M03–M06 and the active M07–M10 authorization. No code changed and code tests were not rerun during this docs-only continuation.
- **Owner/Git:** M07–M10 chưa được nghiệm thu; approval bundle vẫn PENDING cho guest/service changes, existing-db migration, live alert write và Git commit/push. No force push/merge or commit was done. Không bắt đầu M11.
- Báo cáo đầy đủ, ticket matrix, manual owner UAT và blockers: `docs/reports/m07-m10/OVERNIGHT-HANDOVER.md`.

## Trạng thái hiện tại

- **M04–M06:** **ACCEPTED** bởi project owner ngày 2026-12-18. Báo cáo nghiệm thu chi tiết nằm trong `docs/reports/overnight/`; đợt rà soát hiện tại không mở lại nghiệm thu.
- **M00–M02:** giữ trạng thái lịch sử đã nghiệm thu/hoàn tất; không thay đổi phạm vi.
- **M03:** **ACCEPTED** bởi project owner ngày 2026-12-17; là baseline đã duyệt cho M04–M06.
- **M04:** software gate VERIFIED; **BUG-M04-002** được xử lý. Read-only smoke mới nhất tìm thấy 3 VMware VMs có bằng chứng dừng và 1 VirtualBox VM dừng; không có lệnh lifecycle chạy. M04 được owner chấp nhận.
- **M05:** software gate VERIFIED; migrations `20261217_03` và `20261218_01` được phê duyệt và áp dụng trên `cyberlab` bằng migration role riêng. Backup trước migration `20261218_01` được xác minh; revision, grants và row counts sau migration được kiểm tra.
- **M06:** 10/10 software ticket gates VERIFIED. Isolated `npm ci`, full-source ESLint, strict JS/JSX TypeScript check, 26 frontend tests và build 1607 modules PASS. Browser cô lập xác nhận provider refresh, Asset từ VM, chi tiết Asset, hủy unlink, dashboard counts và audit. Spoken screen-reader output là NOT RUN do không có audio input; real VM lifecycle và import SQLite thật vẫn NOT RUN theo giới hạn/phê duyệt riêng. M06 được owner chấp nhận.
- **Hiệu năng M11–M14 đã ghi nhận:** API isolated sample trước đây 30 mẫu p50 11.33 ms/p95 12.00 ms/max 83.23 ms; notification fixture commit-to-WebSocket 10 mẫu p50 13.25 ms/p95=max 54.35 ms. Đây không phải Wazuh/live SLA; kiểm thử r14 đầy đủ được ghi ở mục Final QA bên dưới.
- **Security correction:** job worker authorization is rechecked after the final provider discovery and executable resolution, immediately before CLI dispatch. A PostgreSQL regression revokes `vm:operate` while discovery is blocked and verifies failed/audited job state with zero adapter actions.
- **Database:** `cyberlab` ở Alembic head `20261218_01`; cột `assets.registration_source` và constraints mới được xác minh. Số dòng của cả 16 bảng trước/sau giữ nguyên (gồm users 3, roles 4, sessions 4, audit_logs 27, virtual_machines 4, assets 0, vm_assets 0, vm_jobs 2). Runtime grants được xác minh theo least-privilege; không import SQLite.
- **Kiểm tra lại M00–M06 (2026-12-18):** full backend 100 passed/13 subtests, Ruff, Mypy, compileall, Alembic head, 26 frontend tests, ESLint, whole-source typecheck, build, Markdown links, PostgreSQL loopback/pg_hba, read-only host-provider smoke và kiểm tra integrity dữ liệu `cyberlab` đều PASS. Không phát hiện lỗi dữ liệu cần sửa.
- **Dịch vụ local:** PostgreSQL 18, backend và frontend đang chạy; backend/frontend chỉ listen trên `127.0.0.1`. Repo-local `npm ci --prefix frontend --no-audit --no-fund` PASS sau khi quyền Modify được áp dụng đệ quy cho riêng `frontend/node_modules` bị ignore (676 mục, 0 lỗi); lockfile không đổi, 180 package được cài. Frontend 26 tests, lint, strict JS/JSX typecheck và build 1607 modules PASS. `scripts/start.ps1` PASS; UI, Swagger và Health trả HTTP 200. Chrome đã tải Dashboard và Host Resources bằng dữ liệu PostgreSQL thực ở chế độ chỉ đọc; 4/4 VM không có metadata capacity nên vCPU/RAM/storage được hiển thị Unknown và loại khỏi tổng. Lần đo host là CPU 88.5%, RAM 87% (khoảng 1.9 GB còn trống), chỉ là ảnh chụp tại thời điểm kiểm tra. Không có migration, ghi dữ liệu ứng dụng hoặc thao tác power VM.
- **Git:** branch `feature/m07-wazuh`; chưa stage/commit/push/merge. Read-only ancestry: local HEAD có 1 commit riêng và `origin/main` có 4 commit riêng từ merge base. `git diff --check` và cached check PASS; không stage. Final secret-pattern scan: 13 working-tree paths và 9,626 file candidate, 0 finding; `.env`, node_modules, cache và logs được Git ignore. Git publication và Wazuh live slice còn BLOCKED/PENDING; browser UAT PARTIAL; xem handover và `BROWSER-UAT.md`.
- **Bảo mật:** sau một lỗi diagnostic lặp lại URL migration cục bộ, mật khẩu role `cyberlab_migrator` được xoay vòng và chỉ lưu trong `backend/.env` bị ignore; kết nối mới tới cả `cyberlab` và `cyberlab_test` được xác minh. Không đổi quyền role hay nội dung database. Xem RECOVERY-LOG.md.
- **Next:** Hoàn tất owner UAT/phê duyệt các blocker đã liệt kê trong M07–M10 handover; sau đó chỉ tiếp tục theo phê duyệt milestone. M11 chưa bắt đầu. Không mở lại M03–M06.

- **PASS — Approved M05 app migration:** Owner phê duyệt áp dụng `20261217_03`; backup custom-format local được kiểm tra danh sách archive và SHA-256 trước khi nâng từ `20261217_02`. Chạy lại `--target app` đạt no-op tại head.
- **PASS — Data preservation:** trước/sau migration: users 3, roles 4, sessions 3, audit_logs 15 và legacy tables 0 không đổi; migration thêm 3 permissions và 5 role_permissions. Sau đó, live read-only discovery lưu 2 provider observations, 1 VM stopped và 2 sync records; assets/links/jobs còn rỗng, không tạo dữ liệu giả.
- **PASS — Runtime grants:** migration/runtime roles tách biệt; runtime không có membership, ownership, database/schema DDL hay grants cho PUBLIC; quyền mỗi bảng/sequence khớp allowlist migration.
- **PASS — Live service smoke:** UI HTTP 200, `/api/v1/health` HTTP 200; protected hypervisor/assets/jobs endpoints trả 401 khi không có session như mong đợi; runtime DB role SELECT được các bảng M05 mới.

## M03 — PostgreSQL, Authentication and Access Management (historical checkpoint before M04–M06)

### Kiểm kê source trước thay đổi

- **Code legacy:** React/Vite pages/API calls cho VM, host resources, alerts, network topology và audit; FastAPI legacy routes; hypervisor integrations. Một số mode cũ mô phỏng hành vi; không coi chúng là trạng thái live.
- **Code M03 mới:** PostgreSQL SQLAlchemy/Psycopg, models/repositories/services, Alembic, SQLite importer chỉ đọc nguồn, Argon2id/session/CSRF/rate-limit, auth/user/role/audit/dashboard REST APIs và React Login/Overview/Users/Roles/Profile/Audit.
- **Runtime scope:** VM lifecycle action legacy trả 501 trong M03; không thay đổi VM. Không import SQLite vào `cyberlab`.

### Trạng thái môi trường và kết quả xác minh

- **PASS — PostgreSQL local:** service `postgresql-x64-18` chạy phiên bản 18.7; chỉ listen `127.0.0.1` và `::1` trên 5432; host rules SCRAM giới hạn loopback.
- **PASS — Provisioning:** người dùng chạy provisioner thành công; `cyberlab` và `cyberlab_test` được tạo khi chưa tồn tại. Role `cyberlab_app` kết nối được cả hai DB và không phải superuser. URL chỉ ở `backend/.env` bị ignore; không ghi credential vào repo.
- **PASS — Runtime database least privilege:** role/database/schema ownership là `cyberlab_migrator`; runtime không có role flags đặc quyền, memberships, object ownership, CREATE/TEMP hay audit UPDATE/DELETE.
- **PASS — BUG-M03-001 migration:** test hồi quy xác minh revision graph nhận `20261217_01 -> 20261217_02`; empty schema init, head idempotence, unknown revision/schema, missing runtime role, data preservation, privilege checks và unsupported branch đều đạt.
- **PASS — App migration:** `cyberlab` được nâng từ `20261217_01` tới `20261217_02` chỉ sau khi test suite đạt. Lần chạy lại `--target app` là no-op; row counts giữ nguyên: 2 users, 11 audit logs, 0 legacy rows.
- **PASS — Test migration:** `python -B -m app.tools.db_migrate --target test` dùng migration role riêng, chạy trong schema ngẫu nhiên tạm ở `cyberlab_test`, rồi chỉ drop schema đó.
- **PASS — Migration lifecycle:** `pytest tests -q -ra` kiểm tra upgrade/downgrade/upgrade, 11 tables, PostgreSQL constraints/indexes, JSONB và timestamptz trong schema cô lập.
- **PASS — PostgreSQL backend suite:** từ `backend`, `python -B -m pytest tests -q -ra` — 27 passed, 13 subtests passed, 0 failed/skipped; một Starlette/httpx TestClient deprecation warning.
- **PASS — SQLite copied-data migration:** bản sao nằm trong ignored `.cache`; `--apply` chỉ ghi vào `cyberlab_test`. Đối chiếu từng giá trị: 4 VM, 3 alerts, 1 audit log chính xác; hash file gốc trước/sau không đổi. Không import vào `cyberlab`.
- **PASS — Frontend API tests:** `npm test` — 4 passed.
- **PASS — Frontend lint/build:** `npm run lint` đạt; `npm run build` với Vite 6.4.6 đã build 1,592 modules.
- **PASS — Backend Ruff (M03 scope):** các module auth/database/migration/tests của M03 đạt `All checks passed`.
- **FAIL — Full backend Ruff:** chạy trên toàn `app tests migrations` phát hiện 7 import-order/unused-import findings ở `api/router.py`, legacy `api/routes`, `core/database.py`, `core/settings.py`, `main.py` và bootstrap test; các file không thuộc thay đổi M03 nên được giữ nguyên.
- **PASS — Backend Mypy:** `mypy` — no issues in 29 source files.
- **PASS — Python compileall:** compileall với pycache redirect vào `.cache/python-bytecode` thành công; không ghi bytecode vào source.
- **PASS — PowerShell syntax:** parser chấp nhận cả 4 scripts provisioning/hardening/start/stop.
- **PASS — App startup:** `scripts/start.ps1` khởi động backend/frontend; readiness health và frontend root đều HTTP 200. URLs hiện sẵn sàng: `http://127.0.0.1:5173`, `http://127.0.0.1:8000/docs`, `http://127.0.0.1:8000/api/v1/health`.
- **PASS — Bootstrap policy adjustment:** theo yêu cầu kiểm thử local, prompt first-admin chấp nhận 6–256 ký tự; kiểm thử xác nhận biên 5/6/12/257. Tạo user và đổi password qua API vẫn yêu cầu tối thiểu 12.
- **PASS — Browser prior M03 check:** Admin login/session persistence sau reload, dashboard, users, roles, profile, audit, user CRUD, RBAC, logout và protected route đã được kiểm tra trước acceptance review trên PostgreSQL.
- **BLOCKED — Browser final retest:** computer-use không kích hoạt được cửa sổ Chrome (`failed to activate captured window`) sau một lần refresh/retry; không đánh dấu UI final là PASS. App vẫn chạy để người dùng mở trực tiếp.
- **PASS — Final Git workflow:** staged diff check and custom secret scan passed; commit `5c10f7a4871d7d4e9c7d060142cd8b6e287e875a` was pushed fast-forward to `feature/m03-authentication`; `git ls-remote` matched the remote hash. `gitleaks` is not installed and is not reported as PASS.
- **PASS — Git history preservation:** feature branch matched its remote before the change and shares existing repository history; `origin/main` remains `88253817c43c8d53de1d2b9e03e702e8e5190f13`. The branch was not rebased, force-pushed or merged with main.

## M01 — Infrastructure

- Báo cáo local ghi nhận host, hypervisor, inventory VM, tài nguyên khai báo, adapter/subnet, route, forwarding và trạng thái firewall từ các nguồn read-only; mỗi nhóm dữ liệu có nguồn và thời điểm.
- Thông tin lấy từ sơ đồ/config được phân biệt với guest facts. Guest OS/IP, reachability, guest-to-guest và guest-to-Internet vẫn `unverified` hoặc **NOT RUN** khi không có quan sát trực tiếp.
- Topology Metasploitable2 còn mâu thuẫn giữa tài liệu; không tự chọn cấu hình hoặc thay đổi VM/mạng. Cần quyết định trước M08.
- **PASS — Report review:** báo cáo hiện có được rà soát, có timestamp, lệnh/nguồn và trạng thái xác minh; nội dung host/VM chi tiết được giữ local theo quy tắc bảo vệ inventory.
- **NOT RUN — Guest/network isolation tests:** không đăng nhập guest, không khởi động VM, không ping/reachability test; không đánh dấu isolation end-to-end là đạt.
- **Cập nhật cross-milestone:** một lần start/soft-stop guest đã được owner phê duyệt chỉ để quan sát. Console dừng ở login, vì vậy route/isolation vẫn BLOCKED; trạng thái không khởi động VM ở checkpoint M01 là lịch sử và không mô tả lần kiểm tra mới.
- **NOT RUN — Application tests/lint/build:** M01 chỉ ghi nhận hạ tầng; không có thay đổi source.
- **PASS — Infrastructure safety:** không cài phần mềm, không đổi VM/NIC/route/firewall và không chạy simulation.

## M02 — Project Bootstrap

- Tạo cấu hình backend có validate: chỉ nhận `127.0.0.1`, port từ 1 đến 65535; runner `python -m app.run` đọc backend `.env` trước root `.env` legacy. Vite bind `127.0.0.1` và proxy `/api`, `/api/v1` tới `127.0.0.1:8000`.
- Thêm `GET /api/v1/health` response đúng `{"status":"ok"}`; legacy `/api/health` cũng không trả host/mode/path/secret. Test dùng app factory với DB initializer no-op, không ghi database local.
- Tạo README/setup Windows riêng cho backend và frontend, env samples riêng và development requirements. Cập nhật root README, operations guide, API contract, test plan và startup script.
- Sửa TD-001 bằng import `useState` còn thiếu. Backend test suite có 6 test; compileall workaround và frontend build được kiểm tra bên dưới.
- **PASS — Backend automated tests:** `backend\.venv\Scripts\python.exe -m unittest discover -s tests -v` (chạy từ `backend`) — 6 tests PASS, gồm HTTP health qua loopback.
- **PASS — Python compileall với cache redirect:** `backend\.venv\Scripts\python.exe -X pycache_prefix=<cache> -m compileall -q backend\app backend\tests backend\main.py`; dùng `.cache\python-bytecode` như lệnh mẫu trong `docs/10-operations.md`, bytecode nằm trong cache ignored.
- **BLOCKED — Python compileall mặc định:** `backend\.venv\Scripts\python.exe -m compileall -q backend\app backend\main.py` bị WinError 5 khi Windows replace `.pyc` trong `__pycache__`. Không đổi ACL; dùng cache redirect đã PASS. TD-004 được MITIGATED.
- **PASS — Frontend build:** `npm.cmd run build --prefix frontend -- --configLoader runner --outDir ..\.cache\m02-frontend-final-70a2c922697a4126a9bf06c32bbd3ec4 --emptyOutDir=false` — Vite 6.4.6, 1,587 modules, 3.27s. TD-001 được RESOLVED.
- **PASS — PowerShell syntax:** AST parse `scripts/start.ps1` và `scripts/setup.ps1`.
- **NOT RUN — Pytest runner:** chưa cài trong venv; không cài dependency. Sáu test đã chạy bằng `unittest`. `requirements-dev.txt` yêu cầu pytest từ 8.4 vì tài liệu chính thức xác nhận hỗ trợ Python 3.14 từ phiên bản này; [pytest changelog](https://docs.pytest.org/en/stable/changelog.html), [Python compatibility policy](https://docs.pytest.org/en/stable/backwards-compatibility.html).
- **NOT RUN — Clean-room dependency install:** không cài dependency trong M02; setup được ghi hướng dẫn nhưng chưa kiểm tra từ venv sạch.
- **NOT RUN — Lint/type check:** chưa có scripts/tool tương ứng. Không có test/build nào báo FAIL; compileall mặc định được phân loại BLOCKED.
- **Đóng khoảng trống sau M02:** các dòng NOT RUN ở trên mô tả đúng thời điểm M02. Trong rà soát 2026-12-18, backend được cài sạch trong venv tạm và full pytest, Ruff, Mypy, compileall cache ngoài repo đều PASS; frontend clean install/typecheck/lint/tests/build cũng PASS. Không cần thay dependency dự án hoặc cài phần mềm host.
- **Wazuh compatibility (read-only, 2026-12-17; follow-up 2026-12-18):** initial research compared Wazuh 5.0 and its all-in-one footprint. Follow-up confirmed Wazuh 4.14 has a separately installable Manager package, supports disabling its Indexer connector, and writes alerts locally as JSON; see `docs/reports/m07-m10/M07-ACCEPTANCE.md`. The 4.14 all-in-one Quickstart still lists 4 vCPU/8 GiB/50 GB for the three central components. The vendor gives no tested Manager-only sizing floor or explicit 4.14 maintenance duration; no guest was selected or modified.
- **Nguồn chính thức:** [Wazuh Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Wazuh Quickstart requirements](https://documentation.wazuh.com/current/quickstart.html).
- Không cài dependency, không sửa database/schema, không thao tác VM/mạng/firewall; không triển khai M03.

## M00 đã thực hiện

- Tạo docs/architecture/project-structure.md làm nguồn chuẩn cho cây repo, layer responsibilities, dependency direction, domain mapping và naming.
- Đồng bộ AGENTS.md, PROMPT.md, README.md, TASKS.md, PROGRESS.md, CHANGELOG.md và các architecture/UI/roadmap/legacy integration references.
- Chuẩn hóa Backend Layered Architecture, Frontend Hybrid Feature-based Architecture, modular monolith, Repository/Service/Adapter patterns và internal events.
- Giữ nguyên business requirements trong docs/01-product.md, API contract trong docs/04-api.md, database schema trong docs/03-database.md và các giá trị hạ tầng đã ghi nhận.
- Cập nhật .gitignore, .gitattributes và .editorconfig; cấu hình local branch và origin.
- Tạo `docs/development/technical-debt.md`, ghi TD-001–TD-004, trạng thái xác minh và milestone xử lý; không sửa chức năng.
- Không tạo cây source đích, không đổi API/schema, không cài package; 67 file M00 đã stage, rà soát và publish. Báo cáo M01 giữ local.

## Kết quả kiểm tra thực tế — M00

- **PASS — Markdown consistency:** audit M00 trước đây kiểm tra 21 files và 77 tham chiếu tới 13 file docs/infrastructure. Liên kết của debt register mới được kiểm tra riêng trước commit.
- **PASS — Frontend build qua thư mục output mới:** `npm run build -- --configLoader runner --outDir .build-verification --emptyOutDir=false`; Vite 6.4.6, 1,587 modules, built in 3.81s. Thư mục output tạm đã được xóa.
- **FAIL — Frontend build mặc định:** `npm run build` dừng với EPERM khi Node ghi file tạm trong `frontend/node_modules/.vite-temp`; build thay thế ở trên PASS.
- **PASS — Python syntax (AST):** Python AST parsed 22 file bằng `python -` trong bộ nhớ. Đây chỉ là kiểm tra cú pháp, không xác nhận compile/ghi bytecode.
- **BLOCKED — Python compileall:** `python -m compileall -q backend\app backend\main.py` bị Windows `WinError 5` khi ghi `.pyc` trong `__pycache__`; không có kết quả compileall đạt. Theo dõi ở TD-004/M02.
- **NOT RUN — Backend automated tests:** repository chưa có test suite; TD-003 được gán M02.
- **NOT RUN — Lint/type check ứng dụng:** frontend MVP hiện là JavaScript; package scripts chỉ có dev/build/preview, không có lint hoặc typecheck. markdownlint-cli2, TypeScript compiler và ESLint không được cài; không cài tool trong M00.
- **NOT RUN — VM/network/attack checks:** không có kiểm thử VM, mạng hoặc tấn công.

## Git và GitHub

- Git 2.52.0.windows.1 và GitHub CLI 2.106.1 đã được xác minh; `gh auth login --web` hoàn tất, credential được lưu bởi GitHub CLI ngoài repository.
- `origin` đúng. `origin/main` hiện ở `b380e587fc54a50de0834df205dca0f3a59cdfac`, merge commit PR #1 của GitHub; hai parent là `d3ad9c0` và feature commit `b89de8e`. Đây là thay đổi remote quan sát được trong phiên này, không do agent tạo.
- Git identity (`user.name=HHyter`) đã được lưu cục bộ trong `.git/config`; email không ghi vào tài liệu.
- Quyền ghi Git metadata được kiểm tra thành công qua quyền nâng cao. Sau khi xác nhận tree của `origin/main` trùng với `origin/feature/m00-architecture`, local feature được fast-forward tới `b380e58` không tạo merge commit; không reset hard/rewrite.
- 67 file M00 đã stage; báo cáo M01 vẫn local. `git diff --cached --check` PASS, secret marker scan PASS, file ignored không bị stage. Commit `5a58d48` đã push; không merge.
- Rà soát 67 file M00 không bị ignore (loại báo cáo M01 khỏi commit dự kiến): không thấy private-key marker hoặc prefix token phổ biến. Database `backend/data/cyberlab.sqlite3` và các JSON inventory local đều được `.gitignore` loại trừ.
- Đã loại absolute host paths/VM UUID khỏi `docs/02-architecture.md` và `.env.example`; mẫu executable path/ingest token để trống. `.gitignore` bổ sung VM config, disk và state artifacts.
- Commit M00 `5a58d48` và progress commit `b89de8e` đã push. Branch: https://github.com/HHyter/CyberLab/tree/feature/m00-architecture. Không force-push hoặc merge vào `main` do agent thực hiện.

## Mâu thuẫn còn mở

1. **Metasploitable2:** docs/02-architecture.md ghi [địa chỉ private đã lược khỏi bản public] trên segment cô lập, còn topology ảnh và infrastructure/network-topology.md ghi [địa chỉ private đã lược khỏi bản public] trên VMnet1. Cần người dùng quyết định trước M08; không thay đổi mạng/VM trong M00.
2. **Wazuh:** endpoint push hiện có được giữ trong source và ghi rõ là legacy. Kiến trúc đích dùng collector host-initiated/read-only theo docs/02, docs/06 và docs/07; không mở backend ra guest network.
3. **GitHub synchronization:** GitHub đã tạo merge commit PR #1 `b380e58` với feature `b89de8e` làm parent. Nhánh local được fast-forward tới commit đó để các tài liệu bổ sung tiếp tục trên lịch sử hiện hữu; agent không merge vào `main` hoặc rewrite history.

## Nhật ký

| Ngày | Milestone | Kết quả | Trở ngại / bước tiếp |
|---|---|---|---|
| 2026-12-17 | M00 — Architecture Standardization / GitHub setup | 67 file M00 đã rà soát và push; ancestry được xác minh sau merge PR #1. Tạo debt register TD-001–TD-004; mọi kiểm tra ghi đúng PASS/FAIL/BLOCKED/NOT RUN. | Topology Metasploitable2 vẫn cần quyết định trước M08; M01 chưa triển khai. |

## Cổng phê duyệt

M00 đã được nghiệm thu và publish trên `feature/m00-architecture`. Dừng tại đây chờ người dùng nghiệm thu; M01 chưa triển khai và báo cáo M01 vẫn local.

## Host headroom recovery — 2026-12-21 16:07 UTC

- Host free RAM has recovered to 2.76 GiB while `dedicated Wazuh VM` remains the sole running VM. Installer is still awaiting owner input; no additional workload or installation was started.

## Ubuntu Server and SSH reachability update — 2026-12-21 16:20 UTC

- Owner-visible VMware console now shows Ubuntu Server 24.04.5 LTS x86_64 (kernel 6.8.0-155-generic) booted to a logged-in shell. This supersedes installer-waiting statements above. The VM is intentionally CLI-only; CyberLab remains the management GUI and Wazuh Dashboard is out of scope.
- Read-only VMX/host checks confirm NAT (VMnet8) + host-only VMnet1, no bridged NIC, and host TCP/22 reachability on the NAT segment. WSL OpenSSH host key matches the public key shown by cloud-init in the owner console screenshot and is pinned under a local alias outside Git. No client key or SSH authentication was used.
- Guest login banner reports `/` size 27.86 GB with 23.2% used, while VMX disk capacity is 60 GiB. Exact partition/free-byte evidence is still needed before the Wazuh 20 GiB `/var/ossec` free-space gate can pass.
- Latest host RAM sample is about 2.71 GiB free; no Wazuh package or heavy workload was started. No guest command, firewall/network, database, existing VM or Git history was changed in this checkpoint.
- Owner has now directed continuation without waiting for more host RAM. The immediate prerequisite is guest-side read-only disk/interface/route/listener evidence; after that continue with Manager setup and the separate Windows host Agent. Wazuh Manager/Agent packages conflict and cannot coexist on one OS.

## Wazuh integration continuation — 2026-12-21 16:45 UTC

- Owner directed completing the integration and said not to hold for insufficient host RAM. Current read-only sample: 2.54 GiB free at 16:37; D: 115.32 GiB free; exactly one VMware VM running (`dedicated Wazuh VM`). No host Wazuh service and no host listeners on 55000/1514/1515. Production PostgreSQL and CyberLab services remain loopback-bound; no database write or process restart occurred.
- Re-inspected the downloaded, verified Wazuh Manager 4.14.11-1 package without executing it. Its maintainer scripts contain no explicit fresh-install service start (they stop/restart only on upgrade); shipped config enables Indexer/vulnerability and 1514/1515 listeners by default. Plan first install, then harden config and bind to VMnet1 before explicit service start.
- Selected the Windows 11 Pro x64 host (build 26300) as the separate Agent endpoint, avoiding another VM. Downloaded official Agent 4.14.11-1 MSI to `%TEMP%`; Authenticode **Valid**, signer Wazuh, Inc, SHA-512 verified. Agent install/service, Manager/API/SFTP, firewall rules and FIM test remain NOT RUN.
- Owner was asked to return a read-only guest inventory covering exact `/var/ossec`-volume free bytes, RAM, both interfaces/routes/listeners, SSH/firewall status and the existing host-key fingerprint. Until that output arrives, do not start Manager or open the guest listeners.

## Wazuh Collector bootstrap hardening — 2026-12-22 03:05 UTC

- Guest facts now have owner-provided read-only evidence: Ubuntu Server 24.04.5 amd64; 2 vCPU/3.8 GiB RAM; NAT + VMnet1 without a bridge; root LV 55 GiB and 48,322,830,336 bytes free. Host-only SSH host key matches the locally pinned fingerprint. NAT egress remains enabled; physical-network bridge isolation is verified, full egress isolation is not.
- A non-mutating Windows preflight for the signed Manager 4.14.11 package, pinned host key, `ens193` target and host-only route returned **PASS**. Host read-only TCP/22 is reachable; gateway TCP/55000 remains closed. No guest package, firewall, service, database, or VM state was changed.
- SFTP provisioning is now designed to preserve the Collector contract path `/var/ossec/logs/alerts`: a distinct host Ed25519 key, an IP-specific host-key pin, `from=` host-only source restriction, key-only `internal-sftp -R`, root-owned chroot, read-only bind mount and write-probe. Its exact live behavior remains NOT RUN.
- Regression after fixing a static test expectation: `python -B -m unittest discover -s scripts/tests -v` **20/20 PASS**. `bash -n` for the guest script and PowerShell AST parse **PASS**. No guest install/configuration was executed.
- The dedicated local SSH management private key ACL was tightened to the current Windows account and SYSTEM only. The initial PowerShell `Set-Acl` attempt failed before changing ACL because setting the owner required unavailable `SeSecurityPrivilege`; a file-scoped `icacls` DACL update then passed verification. The production ACL helper was changed to use `icacls`, and the helper itself passed against the existing key.
- **BLOCKED:** guest SSH key bootstrap still needs an interactive owner-entered Ubuntu credential; the key-only probe was rejected. The API gateway also still needs a dedicated Wazuh Collector user and live RBAC proof before Collector enablement. No credentials were taken from chat or saved in source.
- High-confidence secret scan after changes returned 0 hits; `git diff --check` and cached check passed with 0 staged files. No stage/commit/push or M15 work.

## Wazuh Windows PowerShell preflight recovery — 2026-12-22 03:19 UTC

- Fixed a Windows PowerShell 5.1 native-argument regression: direct invocation dropped the empty `ssh-keygen -P` argument and `ssh-keygen` rejected the command. The provisioner now uses `ProcessStartInfo` with an explicit empty passphrase and a timeout, so encrypted keys fail closed without prompting.
- **PASS:** no-apply provisioner preflight for the existing pinned Ubuntu identity, local package digest, VMnet1 host address and `ens193`; `py -3 -m unittest discover -s scripts/tests -v` (20/20); PowerShell parser; `bash -n`; Python AST; `git diff --check` and cached check.
- **BLOCKED:** a one-shot pinned-host-key SSH attempt with `BatchMode=yes` was rejected because the guest has not authorized the local public key. The interactive password bootstrap and sudo prompt were not entered by the agent; there was no authenticated guest session or guest-side mutation.
- No Wazuh package/service, guest firewall, application database, VM power state, network setting, or Git history changed. Worktree remains unstaged on `feature/final-live-integration` at `bcc9ca135613831267b81edbfb3e8b52105a03aa`.
## Current verified checkpoint — 2026-12-22 04:42 UTC

- Wazuh Manager 4.14.11 on `dedicated Wazuh VM` is operational for verified, read-only API and SFTP access. The API inventory returned only built-in manager agent `000:active`; no separate Windows Agent is installed.
- The collector API client verified Manager 4.14.11 and one active local agent. Host-key-pinned SFTP returned source metadata only (`1,139,429` bytes reported, zero payload bytes, old history skipped); no alerts were parsed or persisted.
- Production database remains at `20261221_03`; `db_migrate --verify-head` passed read-only. PostgreSQL is Running. Production/UAT API health returned 200; both UIs/APIs remain loopback-only. UAT process 8011 still exposes the older 66-path OpenAPI document; production API 8000 exposes 78 paths.
- Targeted verification: backend Wazuh + PostgreSQL tests **58/58 PASS**; Wazuh provisioning/gateway helper suite **28/28 PASS**; Ruff and helper `py_compile` **PASS**. Existing current-source Browser UAT remains as previously recorded (61 frontend tests, lint, typecheck and build PASS; screen-reader speech NOT RUN).
- **BLOCKED:** Windows Agent installation needs an elevated Windows Administrator session; guest policy does not currently expose agent listener/enrollment ports. **BLOCKED:** production Collector ingestion and genuine FIM event path remain disabled pending a scoped approval to write one real event into `cyberlab` and verify downstream notifications/audit/export.
- **NOT RUN:** spoken screen-reader assertion and live VM lifecycle UAT. M07–M14 owner acceptance remains pending; no M15 work.
- Host free RAM was 3.02/15.19 GiB; only `dedicated Wazuh VM` is running. Git remains on `feature/final-live-integration` at `bcc9ca135613831267b81edbfb3e8b52105a03aa`; changes are local and unstaged. No Git publication was done.

### Guest-only read-only follow-up — 2026-12-22 04:49 UTC

- Pinned key-only SSH succeeded without a password. Ubuntu Server 24.04.5 x86_64 reports 3,204,030,464 bytes available RAM and 46,479,396,864 bytes free on the 55 GiB root volume (also `/var/ossec`).
- `wazuh-manager.service` and `cyberlab-wazuh-api-gateway.service` are active. Manager `4.14.11-1` is installed; no separate Wazuh Agent, Indexer, Dashboard or Filebeat package is installed. API lists only built-in agent `000:active`.
- Listener scopes: SSH/22 wildcard; agent listener/1514 VMnet1; gateway/55000 VMnet1; raw API/55001 loopback; enrollment/1515 absent. The latest `sudo -n ufw status verbose` could not read policy because sudo requires authentication. Prior privileged evidence allows only host-side 22/55000 and excludes 1514; no rule was changed.
- No guest file/config/service changed; Collector remains disabled.

### Host-only reachability — 2026-12-22 04:54 UTC

- TCP probes from Windows: 22 and 55000 reachable; 1514, 1515 and loopback API 55001 do not respond. No app payload or enrollment request was sent.
- Guest FIM config is not readable without sudo; no config, monitored file, firewall or service change was made.

### Wazuh genuine isolated UAT — 2026-12-22 05:44 UTC

- Sửa parser Wazuh cho sentinel `lastKeepAlive` năm 9999 của agent nội bộ `000`; giá trị được giữ là unknown (`NULL`) thay vì làm lỗi truy vấn PostgreSQL. Regression liên quan: **59 passed**; Ruff và `py_compile` **PASS**.
- **PASS trong UAT cô lập:** FIM event thật 562/rule 554 đi từ Wazuh Manager 4.14.11 qua Collector vào schema `cyberlab_test.m12_test_164f760d21a644baa506437ee4b6ab8a`, rồi xuất hiện ở alert detail, incident, notification, audit và hai API CSV.
- Đã vô hiệu hóa test policy, xóa đúng marker test theo hash, khôi phục và xác minh hash cấu hình Manager ban đầu; Manager hoạt động. Dừng backend/UI tạm trên 8012/5175.
- Production `cyberlab` không bị ghi; revision vẫn `20261221_03`. **BLOCKED:** cần Windows Administrator để cài Agent riêng và phê duyệt scoped network/enrollment; Collector production chưa bật. **NOT RUN:** live VM lifecycle và kiểm thử screen reader bằng giọng nói. M07–M14 chưa được owner nghiệm thu; không mở M15.
- Tài nguyên host tại mẫu 05:44 UTC: RAM khả dụng 3.11/15.19 GiB, CPU trung bình 3.8% trong 5 mẫu 1 giây, ổ D còn 112.66 GiB. Không restart production app, chạy migration, đổi mạng hoặc Git.

### Runtime source sync — 2026-12-22 05:58 UTC

- Controlled restart theo script dự án đã nạp source hiện tại vào backend/frontend loopback; startup preflight chấp nhận database `cyberlab` và runtime non-superuser. `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`.
- **PASS:** production UI 5173, API health/OpenAPI 8000, UAT UI 5174 và API health 8011 trả 200; listener cả bốn cổng chỉ là `127.0.0.1`. DB vẫn ở Alembic head `20261221_03`; không migration hoặc ghi dữ liệu.
- UAT tạm 5175/8012 vẫn tắt. Fix parser đã được load trong backend mới; production Collector vẫn tắt.
- **BLOCKED:** cài Windows Agent và host-only transport/enrollment cần elevation/phê duyệt thay đổi; production event test cần phê duyệt ghi event thật. **NOT RUN:** power action VM và speech screen-reader.
- Git vẫn ở `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 42 candidate files còn local, zero staged. Không commit/push; runtime hiện dùng working tree chưa có checkpoint Git tương ứng.

### UAT process cleanup gate — 2026-12-22 06:01 UTC

- Confirmed old UAT ports 5174/8011 belong to repository-managed PIDs recorded under `logs\uat`; current-source temporary pair 5175/8012 is already stopped.
- The host rejected a guarded request to stop the exact verified UAT backend parent/child and frontend before any process was terminated. Read-only recheck confirms 5174/8011 remain active. Production 5173/8000 and the UAT database were untouched.
- UAT process shutdown is **BLOCKED by host process-control policy**; the owner must stop those project-owned processes or provide an execution path allowed to terminate the verified PIDs. No test schema was deleted.
- Guest read-only SSH at 05:44 used owner-provided authentication through a hidden local prompt. The credential was not put in command arguments or repository files; it had already appeared in chat, so rotate it before use beyond this isolated lab.

### Official Wazuh version recheck — 2026-12-22 06:06 UTC

- **PASS:** verified upstream release records: Wazuh 4.14.12 was released 2026-12-21; Wazuh 5.0.0 was released 2026-12-15. Package list includes 4.14.12 Ubuntu amd64 artifacts. Installed 4.14.11-1 remains the previously verified and tested pinned build, now one patch behind.
- **NOT RUN / not installed:** 4.14.12 artifact signature and Collector regression. No live package upgrade was performed. Public release docs checked do not establish a community EOL date; paid support entitlement is contract-dependent.
- Wazuh 5.0 is a breaking new deployment with an Indexer dependency, different paths/rules and no built-in agent 000. Its Manager minimum is 8 GB RAM/4 cores, above the current guest's 4 GB/2 vCPU. It is not an acceptable silent replacement for the selected Manager-only 4.14 deployment.

## Read-only guest and host recheck — 2026-12-22 06:18 UTC

- **PASS:** strict pinned SSH read verified Ubuntu Server 24.04.5 amd64, Manager 4.14.11-1 and gateway active, guest 2 vCPU/4 GiB, about 3.02 GiB available RAM, and 46.46 GB free on the `/var/ossec` volume.
- **PASS:** UFW is active with inbound default deny/outbound allow; only host-only TCP/22 and TCP/55000 are allowed. Host-only probes pass; NAT-side ingress is blocked. Manager/1514 remains filtered and enrollment/1515 has no listener.
- **PASS:** production and existing UAT UI/API endpoints returned 200. No data write or runtime change occurred.
- **BLOCKED/NOT RUN:** elevated Windows Agent installation, production ingest, real VM lifecycle and actual screen-reader speech. Older UAT 5174/8011 remains running because the host blocked the exact cleanup request.
- Host has 2.82 GiB available RAM, 21% sampled CPU load and 112.66 GiB free on D:. No heavy workload or additional VM was started. M07–M14 remain unaccepted; M03–M06 remain accepted; M15 was not started.

## Browser target recheck — 2026-12-22 06:31 UTC

- Computer Use returned only VMware Workstation and File Explorer windows. No browser profile was opened and no login or UI input was sent.
- Current-source ports 5175/8012 are stopped; production 5173/8000 and older UAT 5174/8011 remain active. The 2026-12-21 current-source role/session/CSV/simulation evidence remains unchanged; no fresh run was performed.
- M12-012 remains partial/blocked for remaining T02/T03 assertions and actual spoken screen-reader output. M07–M14 remain unaccepted.
## Cập nhật live mới nhất — 2026-12-22 15:27 UTC

- Wazuh Manager `4.14.11-1` và API gateway đang hoạt động trên VM riêng; duy nhất VM đó đang bật. Manager 1514 chưa reachable từ host và enrollment 1515 chưa listen. Lỗi VMware “exclusive lock” xuất hiện khi Workstation cố mở lại cùng VMX đang được `vmrun -T ws ... nogui` giữ; đây không phải lỗi guest. Không xóa `.lck` và không khởi chạy instance thứ hai.
- Current-source UAT đang chạy cô lập qua 5175/8012 trên `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`; collector disabled. Login regression đã sửa và xác minh; test/lint/typecheck/build kết quả được ghi trong Browser UAT.
- Windows Agent, production ingest, Narrator speech và VM lifecycle còn BLOCKED/NOT RUN đúng theo report. Chưa có production database write hay Git write.

## Recheck an toàn — 2026-12-22 15:44 UTC

- **PASS:** strict pinned SSH confirms the Wazuh 4.14.11-1 Manager and API gateway remain active. Guest has about 3.1 GiB available RAM and 44 GiB free on `/var/ossec`; 1514/55000 are host-only and enrollment 1515 is absent. One `dedicated Wazuh VM` VM is running.
- **PASS:** current UAT `5175/8012` returns HTTP 200. Separate read-only role checks confirm the guarded `cyberlab_test` schema and Alembic head `20261221_03`; the runtime role cannot read Alembic metadata, as expected, and no permission was broadened.
- **BLOCKED:** no elevated Windows token or guest sudo session for Agent enrollment; no enrollment/firewall change was made. **NOT RUN:** production event write, live VM lifecycle and spoken Narrator verification.
- No production DB write, VM state change, network/firewall change, service restart, commit or push occurred.

## Chuẩn bị Agent đã được duyệt — 2026-12-22 16:00 UTC

- Chủ dự án đã duyệt chính xác scope Agent Windows và firewall host-only. Helper và script guest đã qua 38/38 kiểm thử, compile Python và kiểm tra cú pháp Bash; bản staging trong home guest có SHA-256 khớp với bản trong repo, quyền thư mục/file đã giới hạn.
- Script chưa được chạy: chưa đổi `ossec.conf`/UFW, chưa restart Manager, chưa cài MSI hay đăng ký Agent. Cần bạn chạy một lệnh SSH có prompt sudo Ubuntu; sau khi xác minh Manager, cài MSI cần PowerShell Administrator.
- Production Collector vẫn disabled. Không ghi production DB, không tạo FIM marker, không đổi trạng thái VM; chưa có approval cho production event. M07–M14 vẫn **NOT READY**.

## Sửa parser enrollment — 2026-12-22 16:03 UTC

- Lần chạy đầu dừng trước khi thêm UFW rule/restart vì `ossec.conf` Wazuh hợp lệ có nhiều khối `<ossec_config>`. Rollback trap đã chạy; kiểm tra chỉ đọc xác nhận Manager/gateway active, 1514 giữ nguyên và 1515 vẫn đóng.
- Đã sửa helper để kiểm tra từng config fragment riêng, thêm test cho multi-root và nội dung lạ. **40/40** script/security tests, Python compile và Bash syntax đều PASS. SHA-256 helper mới khớp bản trong thư mục staging riêng của guest.
- Có thể chạy lại cùng lệnh SSH đã duyệt; chưa áp dụng cấu hình/UFW, cài Agent, tạo FIM event hoặc ghi production. Production event vẫn cần gate riêng.

## Sửa validator enrollment — 2026-12-22 16:10 UTC

- Lần chạy thứ hai rollback ở bước xác thực vì script gọi `wazuh-control verify`, lệnh không có trong Wazuh 4.14.11. Thứ tự script đặt bước này trước UFW/restart nên không có firewall change hay Manager restart.
- Sửa sang validator chính thức `/var/ossec/bin/wazuh-authd -t`; output được giữ trong backup root-only. **PASS:** 40/40 tests, Python compile, Bash syntax và `git diff --check`. Regression test kiểm tra validation chạy trước firewall/restart.
- Trạng thái last-known: Manager/gateway active; 1514 giữ nguyên; 1515 chưa listen. Operator và helper đã được cập nhật trong staging qua SSH pinned-key, mode lần lượt 0700/0600; SHA-256 host/guest khớp (operator `1a17be3c…681c7c`, helper `38d14af6…e928410`).
- Windows MSI/enrollment, production event, Narrator và VM lifecycle chưa nghiệm thu; không ghi production DB và không đánh dấu owner acceptance.

## Read-only live snapshot — 2026-12-22 16:14 UTC

- **PASS:** exact systemd units `wazuh-manager` và `cyberlab-wazuh-api-gateway` đều active. Guest snapshot: 3.1 GiB RAM available, 44 GiB free on `/var/ossec`; listeners 1514/55000 host-only, 55001 loopback, 1515 absent. Không có guest config/firewall change.
- **PASS:** host sample 2.96/15.19 GiB RAM free, CPU 32%, D: 112.43 GiB; VMware list chỉ có `dedicated Wazuh VM`. Không bật VM/workload mới.
- Enrollment operator đã hash-match sau staging; lệnh chính thức `wazuh-authd -t` chưa được chạy thành công bởi owner. Windows Agent, production event, live VM lifecycle, speech screen-reader và owner acceptance còn mở.
- Git vẫn `feature/final-live-integration` / `bcc9ca135613831267b81edbfb3e8b52105a03aa`, ahead `origin/main` 1, 46 candidate paths, 0 staged; không commit/push/merge.
## Cập nhật endpoint Wazuh — 2026-12-22 16:29 UTC

- **PASS — enrollment gate:** owner đã chạy xong operator. Output xác nhận Manager 4.14.11-1 active, enrollment/Agent ports 1515/1514 sẵn sàng và nguồn được giới hạn. Read-only listener check thấy TCP/1514 chỉ bind host-only; authd/1515 bind wildcard, nhưng host probes tới guest NAT trên cả hai cổng đều bị chặn. Kết quả host-only tới 1514/1515 đều kết nối được.
- **PASS — local package preflight:** MSI còn nguyên, Authenticode Valid do Wazuh, Inc ký, SHA-512 khớp gói đã review; chưa có WazuhSvc hay thư mục Agent cài đặt.
- **PASS — installer preparation:** thêm script cài đặt và cấu hình Agent để cấu hình xong trước khi start service. Windows Event Log collectors, Syscollector, SCA, Rootcheck và Active Response bị tắt; FIM chỉ theo dõi thư mục dành riêng của repo. Thư mục hiện chưa tồn tại; script sẽ tạo rỗng và từ chối nếu có sẵn dữ liệu. Script xác minh route VMnet1, hai cổng TCP, chữ ký/hash, backup config, validator Wazuh và trạng thái kết nối. Không tự tạo FIM event.
- **PASS — local checks:** test PowerShell cô lập PASS cho phạm vi XML, backup/replace atomic, rerun idempotent và từ chối cấu hình mơ hồ; ba file PowerShell parse thành công. Đây chưa phải kết quả cài Agent thật.
- **BLOCKED — endpoint:** PowerShell hiện tại không elevated. Chưa chạy MSI, chưa tạo WazuhSvc, chưa enrollment/heartbeat, chưa ghi sự kiện vào production.
- **NOT RUN:** genuine production FIM event/Collector→PostgreSQL→UI, lifecycle VM và Narrator speech vẫn chờ các cổng tương ứng; M07–M14 chưa được nghiệm thu.

## CA-pinned Agent preflight — 2026-12-22 16:45 UTC

- **PASS:** owner đã hoàn tất Manager enrollment; read-only kiểm tra xác nhận Manager/gateway active, 1514/1515 thông qua VMnet1 và NAT probes bị chặn. Certificate được cấu hình cho authd đã được nhận diện là `etc/sslmanager.cert` và self-issued.
- **FIXED:** Windows Agent flow bắt buộc SHA-256 pin, certificate authority constraints và `<server_ca_path>` trước khi chạy MSI. Wrapper dùng SSH host-key pinning để chuyển certificate công khai; không chuyển private key/credentials.
- **PASS:** PowerShell XML regression, script parser checks và CA pin parser/wrong-pin rejection. Chưa kiểm tra CA bit của chính Manager certificate, chưa chạy MSI, chưa tạo service/Agent heartbeat.
- UAT UI/API `5175/8012` trả 200; host còn 2.90 GiB RAM. Production database/event, VM lifecycle, Narrator speech và owner acceptance vẫn chưa hoàn tất.

## Sửa route chẩn đoán Agent Windows — 2026-12-22 16:54 UTC

- Lần cài từ PowerShell Administrator dừng trước MSI vì Windows trả `SelectedSourceAddress` dưới dạng CIM object; chuỗi hiển thị của object không phải IP nên truy vấn `-IPAddress` thất bại.
- Đã sửa để xác minh interface index VMnet1 và đối chiếu `IPAddress` với các IPv4 đang gán. Kiểm tra chỉ đọc trên host PASS với source thuộc VMnet1; TCP/1514, 1515 PASS; `WazuhSvc=Absent`.
- PowerShell regression và parser PASS, `git diff --check` PASS. Chứng chỉ Manager đã qua SHA-256/CA checks trước lỗi route.
- Còn cần chủ dự án chạy lại đúng lệnh elevated trong `OWNER-UAT.md`; chưa có Agent heartbeat hay production event.
- Notification center trong current-source UAT: accessible labels/status và Tab/Escape focus PASS; unread count giữ nguyên. Narrator speech vẫn NOT RUN do hệ thống ghi audio từ chối phiên model; owner nghe trực tiếp là bước còn lại.

## Đồng bộ checkpoint live — 2026-12-22 17:05 UTC

- Read-only PostgreSQL xác nhận `cyberlab.public` / `cyberlab_migrator` / `20261221_03`; không migration hoặc write. Guest Wazuh 4.14.11-1 vẫn active trên Ubuntu 24.04.5; 1514/1515 host-only pass, NAT probes fail; còn khoảng 46.5 GB trên `/var/ossec`.
- Host RAM trống 3.28 GiB; không bật VM mới. UAT `5175/8012` HTTP 200; production Collector flag `false`; production app ports `5173/8000` hiện không listen.
- Agent chưa cài; route CIM fix/regression PASS nhưng owner cần rerun wrapper elevated. Production event và VM lifecycle chưa chạy. Narrator speech NOT RUN do audio capture không khả dụng.
- Git baseline giữ nguyên; 54 path candidates, 0 staged; không commit/push/merge. M03–M06 ACCEPTED; M07–M14 chưa owner nghiệm thu.

### Windows Agent install retry hardening — 2026-12-22 17:12 UTC

- Sửa route-source helper cho CIM object và kiểm tra host-only live: VMnet1 `<WINDOWS_HOST_ONLY_IP>`, Manager TCP/1514 và enrollment TCP/1515 reachable; `WazuhSvc` vẫn Absent.
- MSI invocation không truyền deployment variables; CA pin và phạm vi FIM được ghi/kiểm tra trước explicit service start. Wazuh 4.14 Windows guide xác nhận trình tự cài rồi start riêng.
- Targeted PowerShell regression và parser 4 file PASS; secret-pattern scan trong các file implementation/report vừa sửa không có match. Owner cần chạy lại lệnh đã duyệt bằng PowerShell Administrator. Chưa có Agent heartbeat hay production event.

### Current-source UAT recheck — 2026-12-22 17:15 UTC

- Read-only target check: `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback, runtime non-superuser, migration role riêng. Runtime bị từ chối đọc `alembic_version`; migration role đọc revision trong transaction read-only.
- Dashboard `127.0.0.1:5175` render bình thường; browser console không có error/warning. Không thay đổi dữ liệu/UAT notification state. UAT records không được xem là production alert evidence.

### Windows Agent retry package preflight — 2026-12-22 17:16 UTC

- Public Manager CA đã staged tại ProgramData và PASS pin SHA-256, validity, CA constraints. MSI 4.14.11-1 PASS Authenticode/SHA-512; `WazuhSvc` absent, thư mục Agent chưa tồn tại.
- Lần chạy tiếp theo sẽ dùng CA local và không cần sudo Ubuntu nếu trạng thái file giữ nguyên. Cần Admin PowerShell để tiếp tục; chưa cài MSI/enroll.

# Wazuh Windows Agent retry — 2026-12-22 17:22 UTC

- Read-only live route verification with the current helper passed using the actual Windows CIM instance: `<WINDOWS_HOST_ONLY_IP>` on VMnet1; Manager TCP/1514 and 1515 are reachable.
- Targeted Agent configuration regression passed. `WazuhSvc` is absent, so the reported route failure occurred before MSI and did not install the Agent.
- Remaining action: rerun the documented wrapper from Administrator PowerShell. Production event, live VM lifecycle, actual Narrator speech and owner acceptance remain open; no production database writes were made.

# Windows Agent partial MSI recovery — 2026-12-22 17:30 UTC

- Owner-run MSI succeeded (Wazuh Agent 4.14.11, exit 0); subsequent script stopped because the Windows package does not include the assumed per-daemon validator executables. `WazuhSvc` remains stopped, and no heartbeat/FIM event is claimed.
- Added strict in-place recovery checks and removed unsupported executable assumptions; regression and PowerShell parser pass. No MSI rerun or uninstall is allowed by the recovery path.
- Elevated `ossec.conf` baseline verification and approved service start still need an elevated invocation. Production event, VM lifecycle, Narrator speech and owner acceptance remain open.


## Collector và Agent checkpoint — 2026-12-22 17:38 UTC

- **PASS:** recovery regression and current parser; `scripts/tests/test_wazuh_windows_agent_config.ps1`; `backend/tests/test_wazuh_parser.py` — 30 passed. Wazuh API read through HTTPS/CA returned one active agent (Manager internal); no Collector worker or database was invoked.
- **BLOCKED:** Windows Agent recovery needs Administrator. MSI 4.14.11-1 installed successfully, but `WazuhSvc` remains Stopped and enrollment key is empty, so no endpoint heartbeat exists.
- **NOT RUN:** pinned SFTP verified the host key, but the guest alert directory is empty, so no alert stream is available. Production Collector remains disabled; no production DB write or synthetic event occurred.
- `git diff --check` passed; 55 candidate paths, none staged. Secret scan found one assignment-shaped match in test source `test_configure_local_wazuh_env.py`; review classified it as a test assertion/fixture, not a credential.
- Owner will check tomorrow. M07–M14 are not accepted; production event, VM lifecycle, Narrator and owner acceptance remain open.


## Current-source UAT status — 2026-12-22 17:47 UTC

- UI `127.0.0.1:5175` returned HTTP 200; API `127.0.0.1:8012/api/v1/health` returned 200 and OpenAPI exposes 78 paths. Both listeners bind to loopback. Production ports 5173/8000 are closed.
- Read-only guard re-confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback target and separate non-superuser runtime/migration roles. Runtime's denial to read `alembic_version` is expected; migration role reads the revision.
- The test schema contains historical alert rows and a checkpoint last updated about 12 hours ago. SFTP's current alerts directory is empty; no new event was read or claimed. Existing UAT rows are not evidence of a fresh live event.
- Production `.env` has VM-job and resource-metrics workers enabled, while the production app is stopped. Do not start it with default worker settings during this gate because that can dispatch real VM jobs and write metrics. The isolated UAT remains available.


## Guest connectivity and host capacity recheck — 2026-12-22 17:49 UTC

Pinned SSH read-only check still verifies Ubuntu Server 24.04.5, Wazuh Manager 4.14.11-1 and API gateway active, 2 vCPU, ~3.1 GiB guest RAM available and ~44 GiB free on `/`. Guest has NAT `<WAZUH_GUEST_NAT_IP>` and VMnet1 `<WAZUH_MANAGER_HOST_ONLY_IP>`, with default route via NAT. Read-only host probes pass VMnet1 TCP/1514, 1515 and 55000 and fail against the NAT address on all three. The agent listener binds VMnet1; authd 1515 listens wildcard but is filtered on NAT. Windows host has ~3.55 GiB free, 11% sampled CPU load and ~112 GiB free on D:, below the 4 GiB gate for starting another guest. No VM or network change was made.

## Wazuh Agent recovery recheck — 2026-12-23 04:54 UTC

- Repeated read-only host check confirms Wazuh Agent MSI is installed; `WazuhSvc=Stopped`, `wazuh-agent.state` absent and `client.keys` length 0. `ossec.log` is present (312 bytes), while the current process receives `UnauthorizedAccessException` reading the log and `ossec.conf`. No Windows System/Application service event matched the Agent in the queried four-hour window.
- Recovery code now permits retry only from either the installer-hash baseline or a configuration that passes the exact approved-scope validator. Failure output includes a small redacted error summary and stops waiting when the service is stopped. Targeted PowerShell regression plus parser checks PASS.
- Pinned SSH confirms Ubuntu 24.04.5 amd64/2 vCPU, Manager 4.14.11-1 and gateway active, guest available RAM ~3.0 GiB and ~46.5 GB free on `/var/ossec`. Host-only 1514/1515/55000 probes PASS; NAT-side 22/1514/1515/55000 probes fail. `sudo -n ufw status` still requires guest sudo, so exact UFW rules are not reverified in this check.
- One host RAM sample was 4.93 GiB free; no new VM was started. UAT UI/API `5175/8012` responded 200. No database, network, VM, service, event, stage, commit or push operation occurred.
- **Remaining:** owner-run read-only elevated diagnostic is required to determine the Agent service failure. Until then no Agent heartbeat or real Windows FIM event is claimed; production Collector remains disabled and M07–M14 remain unaccepted.

## Wazuh Agent XML-load follow-up — 2026-12-23 05:03 UTC

Owner's elevated output shows the approved `ossec.conf` values and Wazuh error 1226 while reading that file; service remains stopped. Elevated `icacls.exe` confirms SYSTEM has Full Control, ruling out file ACL as the cause. The remaining investigation is Wazuh 4.14's Windows config parser; do not retry service until the unsupported/invalid element is isolated. Targeted PowerShell config/recovery regression passes. `vmrun list` shows no running VMs; pinned guest SSH timed out. Read-only `.vmx` inspection confirms 2 vCPU, 4096 MB, NAT and VMnet1. Host RAM was 4.68–4.72 GiB over three samples; no guest was started. No live heartbeat, real event, production ingestion, or owner acceptance is claimed.

## UAT and Agent follow-up — 2026-12-23 05:22 UTC

- Guarded current-source UAT target is `cyberlab_test` / schema `m12_test_164f760d21a644baa506437ee4b6ab8a` / `20261221_03`; UI/API `5175/8012` are loopback and Collector/worker are disabled.
- Admin login, dashboard render, sign-out and 390px layout check passed; no horizontal overflow was measured. Historical UAT alert/incident rows are not production evidence.
- Windows Agent regression passed. Owner-provided ACL confirms SYSTEM Full Control on `ossec.conf`; the current Codex token cannot read the protected file, and the Agent-specific 1226 cause remains unresolved. The Agent is still stopped; no guest, service, production DB, FIM or Git mutation occurred.
- Remaining gates: sanitized elevated parser/log diagnostics, real Agent heartbeat, owner-approved production event verification, approved VM lifecycle test, Narrator speech and owner acceptance.

## Expected Wazuh Agent configuration fingerprint — 2026-12-23 05:23 UTC

The reviewed transformation was run in memory against the MSI-created baseline backup and passed the project XML/settings validator. Expected config: 4,518 bytes, one root, ten top-level sections, UTF-8 without BOM, SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB`. This is not a hash of the protected live file. The owner-side sanitized hash/log comparison remains necessary before any Agent service start.

## Read-only Windows Agent diagnostic helper — 2026-12-23 05:30 UTC

Added a single-command elevated diagnostic that prints only the current config fingerprint/structure and a filtered/redacted Agent log summary. Static regression passes; invocation from the non-elevated Codex token was correctly blocked with exit 2. No config/log contents were read, and no service or file was changed. Owner must run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP>` to supply the missing live evidence.

## Wazuh Manager guest power gate — 2026-12-23 05:37 UTC

- RAM remained 6.57–6.68 GiB in the prior sample and 6.62–6.63 GiB across the helper's current three-sample preflight.
- The exact registered guest is `<VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx` (2 vCPU/4 GiB/NAT+VMnet1). The preflight helper confirmed the target and valid VMware signatures, then reported `PREFLIGHT_PASS_NO_ACTION`.
- A direct `vmrun start` from the current medium-integrity token failed `Unknown error`/exit `-1`; no VM was running afterward. `VMAuthdService` is Automatic but Stopped, and the current token cannot start it. A local ignored helper now rechecks elevation, target and RAM before starting only this guest. Elevated owner execution remains required.

## Integration continuation — 2026-12-23 05:43 UTC

- Re-ran the exact Wazuh VM no-action gate: host RAM samples 6.43/6.43/6.45 GiB; `VMAuthdService` is Stopped and no VM is running. The approved guest has not been started because this Codex token lacks elevation.
- Targeted backend Wazuh parser tests passed (30); targeted frontend API/route tests passed (13). UAT remains on loopback 5175/8012 and API health returned 200; production 5173/8000 and older UAT 5174/8011 have no listeners.
- Owner ACL output confirms SYSTEM and BUILTIN\Administrators Full Control. The Agent's `(1226)` XML-load issue remains open pending the elevated read-only hash/XML/log diagnostic. No Agent start, MSI rerun, production DB write, event, Git operation or owner acceptance occurred.
- Browser automation could not activate the returned Chrome window after one refreshed retry; it performed no UI action. Previously recorded Browser UAT evidence remains unchanged. Narrator speech remains NOT RUN.

## Isolated PostgreSQL security regression — 2026-12-23 05:49 UTC

- Ran `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_m07_security_postgres.py --tb=short --maxfail=1` from `backend/`. The suite's hard guards restrict both URLs to loopback `cyberlab_test`, distinct non-superuser runtime/migration roles, and a disposable per-run schema. Result: **29 passed**, one existing Starlette/httpx deprecation warning. Fixture teardown completed successfully; no production DB was targeted.
- Combined current focused results: backend Wazuh parser 30 PASS, PostgreSQL security integration 29 PASS, frontend API/route 13 PASS. This does not close live Wazuh endpoint, production-event, VM lifecycle, screen-reader or owner-acceptance gates.

## Wazuh parser investigation — 2026-12-23 05:52 UTC

The official tagged Wazuh 4.14.11 Windows Agent default file has one `<ossec_config>` root and expected `<client><server>` nesting. The versioned 4.14 reference supports enrollment `server_ca_path` with an absolute CA path. The exact live file still needs the elevated read-only diagnostic; error `(1226)` is not fixed or explained. No Agent/config mutation occurred.

## Windows Agent ACL and diagnostic regression — 2026-12-23 05:55 UTC

- Owner's `icacls` output confirms SYSTEM Full Control and inherited Administrators Full Control on `ossec.conf`; this does not identify an XML parse or service-path problem.
- `WazuhSvc` remains Stopped. The non-elevated Codex token was denied read access, so live hash/XML/log evidence remains **BLOCKED** pending the owner's elevated read-only diagnostic.
- PowerShell config/diagnostic regressions PASS. Secret scan of 57 changed/added candidates found no credential (one test assertion matched an environment-variable-name pattern); `git diff --check` PASS with CRLF warnings.
- No Agent start, reinstall, configuration write, production database/event mutation, VM operation, stage, commit or push occurred.

## UAT schema và màn hình khóa — 2026-12-23 06:05 UTC

- Đã phát hiện cặp backend/UI UAT cũ `8012/5175` chọn `cyberlab_test/public`; dừng hai listener đó để tránh ghi nhầm schema.
- Cặp thay thế `8013/5176` đã qua target guard: database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, runtime/migration role riêng, các worker tắt. UI và API health trả 200; OpenAPI có 78 paths.
- Chrome hiển thị màn hình khóa Windows. Không nhập PIN hay thao tác trình duyệt. Browser UAT tiếp tục bị BLOCKED đến khi chủ máy mở khóa; chưa đăng nhập hoặc ghi dữ liệu UAT.

## Wazuh VM no-action preflight — 2026-12-23 06:14 UTC

- The exact `dedicated Wazuh VM` VM passed its guarded no-action preflight: 6.43/6.45/6.44 GiB available RAM, registered VMX path matched, VM was not running, and `VMAuthdService` was Stopped. `vmrun list` showed zero guests.
- The current Windows token is `<WINDOWS_ACCOUNT>` at Medium/standard integrity, so it cannot start the previously approved VM or reach the guest. No service or VM state changed. An elevated PowerShell invocation of the existing guarded helper is required after the owner unlocks the desktop.

## Wazuh Agent and UAT follow-up — 2026-12-23 06:21 UTC

- Read-only Windows checks confirm `WazuhSvc` is Stopped/Automatic under LocalSystem. SYSTEM and Administrators have Full Control on the Agent directory and `ossec.conf`; no ACL edit is indicated. Native error `(1226)` still needs the elevated read-only XML/hash/log diagnostic; do not start or reinstall the Agent until reviewed.
- Re-ran the Wazuh Agent configuration and diagnostic PowerShell regressions: both PASS. UAT UI `127.0.0.1:5176` and API health `127.0.0.1:8013/api/v1/health` return 200. Chrome window activation failed twice, so no new Browser UAT interaction is claimed.
- The dedicated Manager VM remains stopped per the 06:14 no-action preflight. No production database write, genuine production event, Agent start, VM power action, Git stage/commit/push, or owner acceptance occurred. M07–M14 remain **NOT READY**.

## Wazuh event-log check — 2026-12-23 06:28 UTC

- Read-only Windows Event Log query found the Agent service-install event and MSI informational entries, but no Wazuh-matched SCM failure/start entry in the queried recent window. This does not diagnose `(1226)`; the service remains Stopped.
- Await the elevated diagnostic output (`diagnose-wazuh-windows-agent.ps1`) before any Agent recovery. No service, config, VM, database or Git change occurred.

## VMware Authorization Service crash check — 2026-12-23 06:31 UTC

- Read-only Event Log evidence shows two `VMAuthdService` crashes (SCM 7034, WER 1000/1001, exception `0xc0000006` in `ntdll.dll`). The service is Stopped/exit 1067. All four VMware binaries/DLLs inspected have the same 26.0.0 build and valid Broadcom signatures; RPC/WMI are Running.
- D: and its physical SSD report Healthy; recent NTFS events report the volume healthy. The service crash cause is still unknown. No service start, repair, reinstall, or VM power action was attempted. The owner-run guarded helper remains required for the approved Wazuh VM start.

## Owner ACL result and current live gates — 2026-12-23 06:34 UTC

- **PASS — ACL observation:** the owner supplied `icacls` output for `C:\Program Files (x86)\ossec-agent\ossec.conf`; SYSTEM has Full Control and Administrators inherit Full Control. No ACL change is warranted. This does not prove the file is valid XML or explain Wazuh `(1226)`.
- **BLOCKED — Windows Agent:** `WazuhSvc` is still Stopped. The elevated read-only diagnostic has not run; do not reinstall or start the Agent until its XML parse, hash and redacted log summary are reviewed.
- **BLOCKED — Manager VM:** `VMAuthdService` is Stopped/exit 1067 after crash events. Prior exact-VM preflight had 6.43/6.45/6.44 GiB available RAM, but the service crash prevented startup. No repair, service start or VM power action has occurred.
- **PASS — isolated UAT health only:** UI/API on loopback `5176/8013` returned 200 with the previously verified `cyberlab_test` guard. Browser activation failed, so no fresh interaction is claimed.
- Production database remains read-only at revision `20261221_03`; no production event, live VM lifecycle action, Git stage/commit/push or owner acceptance occurred. M07–M14 remain not ready.

## UAT target/browser refresh — 2026-12-23 06:43 UTC

- **PASS — UAT target guard:** read-only process ancestry and SQL confirm database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, runtime role `cyberlab_app`, disabled workers and loopback UI/API health 200. No test or production rows were written.
- **BLOCKED — browser input:** Chrome showed its profile chooser. Guest-mode input and one retry after fresh re-observation failed with `failed to activate captured window`; the chooser remained. No credentials or forms were entered. Prior PASS UAT runs were not repeated; stop further Computer Use attempts until the browser window is usable.
- Windows Agent native `(1226)` still needs the elevated read-only diagnostic. VMware authd remains stopped/crashed; the owner-approved exact guest helper requires an elevated shell. Production event, live VM action, Narrator speech, Git publication and owner acceptance remain open.

## Wazuh guest preflight refresh — 2026-12-23 06:45 UTC

- **PASS — guarded preflight only:** the exact `dedicated Wazuh VM` VMX matched and host available RAM sampled 6.85/6.85/6.87 GiB. The VM was not running; `VMAuthdService` remained Stopped. The helper reported `PREFLIGHT_PASS_NO_ACTION` and `ServiceOrVMChanged=False`.
- No service or VM was started. The next owner action is the elevated execution of the previously approved guarded helper. No Wazuh Agent recovery or production write is implied.

## Focused regression refresh — 2026-12-23 06:54 UTC

- **PASS:** 2 PowerShell Agent config/diagnostic tests, 40 Wazuh deployment script unit tests, 30 backend Wazuh parser tests, 29 guarded PostgreSQL M07 tests, and 62 frontend tests. Frontend lint and full typecheck both exit 0. PostgreSQL tests used disposable schemas in `cyberlab_test`; production `cyberlab` was not targeted.
- **PASS:** secret scan of 57 changed/added paths found no private key, credential URL, or credential assignment; `git diff --check` passes with CRLF normalization warnings.
- **BLOCKED:** the read-only Agent diagnostic fails closed from the current Medium-integrity token with exit 2. Owner ACL evidence confirms no permission change is needed, but live XML/hash/log evidence still requires Administrator execution. Agent remains stopped.
- M07–M14 remain **NOT READY**. Production genuine-event flow, live VM lifecycle, remaining interactive Browser UAT/Narrator, and owner acceptance are still open.

## Current runtime/resource recheck — 2026-12-23 06:57 UTC

- Host sample: 6.88/15.19 GiB RAM available, CPU 6%, D: 112.54 GiB free. `VMAuthdService` is Stopped/1067; `vmrun list` shows no guests and the host-only guest SSH port is not reachable. `WazuhSvc` is Stopped.
- Isolated UAT UI/API health remains HTTP 200 at `127.0.0.1:5176` and `127.0.0.1:8013`. No live service or VM changed.
- **Next owner action:** run the read-only Agent diagnostic in Administrator PowerShell and provide its output. The active goal remains open.

## Elevated Agent diagnostic and exact VM preflight — 2026-12-23 07:42 UTC

- Owner-run diagnostic: `ConfigRead=PASS`, `.NET XmlParse=PASS`, expected SHA-256 match, one root, 4,518 bytes. Native Wazuh `(1226)` is still in the log at `07:41:45`; timezone is unconfirmed and the timestamp is close to the check, so treat the failure as potentially current. `WazuhSvc` stays stopped; do not repeat start/reinstall yet.
- Exact-VM `-PreflightOnly` passed: `dedicated Wazuh VM`, 6.89/6.89/6.89 GiB RAM, no VM/service change. `VMAuthdService` remains Stopped/1067; ports 1514/1515/55000 are unreachable.
- The next executable live step requires the owner to run the already-approved guarded VM-start helper in Administrator PowerShell. After Manager health is confirmed, use the approved Agent recovery path and verify native startup/heartbeat.

## Windows service and endpoint recheck — 2026-12-23 07:47 UTC

- `WazuhSvc` is still Stopped/Automatic/LocalSystem at the expected image path; Agent directory ACL has SYSTEM/Admin Full Control and Authenticated Users read/execute. No ACL edit is needed.
- 6.82 GiB RAM remains available. `VMAuthdService` is Stopped/1067, no guest is running, and guest ports 22/1514/1515/55000 are unreachable. UAT 5176/8013 remain HTTP 200.
- No live change was made. Next owner step remains the previously approved guarded VM-start helper in Administrator PowerShell.

## Post-resume state check — 2026-12-23 07:48 UTC

- 7.03 GiB RAM available; UAT `5176/8013` is HTTP 200. Guest is still down, `VMAuthdService=Stopped/1067`, `WazuhSvc=Stopped`, and all four guest TCP probes (22, 1514, 1515, 55000) fail.
- No recent matching SCM VMAuthd start/failure event appeared in the 24-hour query; latest Application/WER authd records were 12:33 local. No service start attempt or repair occurred in this check.
- The remaining actionable step is still owner-run execution of the approved Administrator VM-start helper; M07–M14 remain unaccepted.

## Wazuh Manager live recovery — 2026-12-23 08:20 UTC

- Owner ran the approved guarded helper; it started only `dedicated Wazuh VM` at the exact registered VMX and confirmed `VMAuthdService=Running`. Start-time host RAM samples were 6.63/6.71/6.72 GiB.
- Strict pinned SSH read-only checks verify Ubuntu Server 24.04.5, Wazuh Manager 4.14.11-1, Manager/API gateway active, ~3.0 GiB guest RAM available and ~44 GiB root volume free. Host-only TCP 22/1514/1515/55000 pass; the guest still has NAT default-route egress. Exact UFW rules need a sudo-authenticated read-only check.
- Windows `WazuhSvc` remains Stopped/Automatic. The earlier native `(1226)` log is from 07:41:45; there has been no fresh Agent start since Manager became reachable. Elevated in-place Agent recovery/start is the next approved action; no MSI reinstall or FIM test file is needed.
- UAT UI/API `5176/8013` remain HTTP 200. Host available RAM is ~0.91 GiB; no further VM or heavy workload is being started. No production DB/event or Git change occurred. M07–M14 remain unaccepted.

## Windows Agent native XML parser correction — 2026-12-23 08:28 UTC

- Owner's approved recovery after Manager startup reproduced native Wazuh `(1226)` at local 15:25:37; `WazuhSvc` stopped, no state file/heartbeat, and no test FIM event was created.
- Root cause: the atomic writer's default `XmlWriterSettings` added `<?xml version="1.0" encoding="utf-8"?>`; the Wazuh 4.14.11 Windows default has no declaration and its legacy XML reader does not process XML instructions. Live diagnostic bytes `3C-3F-78` matched this declaration.
- Fixed the writer with `OmitXmlDeclaration=$true`; regression now starts from the declared file and checks atomic rewrite has no declaration. Both Windows Agent config/diagnostic PowerShell tests pass and all four relevant scripts parse.
- **Next:** one elevated run of the already-approved wrapper to apply the fixed config and verify service plus Manager heartbeat. No MSI reinstall or FIM event until native startup and connection pass. No production DB/event, firewall, Manager config, VM or Git changes in this source fix.
# Checkpoint — 2026-12-23 08:51 UTC

- Windows Agent recovery wrapper was safely refused because `WazuhSvc` is Running (read-only host check: PID 25964). No config rewrite, MSI reinstall or FIM event was performed; Manager inventory still lacks `<registered-windows-agent>`.
- The read-only diagnostic was attempted from the Codex token and safely returned `DIAGNOSTIC=BLOCKED reason=Administrator_required` (exit 2); protected files were not read. Next step is owner-run elevated PowerShell diagnostic output. Do not stop the service or retry the recovery wrapper before reviewing that evidence. M07–M14 remain NOT READY for owner acceptance; no production event, VM lifecycle action or Git publication occurred.

## Khôi phục danh tính TLS của Wazuh Agent — 2026-12-23 09:11 UTC

- **PASS — chẩn đoán:** CA pin Windows khớp cert Manager đang hoạt động, nhưng Agent từ chối CN=Wazuh cho endpoint IP <WAZUH_MANAGER_HOST_ONLY_IP>; cert không có SAN. Agent chưa enrollment (client.keys=0).
- **PASS — đã chuẩn bị sửa:** xoay danh tính Manager có guard pin cert cũ, CN/SAN IP đã kiểm, backup cert/key/config chỉ root đọc, validation, một lần restart có giới hạn và rollback. Recovery Windows lấy lại public cert đã pin và xử lý đúng trạng thái Running nhưng chưa enrollment.
- **PASS — kiểm tra local:** OpenSSL cert self-test tạm thời, regression config/recovery Windows Agent, PowerShell parsing, secret scan mục tiêu và whitespace/diff check.
- **Đã hoàn thành sau snapshot này:** owner xoay cert Manager bằng helper có rollback; Windows Agent sau đó kết nối thành công và Manager API xác nhận active. Không lặp lại thao tác xoay cert. Genuine FIM event vẫn là gate riêng.

## Xác minh TLS live và chuyển bước Agent — 2026-12-23 09:25 UTC

- **PASS:** cert Manager đang phục vụ có CN/SAN IP khớp <WAZUH_MANAGER_HOST_ONLY_IP>, CA constraint bật; TLS 1.3 và hostname/IP verify thành công. Pin mới: <current-Manager-certificate-fingerprint>.
- **SAFE STOP:** script rotation từ chối baseline fingerprint cũ và không thay đổi Manager. Không cần xoay/restart Manager lần nữa.
- **NOT RUN:** wrapper Agent với pin mới và heartbeat API. Chủ dự án chạy trong Administrator PowerShell; chưa tạo FIM event, bật production Collector hoặc ghi cyberlab.
- Guest Manager/API active; host-only ports 22/1514/1515/55000 reachable, NAT-side probes closed nhưng guest vẫn có NAT default route. Host RAM 2.85 GiB; UAT loopback 5176/8013 còn cần cho UAT.

### Regression xác minh certificate pin — 2026-12-23 09:27 UTC

- **PASS:** PowerShell regression tạo cert tạm; pin DER đúng được chấp nhận, pin sai và cert không phải CA bị từ chối. Test/pass parser thành công; không ghi cert vào system store và không đổi runtime.
- Bước live tiếp theo vẫn là Agent wrapper trong Administrator PowerShell với pin Manager mới.

## Windows Agent đã kết nối Manager — 2026-12-23 09:32 UTC

- **PASS:** wrapper chạy elevated hoàn tất partial-install recovery mà không chạy lại MSI: `<registered-windows-agent>`, Wazuh Agent 4.14.11-1, WazuhSvc Running, `Connection=connected`, Manager 1514, enrollment 1515.
- **PASS độc lập:** gọi read-only Wazuh 4.14 API bằng CA bundle hiện cấu hình; Manager trả phiên bản 4.14.11 và Agent `<registered-windows-agent>` trạng thái `active` (2 Agent tổng cộng, gồm agent nội bộ). Không in credentials.
- **PASS:** SFTP xác thực bằng SSH host key đã pin và credential hiện cấu hình. **Chưa có** `/var/ossec/logs/alerts/alerts.json`; chưa tạo FIM event.
- **BLOCKED theo approval gate:** `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`; chưa bật worker hoặc ghi dữ liệu vào `cyberlab`. Cần phê duyệt riêng cho một FIM event thật và luồng ghi production.
- **NOT RUN:** end-to-end event chain; Narrator speech; VM lifecycle qua CyberLab. Giữ M07–M14 **NOT READY** cho đến khi các acceptance còn thiếu được hoàn tất.

## Khắc phục preflight Collector khi chưa có alerts.json — 2026-12-23 09:37 UTC

- **PASS:** SFTP source giờ trả checkpoint candidate rỗng khi file chưa được Wazuh tạo ở lần poll đầu; khi file xuất hiện sau đó, đọc từ byte 0 mà không đánh dấu gap. Nếu file biến mất sau checkpoint thật, vẫn fail closed.
- **PASS:** `backend/tests/test_wazuh_parser.py` 32/32, gồm source vắng ban đầu → alert đầu tiên mới và empty-file → first alert; manager API read-only vẫn báo Agent active và SFTP preflight trả offset 0, không đọc payload.
- Worker production tiếp tục disabled; không ghi checkpoint, database hoặc tạo event. Chờ owner gate riêng cho live event.

## Preflight database và incident policy — 2026-12-23 09:37 UTC

- **PASS — DB target chỉ đọc:** `DATABASE_URL` trỏ `cyberlab`/`cyberlab_app` trên `127.0.0.1`, schema `public`; `MIGRATION_DATABASE_URL` xác minh revision `20261221_03`. `security_source_checkpoints` tồn tại nhưng chưa có checkpoint `local-manager`.
- **BLOCKED — auto incident/notification:** production `security_policies` hiện không có policy. Wazuh 4.14.11 rule 554 (file added) có level 5; tạo policy ngưỡng 5 sẽ áp dụng cho mọi alert Wazuh level ≥5, không riêng file kiểm thử. Chưa thêm policy hoặc bật Collector.
- **PASS — least privilege:** read-only privilege audit xác nhận runtime chỉ có UPDATE theo cột cần sync Agent; không có table-level UPDATE/DELETE trên `security_agents`; audit chỉ INSERT, không UPDATE/DELETE. PostgreSQL test `test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation` 1/1 PASS trong schema cô lập.

## M07–M14 live integration checkpoint — 2026-12-23 10:07 UTC

- **PASS — Windows Agent:** current TLS-verified read-only Manager API reports `<registered-windows-agent>=active` (Manager Wazuh 4.14.11, 2 agents total). Owner wrapper confirms Agent 4.14.11-1 connected; FIM-only scope remains `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. No FIM event created.
- **PASS — isolated Browser UAT smoke:** current source Admin login, dashboard render and logout passed against guarded schema `m12_test_164f760d21a644baa506437ee4b6ab8a` in `cyberlab_test`, with Collector/jobs disabled. Temporary 5175/8012 processes were stopped; 5176/8013 remain HTTP 200. UAT rows are not genuine Wazuh evidence.
- Host RAM available 2.65 GiB / 15.19 GiB and CPU average 8%. Guest facts: Ubuntu Server 24.04.5, 2 vCPU, ~46.5 GB free `/var/ossec`, NAT + host-only interfaces, default route via NAT. Exact UFW rules remain unverified because sudo is interactive; do not claim full isolation.
- **BLOCKED pending owner approval:** production policy/Collector enablement and one genuine FIM event would write production data and may affect all alerts at level 5+. No policy/checkpoint/event or migration was written. **NOT RUN:** spoken Narrator, live VM lifecycle and owner acceptance. No Git write or Wazuh upgrade.

## Read-only recheck — 2026-12-23 10:20 UTC

- Agent `<registered-windows-agent>=active`; Manager API still Wazuh 4.14.11. UAT 5176/8013 return 200; 5175/8012 remain stopped.
- Host memory 3.07 GiB available and CPU average 3%; VMware lists only `dedicated Wazuh VM`, VirtualBox none. No VM operation; host remains below the lifecycle test RAM gate.
- Collector remains disabled. No production event/database write occurred.

## Wazuh Windows Agent connected — 2026-12-23 10:24 UTC

- **PASS:** owner-run wrapper reports Agent 4.14.11-1, WazuhSvc Running/connected, and FIM limited to `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response remain disabled. MSI was reused, not rerun. No test file/event was created.
- **PASS:** independent TLS-verified read-only Manager API reports Manager 4.14.11 and `<registered-windows-agent>=active` (2 agents total).
- **PASS:** read-only production DB verification confirms `cyberlab`/`public`, no security policy or Collector checkpoint, and production Collector disabled. UAT 5176/8013 returns HTTP 200.
- **NOT RUN/BLOCKED:** production FIM-to-UI chain awaits a scoped owner decision because the configured level-5 threshold is global; Narrator speech and real VM lifecycle are incomplete. Host has 3.12 GiB available, so no extra VM was started. No production writes, firewall/network changes, VM power actions or Git actions occurred.
- M07–M14 remain **NOT READY / not owner-accepted**.

## Production loopback services restored safely — 2026-12-23 10:33 UTC

- **PASS:** current-source production UI/API are available at `http://127.0.0.1:5173` and `http://127.0.0.1:8000`; health, Swagger and Vite API proxy return HTTP 200, OpenAPI has 78 paths, and both listeners bind only to loopback.
- Started with VM-job, inventory sync, resource-metrics and Wazuh Collector workers disabled via process-scoped overrides. `.env` was untouched. Startup DB/least-privilege guard passed; production revision remains `20261221_03`; no migration or application-data write occurred.
- Available RAM is 2.77 GiB. Only the dedicated Wazuh VM is running. Do not start another VM while below the 4 GiB gate.
- Collector/event approval, Narrator listening, live VM lifecycle and owner acceptance remain open; M07–M14 are still **NOT READY**.

## Host-only firewall and isolated UAT refresh — 2026-12-23 16:31 UTC

- **PASS:** owner-provided live UFW output shows UFW active, inbound default deny, outbound allow, routed traffic disabled. Rules on ens193 allow only host-only source <WINDOWS_HOST_ONLY_IP> to guest <WAZUH_MANAGER_HOST_ONLY_IP> on SSH/22, Wazuh API/55000, agent/1514 and enrollment/1515. The earlier read-only host connectivity check passed to <WAZUH_MANAGER_HOST_ONLY_IP> and failed to the guest NAT address <WAZUH_GUEST_NAT_IP>; outbound NAT remains enabled, so full egress isolation is not claimed.
- **PASS:** production loopback UI/API 5173/8000 and isolated current-source UAT UI/API 5177/8014 each return HTTP 200. UAT guard evidence pins cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, Alembic 20261221_03, and process-scoped Collector/jobs/metrics disabled. No login, form submission, database write or production Collector action was performed in this refresh.
- **CAUTION:** another loopback pair 5175/8012 is also listening; its process database/schema target was not verified, so it was not used or stopped. The owner UAT page is prepared on http://127.0.0.1:5177/login for the remaining Narrator check.
- Owner reports exactly one running VM: <VM_STORAGE_ROOT>\dedicated Wazuh VM\dedicated Wazuh VM.vmx. No VM state changed. No new RAM measurement was taken.
- **NOT RUN/BLOCKED:** actual Narrator speech, a production genuine-event chain and live VM lifecycle remain outstanding. Collector stays disabled; no production event or application record was created. M07–M14 remain **NOT READY / not owner-accepted**.

## Wazuh package integrity, live resource and credential recovery — 2026-12-23 16:47 UTC

- **PASS — package signature:** verified the exact Wazuh Manager 4.14.11-1 DEB source archive used by the provisioning script. SHA-256 matched the pinned deployment value; the embedded _gpgbuilder signature and all three signed archive-member hashes passed against the Wazuh public key fingerprint 0DCFCA5547B19D2A6099506096B3EE5F29111145. No package was installed or upgraded.
- **PASS — live guest:** pinned SSH reports Ubuntu Server 24.04.5 LTS x86_64, 2 vCPU, 3.8 GiB RAM with about 3.0 GiB available, root and /var/ossec on a 54 GiB volume with about 44 GiB free, and Wazuh Manager 4.14.11-1 active. The host-only interface is <WAZUH_MANAGER_HOST_ONLY_IP>; NAT interface <WAZUH_GUEST_NAT_IP> still holds the default route. UFW inbound source restriction is verified from owner output; NAT outbound remains possible.
- Current Windows host sample is 0.93 GiB free of 15.19 GiB. No VM was started, no service was stopped, and no intensive build/test was run. The Wazuh VM is the only VM reported running.
- **PASS — approved secret remediation:** the exposed local migration credential was rotated to a fresh unprinted value in the database and the ignored backend/.env. Production and test migration logins pass; production remains at 20261221_03 with zero local-manager policy, checkpoint, alert and auto-incident rows. Runtime cyberlab_app logins to cyberlab and cyberlab_test also pass. No schema/application data changed.
- Wazuh 4.14.12 and 5.0.0 are now listed by Wazuh after the deployed 4.14.11. No public OSS EOL date was found in the official sources reviewed; no upgrade was made. Keep 4.14.11 baseline pending approval and collector regression.
- **NOT RUN/BLOCKED:** production Collector/policy/one-event chain still requires explicit approval because the level-5 policy affects every new alert at rule level 5 or above. Narrator speech and app-mediated VM lifecycle remain incomplete; owner acceptance is pending.

### Wazuh live integration checkpoint — 2026-12-23 16:51 UTC

- **PASS:** read-only Wazuh API query returned two active agents; pinned SFTP metadata check found no `alerts.json` and read zero event bytes. No Collector worker or production write was enabled.
- Production and guarded UAT UI/API availability checks returned HTTP 200. Git diff check passed; nothing is staged. `backend/.env` remains ignored. Manual secret-pattern review found only test literals.
- **Pending:** explicit production event/policy approval, genuine event-chain evidence, owner Narrator observation, selected live VM lifecycle acceptance and final owner review. Overall M07–M14 remains **NOT READY**.

### Production Wazuh approval checkpoint — 2026-12-23 16:53 UTC

- Owner approved Collector activation and the one-event production FIM scope. Controlled backend restart was denied by execution policy before running; no config or runtime mutation occurred.
- Production health remains OK; Collector stays disabled, and policy/event records remain absent. Admin sign-in is required for policy CRUD and is awaiting owner takeover.

### Production Admin access checkpoint — 2026-12-23 17:09 UTC

- Admin authentication on production `/policies` is confirmed; the page shows zero policies and allows policy management. No production mutation was submitted.
- Collector remains disabled because the controlled backend restart is still denied. No global policy is being left active without a running Collector. The approved FIM event chain remains blocked on that execution restriction.

### Guarded Collector activation helper — 2026-12-23 17:17 UTC

- Helper script added and statically parsed by Windows PowerShell 5.1. Its `-Enable -WhatIf` run verified the production DB/runtime target and exact port-8000 backend, then made no changes.
- **Still BLOCKED:** the live restart was rejected by tool policy and is not run by the agent. Owner Admin is now authenticated; production policy table remains empty. Await the owner-run helper result before creating the approved global level-5 policy or FIM file.

### Production Wazuh event attempt — 2026-12-23 17:33 UTC

- **PASS — deployment/runtime:** production Collector flag is `true`; backend `/api/v1/health` returns 200. Read-only DB guard identifies `cyberlab/public`, runtime `cyberlab_app`, loopback, and the established Alembic baseline `20261221_03`. Collector checkpoint is healthy and continues to update; the Wazuh API reports both Manager and Windows agents active.
- **PASS — scoped setup:** one temporary global policy at level 5 with auto-incident was created and then disabled. Audit records prove create/update; the policy row remains disabled. One benign FIM marker file was created in the approved Windows folder and left in place.
- **PASS — endpoint/Manager checks:** the elevated Windows diagnostic confirms WazuhSvc Running, enrolled keys present, valid XML, approved FIM path with realtime enabled, and no recent Agent warnings. Owner-reported `wazuh-remoted`, `wazuh-syscheckd`, `wazuh-analysisd`, `wazuh-logcollector`, `wazuh-db`, `wazuh-authd` and `wazuh-apid` are Running; cluster daemon is not expected for the single-Manager topology.
- **PASS — persistence recheck:** at 17:40 UTC strict SFTP still finds no `alerts.json`, while the healthy checkpoint timestamp advances. Production still has 0 alerts, incidents and notifications; the disabled policy and one marker remain unchanged.
- **FAIL — fresh production source event not observed:** after about eight minutes, strict pinned SFTP reports `/var/ossec/logs/alerts/alerts.json` absent; production DB has 0 alerts, incidents and notifications. The complete dashboard/notification/incident/audit/CSV event chain is **NOT RUN** because no alert reached the Collector.
- **BLOCKED:** owner has not yet supplied the read-only Manager alert-file metadata and `jsonout_output`/`log_format`/`log_alert_level` output. `GET /manager/status` is 403 for the intentionally least-privileged API identity; no privilege was broadened. A corrected one-line sudo command was sent to the owner.
- Narrator speech and real app-mediated VM lifecycle remain NOT RUN. Git stays uncommitted and unpublished. M07–M14 remains **NOT READY**; no migration, VM or network change occurred.
- Owner-supplied live diagnostics confirm Windows Agent/FIM readiness and core Manager daemons; they do not resolve the absent `alerts.json`. Genuine event remains FAIL/not observed; downstream event-backed acceptance remains NOT RUN. Pinned SSH `sudo -n` could not read the Manager config because interactive sudo is required; no guest state changed.
- 18:00 UTC regression recheck PASS: Wazuh helper 40, parser/SFTP 32, guarded PostgreSQL security/RBAC 29, frontend 62, lint, typecheck, build, PowerShell scope/diagnostic and shell self-test. One existing Starlette/httpx warning. This does not change the live Wazuh event result: `alerts.json` absent; downstream event assertions NOT RUN.

### Manager file and Collector SFTP discrepancy — 2026-12-23 18:20 UTC

- **PASS — Manager output configuration / file existence:** owner-provided read-only guest output shows `jsonout_output=yes`, `log_alert_level=3`, `alerts.json` (2,641,640 bytes), and `alerts.log` (1,338,766 bytes). This proves files exist in the guest-root view, not that the approved marker is present.
- **FAIL — Collector source visibility / genuine event not verified:** the production Collector's host-key-pinned SFTP adapter still sees a missing/empty source; its `cyberlab-wazuh` checkpoint remains healthy at offset/file size 0. Read-only production DB check remains `cyberlab/public`, revision `20261221_03`, with 0 Wazuh alerts. No DB or guest mutation occurred.
- Next is a single read-only comparison of source and chroot paths, mount state, and SFTP-user readability. Do not change the mount/ACL/service/policy or create another marker until the evidence is reviewed. Downstream Dashboard, Notification, Incident, Audit and CSV assertions remain **NOT RUN**.

### Revalidation and ingestion safety gate — 2026-12-23 18:32 UTC

- **PASS — host/guest/SSH:** host RAM 6.49 GiB available, CPU sample 33%, D: 111.65 GiB free. The sole listed VM is the already-running `CyberLab-Wazuh`; strict pinned SSH succeeds to Ubuntu 24.04.5, 2 vCPU, ~3.0 GiB available, ~44 GiB free under `/var/ossec`. No power operation occurred.
- **PASS — Wazuh/DB/runtime:** API reports Manager 4.14.11 and 2 active agents. Production DB is read-only verified at `cyberlab/public`, loopback, revision `20261221_03`; local Alembic sole head matches. Collector flag is true; production health, UAT health, both UIs and PostgreSQL service are healthy. No migration or database write was performed.
- **PASS — ingress probes:** host-only 22/1514/1515/55000 probes pass and matching probes to the NAT address fail. Guest still has NAT default route and outbound allow; full egress isolation is not claimed.
- **FAIL/not verified — genuine event:** Manager JSON output is enabled, but pinned SFTP still reports missing `alerts.json` and production has 0 Wazuh alerts. The checkpoint is `sftp-v3:source-not-created`, offset/file-size 0; guest root reports a 2,641,640-byte file. Restoring SFTP visibility could trigger historical catch-up from byte zero. No mount, cursor, policy, event or Collector config was changed.
- The next owner-side diagnostic is read-only and reports source/chroot mount metadata, permissions and a boolean match for the approved marker filename. Do not open the mount to the running Collector until the potential backfill scope is reviewed and approved. Downstream event chain, Narrator speech and owner-selected VM lifecycle remain open.

### Access and health refresh — 2026-12-23 18:41 UTC

- **PASS — Git/runtime:** `feature/final-live-integration` is clean and matches origin at `52f6155a3fc7990135bc2b5f8e028f0f0b81f60f`. Production and guarded UAT UI GETs return 200; the actual backend health path `/api/v1/health` returns `{"status":"ok"}` on ports 8000 and 8014. The only running VMware guest remains `CyberLab-Wazuh`.
- **BLOCKED — guest read-only diagnosis:** strict pinned SSH reached the guest, but `sudo -n` returned `sudo: a password is required` before any diagnostic command ran. No guest state changed. The existing owner command in `OWNER-UAT.md` still needs an interactive Ubuntu sudo prompt to inspect the source/chroot mount and marker boolean.
- **BLOCKED — further Browser UAT:** Chrome had no existing target window. A fresh window showed the Windows lock screen; computer use stopped without navigating or authenticating. No new browser assertions were run. Narrator, alert-backed downstream assertions and app-mediated lifecycle remain open.

### Collector initial-cursor code review — 2026-12-23 18:46 UTC

- **PASS — root cause evidence:** `WazuhSFTPAlertSource.read()` resets the byte offset to zero when a file first appears after the `sftp-v3:source-not-created` sentinel. `SecurityCollectorWorker.run_once()` then parses the returned bytes and persists records. `test_sftp_source_waits_for_initial_file_then_reads_first_alert_without_gap` verifies this behavior.
- This confirms that exposing the current ~2.64 MB Manager file to the running Collector would read historical lines from byte zero, not only the approved marker. No source code, cursor, Collector, production database, guest mount, or policy was changed.
- Require a reviewed bounded cursor/backfill decision before making the SFTP file visible. Current guest diagnostic and interactive Browser UAT remain blocked by owner-only sudo and the locked desktop respectively.

### 2026-12-23 19:00 UTC — SFTP mount ordering diagnosis

- Owner-provided Manager output confirms `jsonout_output=yes`, `log_alert_level=3`, both guest-root alert files and active standalone Manager processing daemons. The approved marker is not proven present.
- Strict pinned SSH confirms Manager active, the expected mount unit inactive but enabled, the SFTP target unmounted/no alert file, and a current-boot systemd ordering cycle with `local-fs.target`.
- Corrected the bootstrap mount template and added a guarded repair helper. Verification: focused unittest suite **19 PASS**, Bash syntax **PASS**, Windows PowerShell parser **PASS**, guest `systemd-analyze verify` on an isolated temporary candidate **PASS** (temporary directory cleanup confirmed), and diff whitespace **PASS**. The helper is not applied; it requires interactive Ubuntu sudo and does not start/expose the mount.
- Production cursor remains `sftp-v3:source-not-created` at byte zero, so possible historical catch-up remains a gate. No DB/cursor, service, mount, network, VM or new marker change occurred. Genuine event remains **FAIL/not verified**; downstream alert-backed checks remain **NOT RUN**. Browser UAT/Narrator/lifecycle remain open; no M15.

### Wazuh live recheck — 2026-12-24 08:15 UTC

- **PASS — current host/guest reachability:** the only VM in `vmrun list` is the exact `CyberLab-Wazuh` VM. Read-only TCP probes to its host-only SSH/Manager ports 22, 1514 and 1515 pass. The branch is clean and synchronized at `c3c1554585bb5749aedff3c0e16c90c517811dbd`.
- The later 19:35 UTC owner-UAT checkpoint records the guarded mount-order correction applied with automatic activation disabled; that supersedes the historical 19:00 note that the helper was still awaiting application. The current SFTP probe confirms the alert file remains unavailable to the restricted reader.
- **PASS — Manager output, owner evidence:** the latest guest console output shows the standalone Manager's core services active, JSON output enabled, and `alerts.json`/`alerts.log` present in the guest-root view. This does not prove the approved marker was ingested.
- **FAIL — SFTP source visibility:** a read-only call through the production runtime's pinned `WazuhSFTPAlertSource` returned `file_size=0`, `bytes_returned=0`, `initial_history_skipped=false`, `source_missing=true`. The read-only cursor preflight returned `BLOCKED`; it did not apply a cursor or write database rows. No alert payload was read.
- **Still gated:** the production checkpoint remains at `sftp-v3:source-not-created`, offset 0. Do not expose the existing alert history; any later Collector enablement requires an approved bounded skip-history baseline and fresh genuine-event procedure. Event-backed Dashboard/Notification/Incident/Audit/CSV assertions remain **NOT RUN**. Narrator and owner-selected app-mediated VM lifecycle remain **NOT RUN**; M07–M14 remains **NOT READY**.

### Isolated Browser UAT runtime restored — 2026-12-24 08:22 UTC

- **PASS — database guard:** the UAT startup guard verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback and a non-superuser runtime role in a read-only transaction.
- **PASS — UAT services:** started only the guarded API on `127.0.0.1:8014` and UI on `127.0.0.1:5177`; Collector/jobs/metrics are disabled for this process. `/api/v1/health`, `/login` and the Vite API health proxy return 200. No production listener or record was changed.
- Previously recorded role, CRUD, CSV, simulation, dialog, keyboard/focus and responsive PASS evidence was not repeated. Narrator spoken output remains **NOT RUN**; production Wazuh event ingestion remains **FAIL/not verified**; app-mediated VM lifecycle remains **NOT RUN**.

### Production service and checkpoint recheck — 2026-12-24 08:28 UTC

- **PASS — production UI/API availability:** restored the production backend/frontend through the guarded project startup script after confirming ports 8000/5173 were stopped. Process-scoped overrides disabled the VM job worker, inventory sync, Wazuh Collector and metrics sampler; the script's database guard passed. API health and UI return 200; OpenAPI returns 78 paths. All production and UAT listeners are loopback-only. No migration or application-row write was performed.
- **PASS — current Wazuh API/Agent:** the read-only Manager API reports 2/2 agents active. Windows `WazuhSvc` and PostgreSQL 18 are Running; Manager ports 1514/1515 respond.
- **FAIL — event source remains unavailable to collection:** a read-only production database query confirms `cyberlab/public`, `cyberlab_app`, loopback, zero Wazuh alerts, linked incidents and linked notifications. Checkpoint is `sftp-v3:source-not-created`, offset/file-size 0, `status=degraded`, stored `error=source_unavailable` last updated at 06:30 UTC, and `initial_history_skipped=false`. A current direct SFTP metadata probe succeeds but reports the file absent in the restricted view. The Collector is disabled in the current production process, so the stored checkpoint error is not being refreshed.
- No Wazuh cursor, alert, policy, mount, network, VM or production data was changed. The application side of the event chain, Narrator speech and selected app-mediated VM lifecycle remain incomplete; M07–M14 remains **NOT READY**.

### Live integration checkpoint — 2026-12-24 15:26 UTC

- **PASS:** owner-provided alert bind mount is active/read-only. The guarded production EOF baseline skipped 18,889,025 existing bytes and verified cursor offset equals observed size with `initial_history_skipped=true`, no gap and no quarantine.
- **PASS:** the single approved benign FIM marker generated two genuine FIM alerts (levels 5/7); a read-only PostgreSQL snapshot confirms 305 alerts in `cyberlab`, 0 incidents, 0 notifications, one disabled policy, and cursor 19,178,701/19,178,701 with no gap. No history was imported.
- **PASS:** project API/UI return HTTP 200 on loopback. Collector helper PowerShell parse and `-Disable -WhatIf` passed without a state change.
- **BLOCKED:** Manager guest is stopped; available host RAM was 3.35 GiB in one sample, below the 4 GiB guest-start gate. Collector flag is enabled, but checkpoint is degraded with `source_unavailable`. No guest start was attempted.
- **NOT RUN:** authenticated Dashboard alert review/CSV, notification and incident workflows, Narrator speech, and app-mediated VM lifecycle. No global auto-policy was enabled because it cannot be scoped to the approved alert. M07–M14 remains **NOT READY**; M03–M06 remains accepted; M15 is not started.

### Live integration continuation — 2026-12-24 15:45 UTC

- **PASS — controlled Collector pause:** the guarded production helper validated the read-only target `cyberlab/public`, runtime role `cyberlab_app`, and loopback, then restarted only the tracked backend with `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`. Backend health is OK; frontend was not restarted. No migration or database write was performed.
- **PASS — Manager/Agent read-only check:** the pinned, CA-verified Wazuh API reports Manager 4.14.11 and two active agents (Manager and Windows host). The exact dedicated Wazuh VM is running.
- **PASS — production state preserved:** a read-only query confirms 305 security alerts, zero incidents, zero notifications. The existing Wazuh cursor remains at byte offset and observed file size 19,178,701, `initial_history_skipped=true`, `gap_detected=false`; its current `source_unavailable` status reflects the SFTP bind mount being inactive after VM restart. No cursor or alert row changed.
- **BLOCKED — SFTP mount reactivation:** the approved mount unit is disabled and not mounted after guest restart. Interactive Ubuntu sudo is required to start the exact read-only bind mount and verify `ro`; the Collector is safely paused while this owner step is pending.
- **NOT RUN — authenticated Browser UAT and downstream incident/notification acceptance:** the production UI is reachable but no authenticated session was used. The only policy model is global by minimum rule level, so it cannot safely scope auto-incidents to one test agent/event; no policy was enabled and no incident/notification was fabricated. M07–M14 remains **NOT READY**.

### Guest recovery recheck — 2026-12-24 15:55 UTC

- After a later host SSH timeout, read-only VMware inventory showed no running VMs. The exact dedicated Wazuh guest was restarted using its verified VMX; no other VM was touched. Current pinned SSH and CA-verified Manager API pass, with two active agents on Wazuh 4.14.11.
- The guest Manager service is active, but the approved SFTP bind mount is still disabled/inactive and not mounted. The production Collector remains paused; health endpoints and the previously verified production row/cursor snapshot are unchanged.
- **OWNER ACTION:** enter Ubuntu sudo once to start the existing `bind,ro` mount, then return its `systemctl`/`findmnt` output. No production cursor apply, alert import, policy enablement, or additional marker occurred.

### Collector resumed from the verified cursor — 2026-12-24 16:05 UTC

- **PASS — source/cursor verification:** the read-only SFTP adapter confirms the source generation matches the existing production checkpoint, start offset matches, and no gap. The previously approved cursor baseline remained intact; no `--apply` was repeated.
- **PASS — guarded Collector resume:** the helper rechecked `cyberlab/public` / `cyberlab_app` / loopback, set the ignored local Collector flag true, restarted only the tracked backend and confirmed health. The Collector processed 39,992 post-baseline bytes and added 42 alert records; total is now 347. Policy count, incidents and notifications remain zero.
- **PASS — cursor integrity:** checkpoint is healthy, `initial_history_skipped=true`, `gap_detected=false`, at 19,218,693 with source observed at 19,222,528. Existing alert data and source file remain untouched.
- **BLOCKED — incomplete source tail:** 3,835 bytes after the last complete record have no newline and do not parse as a complete JSON object. The Collector holds at the last complete byte; no source repair, cursor skip, or new marker was attempted. Existing genuine FIM alert records remain available for read-only UI/CSV acceptance.
- **NOT RUN:** authenticated Dashboard/CSV, Narrator, app-mediated VM lifecycle, and scoped incident/notification effects. Do not enable the global minimum-level policy; it cannot isolate one test alert. M07–M14 remains **NOT READY**.

## Live integration checkpoint — 2026-12-24 16:18 UTC

- Existing cursor and read-only mount are verified; Collector is running and persisted 42 post-baseline records (347 total). Production DB remains at the existing Alembic revision; no migration or history re-import occurred.
- Admin browser verified existing genuine FIM alert, Dashboard (347 alerts), filtered medium CSV response (two rows, successful export audit), empty Notifications/Incidents, and logout. Local CSV-file save is not confirmed.
- Manager API/UI reports the Windows Agent disconnected since 15:49:46 UTC. The owner has since run the redacted elevated diagnostic; it shows prior TCP/1514 timeouts and duplicate-IP enrollment rejections. A read-only Manager-side inventory is pending to identify the conflicting record.
- Source tail remains 3,835 incomplete bytes. No new FIM event, source repair, cursor advance, policy enablement, or incident/notification was performed.
- M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 is not started.

### Windows Agent reconnect diagnosis — 2026-12-24 16:27 UTC

- The owner-run elevated diagnostic was saved and reviewed. Redacted Agent logs show prior TCP/1514 timeouts, repeated duplicate host-only IP enrollment rejections, and a server-reply warning. Manager API/UI still reports the Windows Agent disconnected; the Manager-side conflicting registration is not yet identified.
- A noninteractive pinned-SSH attempt to run the read-only Manager inventory was blocked because `sudo -n` has no cached authorization. No password was sent or stored, and no Manager command ran. No keys, Manager registrations, firewall, service or Agent configuration were changed.
- The next step is read-only `agent_control -l` plus a filtered Manager log tail via pinned SSH and interactive sudo.
- The existing source tail remains incomplete; no new marker or incident policy was created. M07–M14 remains **NOT READY**.

### Manager inventory and diagnostic correction — 2026-12-24 16:43 UTC

- Owner's interactive pinned-SSH read-only inventory lists only the local Manager and one disconnected Windows Agent. Manager log says that same record is retained because forced replacement is disabled. The collision record is now identified; no registration was deleted or force policy enabled.
- Fixed the nested Windows Agent diagnostic to emit stable, non-secret `key=value` lines instead of PowerShell formatting objects. Focused regression **PASS**. The previous ignored diagnostic output predates this fix; a new elevated read-only capture is needed before deciding any Agent recovery.
- No Windows service/config/client key, Manager file/config, firewall, database, Collector cursor, source alert, policy or VM state changed.
- Production evidence remains 347 alerts with genuine FIM records visible in Dashboard and CSV response/audit; local downloaded-file save is unverified. Notifications/incidents remain empty with policy disabled. Cursor tail remains 3,835 incomplete bytes. No second marker or broad policy was used.
- **BLOCKED/NOT RUN:** Agent heartbeat recovery; clean elevated diagnostic refresh; event chain after a new event; Narrator; app-mediated lifecycle. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 is not started.

### Production cursor recheck — 2026-12-24 17:00 UTC

- Read-only production check passed target guards: `cyberlab/public`, runtime `cyberlab_app`, loopback; 347 alerts, zero incidents/notifications, no enabled policies.
- Cursor remains healthy/no-gap with history skipped at byte 19,218,693; source size 19,222,528. Read-only SFTP found 3,835 trailing bytes, zero complete records and invalid trailing JSON. No source, cursor or database mutation; no new FIM marker.
- Agent remains disconnected and its same existing Manager registration is retained because force is disabled. Clean elevated diagnostic refresh is pending. M07–M14 remains **NOT READY**.
- Source review confirms the partial-install installer helper is limited to `client.keys` empty state; prior metadata showed a non-empty key file. It is not a valid recovery route for this existing identity and was not rerun.
- Thêm helper có guard so sánh key local và Manager trong bộ nhớ bằng HMAC challenge ngẫu nhiên qua SSH đã pin. Helper chỉ trả `PASS/FAIL/BLOCKED`; kiểm thử cú pháp/an toàn PowerShell và Python lồng đều PASS. Chạy live cần Administrator Windows và sudo Ubuntu.
- Chủ dự án báo wrapper elevated đã lưu diagnostic, nhưng artifact trong workspace vẫn có bản ghi `Format*Data` cũ thay vì metadata service/config hiện tại; chỉ các dòng log lặp lại về TCP timeout và IP trùng có thể dùng. Chưa chạy đối chiếu HMAC, nên recovery Agent chưa được xác minh và không có thay đổi live.
- Lần helper read-only đầu gặp lỗi quoting lồng qua PowerShell/OpenSSH. Đã chuyển sang Python one-liner, parse/safety tests PASS và thử đúng cú pháp SSH với file công khai `/etc/hostname` bằng dummy ID; đối chiếu key Agent thật vẫn đang chờ owner chạy lại.
- Diagnostic elevated mới xác nhận Agent Running, state file có, key file length 106, version 4.14.11, XML và FIM scope PASS. UAT cô lập đã được khởi động với guard `cyberlab_test`/schema đã xác minh, Collector tắt, loopback UI/API HTTP 200; automation không kích hoạt được Chrome nên không ghi nhận Browser UAT mới. Production cursor recheck vẫn thấy tail 3,835 byte chưa hoàn chỉnh; không ghi DB/source/cursor.
- Recheck guest chỉ đọc xác nhận Ubuntu 24.04.5, 2 vCPU, root LV 55 GiB còn khoảng 46.5 GB, Manager active và pinned SSH hợp lệ; chỉ `CyberLab-Wazuh` chạy. NAT vẫn là default route; không xác nhận full egress isolation. Windows `wazuh-agent` có TCP session tới 1514 nhưng Manager API vẫn báo disconnected, nên chưa coi heartbeat là PASS.
- Đối chiếu socket bảng host/guest xác nhận session TCP/1514 tương ứng đúng process `wazuh-agent`; Manager API vẫn disconnected. Vấn đề hiện ở xác thực/heartbeat, không phải thiếu TCP listener. Chưa đọc key hoặc đổi cấu hình.

### 2026-12-24 17:37 UTC — sửa helper kiểm tra HMAC Agent

- Helper read-only hiện base64-transport đoạn Python để tránh quoting lỗi qua PowerShell/OpenSSH. Regression helper và elevated diagnostic PASS; thử vỏ lệnh SSH chỉ đọc với payload vô hại PASS.
- Lần owner chạy trước chưa hoàn thành so sánh key do cú pháp Python từ phiên bản command cũ. Cần chạy lại helper đã sửa; Agent vẫn chưa được xác nhận connected. Không đổi key, service, Manager registration/config, firewall, production DB, cursor, policy hoặc VM.
- UAT production Wazuh và Browser/Lifecycle/Narrator còn thiếu tiếp tục giữ trạng thái NOT READY theo evidence hiện có.

### 2026-12-24 17:45 UTC — UAT responsive subset và state summary

- Guard đọc-only xác nhận UAT đang dùng đúng `cyberlab_test`/schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback, runtime không-superuser và role migration tách biệt. Quyền runtime bị từ chối đọc `alembic_version` đúng least-privilege; kiểm tra revision bằng migration role trong read-only transaction.
- Browser UAT login: accessible names và Tab order PASS; required form chặn submit rỗng; viewport 390px không tràn ngang; console không lỗi. Không nhập credential nên authenticated route/role UAT vẫn NOT RUN.
- Bổ sung allowlist parser cho `wazuh-agent.state`; test connected/disconnected/pending/malformed/duplicate đều PASS. Process hiện tại không elevated, nên chưa có giá trị state live. Manager API vẫn báo Agent disconnected; production tail 3,835 byte chưa hoàn chỉnh và không bị sửa/bỏ qua.

### 2026-12-24 17:55–18:10 UTC — NUL tail, parser fix và guarded UAT check

- **PASS — source diagnosis chỉ đọc:** target `cyberlab/public`, runtime `cyberlab_app`, loopback; cursor healthy/no-gap, history skipped, offset `19,218,693`, observed EOF `19,222,528`. Hai lần đọc SFTP cách nhau 2 giây cho cùng 3,835 byte; cả 3,835 byte là NUL, không có newline, digest `4ae14eb90b51a09ae7287089b16f39dd2aca6b1786e693690f174c787fd37b15`. Không sửa source, cursor, policy hoặc DB.
- **PASS — parser correction and deployment:** NUL thô trong tail chưa kết thúc được quarantine metadata-only; partial JSON thường vẫn pending. Parser + PostgreSQL integration: **71 passed**, 1 deprecation warning; Ruff/Mypy PASS. Guarded backend restart passed exact production DB/process checks.
- **PASS — production cursor/source:** exactly one quarantine row covers `19,218,693–19,222,528` and matches the tail hash. Cursor is healthy/no-gap at EOF `19,222,528`, source size/hash are unchanged, pending bytes 0; production counts remain 347 alerts / 0 incidents / 0 notifications / 0 enabled policies.
- **PASS — anonymous UAT guard:** production/UAT health và UAT UI HTTP 200; UAT `/api/v1/users` không có session HTTP 401. Không gửi credential hoặc ghi dữ liệu.
- **BLOCKED — live event:** Manager API vẫn báo Windows Agent disconnected. Marker FIM mới chưa tạo; incident/notification chưa phát sinh. Không chỉnh file nguồn hoặc ép enrollment.
- **NOT RUN in this refresh:** earlier dated isolated role/dialog/CSV/simulation/responsive UAT evidence remains PASS; it was not repeated. Remaining gates: new Agent FIM event and event-specific production UI/CSV chain, local production CSV file-save confirmation, Narrator, and app-mediated VM lifecycle. M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 not started.

### 2026-12-24 18:19 UTC — tiếp tục kiểm tra chỉ đọc

- **PASS:** production và UAT UI/API đều HTTP 200; exact `CyberLab-Wazuh` đã chạy sẵn, không có thao tác bật/tắt VM. Một mẫu RAM báo 6.25 GiB trống; không kết luận độ ổn định và không dùng làm lý do khởi động guest.
- **PASS:** SSH pinned xác nhận Manager active, alerts bind path `ro`, guest còn khoảng 44 GiB trên root volume; NAT vẫn là default route. Không xác nhận full egress isolation.
- **PASS:** production DB `cyberlab/public`, `cyberlab_app`, loopback; cursor healthy/no-gap, history skipped, offset và source size đều 19,222,528, SFTP có 0 byte mới; counts `347/0/0/0` (alerts/incidents/notifications/enabled policies).
- **BLOCKED:** Wazuh Agent 001 disconnected. Current PowerShell process không elevated; owner-run HMAC attempt có syntax error nên không có kết quả đối chiếu key. Helper hiện hành vượt qua hai regression PowerShell cục bộ; không thay key/service/registration.
- **BLOCKED:** Chrome activation thất bại sau một lần refresh handle; lượt này không có browser action. **NOT RUN:** event mới, downstream incident/notification, local CSV save, Narrator và app-mediated VM lifecycle. M07–M14 vẫn **NOT READY**.

### 2026-12-24 18:31 UTC — thời điểm policy

- **PASS — xác minh chỉ đọc:** policy 1 (`min_rule_level=5`, `auto_incident=true`) đã bị tắt lúc 2026-12-23 17:28:15 UTC. Alert Wazuh thật số 145 (rule 554, level 5, medium) phát sinh/được tiếp nhận lúc 2026-12-24 09:23:34.963 / 09:23:37.103759 UTC; không có incident tự động liên kết.
- Đính chính cách hiểu thời điểm trước đó: policy đã tắt trước khi alert đến, nên 0 incident/notification là kết quả dự kiến và không chứng minh ứng dụng có lỗi. Không thay đổi bản ghi DB.
- Agent vẫn mất kết nối; cursor nguồn khỏe mạnh tại EOF, không còn byte chờ. Tạo sự kiện thứ hai và bật policy cần phê duyệt mới theo phạm vi cụ thể. M07–M14 vẫn **NOT READY**.

### 2026-12-24 — kiểm tra đường truyền Agent

- **PASS — host read-only:** `WazuhSvc` đang chạy ở chế độ Automatic; XML và phạm vi FIM đã xác minh. Host-only TCP/1515 tới Manager **PASS**, TCP/1514 **FAIL**. Log mới nhất ghi nhận IP trùng khi enrollment và không kết nối được server.
- **BLOCKED — chẩn đoán guest có quyền:** SSH pinned thấy service Manager active, process `wazuh-remoted` tồn tại và listener 1514; phép thử loopback TCP 1514 thất bại. `sudo -n /var/ossec/bin/wazuh-control status` trả `sudo: a password is required`; chưa kiểm tra được trạng thái daemon/log có quyền root và không restart gì.
- Agent 001 vẫn disconnected. Cần sudo trên guest và PowerShell Administrator trước khi sửa registration hoặc dịch vụ. Không thay firewall, key, VM, database hay Wazuh configuration.

### 2026-12-24 — khả năng chạy Browser UAT tự động

- **PASS — kiểm tra runner:** `frontend/package.json` chỉ khai báo Node built-in `node --test`; không có Playwright/Cypress/Selenium dependency, test script hay package đã cài. Đây không phải browser end-to-end runner.
- **NOT RUN:** Browser UAT trên source hiện tại. Lần trước CUA không kích hoạt được Chrome sau khi refresh handle; lượt này không cài dependency và không tạo browser session mới. Các UAT đã có evidence trước đó giữ nguyên trạng thái.
- Môi trường UAT local vẫn đang listen trên port 5177/8014 theo kiểm tra host. Cần phiên browser tương tác hoạt động để hoàn tất assertions còn lại; M07–M14 vẫn **NOT READY**.

### 2026-12-24 23:38 UTC — key-match Agent

- **PASS — chẩn đoán/sửa:** owner-run verifier ban đầu báo `manager_key_read` do Base64 payload bị dùng nhầm làm nonce trước khi đọc Manager key. Đã sửa argv và tách lỗi `invalid_challenge`.
- **PASS — regression và live HMAC:** `scripts/tests/test_verify_wazuh_agent_key_match.ps1` PASS; owner rerun helper đã sửa nhận `KEY_MATCH=PASS`, xác nhận ID/name/key khớp.
- **BLOCKED — transport:** Agent vẫn disconnected; TCP/1514 fail, TCP/1515 pass. Key/registration không bị đổi. Cần đọc trạng thái daemon/listener/UFW/log với sudo để xác định transport failure; chưa restart service.
- Wazuh API `GET /manager/status` trả **403** với role read-only hiện tại; không nới quyền Collector chỉ để chẩn đoán. Cần guest sudo cho phần daemon/UFW/log.
- **2026-12-24 23:46 UTC — continuation:** owner chạy verifier đã sửa và xác nhận `KEY_MATCH=PASS`; key Agent ID/name khớp record Manager. Không thay key hay enrollment. Collector role tiếp tục bị từ chối `GET /manager/status` (HTTP 403); không mở quyền. UAT 5177/8014 đang chạy trên loopback; browser hiện ở `/login`, chưa có assertion mới vì cần owner đăng nhập tài khoản UAT. Một snapshot host cho thấy 5.69 GiB RAM khả dụng, CPU 32%, ổ D còn 111.44 GiB; VM `CyberLab-Wazuh` đã chạy sẵn nên không phát lệnh power. M07–M14 vẫn **NOT READY**.
- **2026-12-24 23:51 UTC — transport read-only:** `WazuhSvc=Running`, host TCP/1514 **FAIL**, TCP/1515 **PASS**; guest `wazuh-manager=active`. `ss -lnt` reported 1514 Recv-Q 129 / Send-Q 128, while state-filtered established and SYN-RECV counts were 0. This is a diagnostic clue, not a root-cause conclusion; guest sudo logs/socket snapshot is pending. No restart or configuration change.
- **2026-12-24 23:55 UTC — production preflight:** the reviewed read-only cursor script confirmed `cyberlab/public`, runtime `cyberlab_app`, loopback; 347 alerts and 0 incidents/notifications/enabled policies. Cursor is healthy at EOF `19,222,528`, generation matched, history skipped, no gap/pending bytes; SFTP read 0 new bytes. No DB or cursor write occurred; no new event was present.
- **2026-12-25 01:56 UTC — Browser UAT:** isolated launcher rechecked `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, non-superuser; backend/UI were restored with Collector/workers disabled. Admin login opened Dashboard. Notification Center showed live updates and one unread Medium notification; closing it preserved the unread count. `cyberlab-alerts.csv` downloaded locally; Audit UI showed successful `report.export` with 2,408 rows. This is isolated UAT data, not production alert evidence. Production DB/source/policy/cursor were not changed.

### 2026-12-25 04:31 UTC — Wazuh transport root diagnostics

- Owner-run sudo read-only output: Manager and required standalone daemons are running; warning/error journal has no entries. Manager auth log repeatedly rejects automatic enrollment for the existing Windows Agent 001/IP as a duplicate, with force replacement disabled. TCP/1514 remains host-only and its kernel accept queue is full at `129/128`; TCP/1515 listens.
- Owner-run elevated Windows artifact: `WazuhSvc=Running`, Agent state `disconnected`, XML and approved FIM scope PASS; local Agent log reports duplicate-IP enrollment and TCP/1514 timeouts. The previously owner-verified HMAC match still stands. No enrollment, key, service, firewall, network, DB, cursor, policy, alert-source or VM mutation was made.
- Diagnosis is partial: repeated rejected enrollment is confirmed; why `wazuh-remoted` is not draining the listen queue is not. No `force`, deletion, re-enrollment, restart or queue tuning was attempted. Internal Wazuh message queue size is not the kernel TCP listen backlog.
- M07–M14 remains **NOT READY**. New production event chain, remaining Browser UAT/Narrator, app-mediated lifecycle and owner acceptance are still outstanding; M03–M06 remain accepted and M15 is not started.
### 2026-12-25 09:13 UTC — chặn Collector khi source generation đổi

- **FAIL — lỗi toàn vẹn được xác nhận:** production snapshot có 8.336 alert Wazuh thật; 7.989 alert thuộc generation mới và 347 thuộc generation cũ. Collector cũ nhận diện gap nhưng vẫn ingest record mới; dữ liệu này không phải fixture nhưng là lịch sử đã vào DB ngoài ý định baseline-at-EOF. Không xóa hoặc sửa các dòng này.
- **PASS — sửa fail-closed:** gap mới chỉ cập nhật metadata checkpoint, giữ generation/offset cũ; checkpoint đã có gap dừng trước source I/O; persistence từ chối batch có gap. cyberlab_test: targeted PostgreSQL 18 passed, 22 deselected; Ruff và diff check PASS.
- **BLOCKED:** cursor apply sentinel thất bại đúng vì dữ liệu production không còn rỗng. Cursor giữ gap tại offset 7,493,750; observed file size 7,500,416. Không reset/rebaseline/xóa/import thêm, không migration và không tạo marker/policy.
- Browser kiểm tra thấy tab UAT 5177/login, nên không ghi thêm authenticated UAT evidence. Production inventory/link 5/5 vẫn đã PASS trước đó. Event chain thật, Narrator, app-mediated lifecycle và owner acceptance vẫn còn; M07–M14 NOT READY, M03–M06 accepted, M15 unopened.
### 2026-12-25 09:25 UTC — Collector đã dừng, preflight recovery PASS

- **PASS:** helper production xác minh cyberlab/public, cyberlab_app, loopback; đặt Collector flag false và restart đúng backend. API health HTTP 200; frontend không restart.
- **PASS — dry-run chỉ đọc:** preflight gap riêng xác nhận checkpoint gap/no pending bytes và hai metadata reads khớp; báo bảo toàn 8.336 alerts, 2 quarantine rows, latest EOF 7.512.427. Lần trước EOF 7.505.012; nguồn tiếp tục tăng giữa các lần gọi.
- **NOT RUN:** chưa apply checkpoint. Cần backup mới đã xác minh, owner phê duyệt chính xác, và chạy lại stable EOF dưới advisory lock. Apply dự kiến chỉ đổi checkpoint, không xóa/sửa alert/quarantine.
- Không tạo alert/incident/notification/policy, không đổi Wazuh/VM/network, không migration. M07–M14 NOT READY; M03–M06 accepted; M15 unopened.
- **PASS — hồi quy cuối:** toàn bộ file PostgreSQL M07 có 43/43 test PASS, một cảnh báo deprecation Starlette/httpx có sẵn; Ruff, Mypy 3 module và git diff --check PASS.


### 2026-12-25 09:37 UTC — xác minh lại UAT, Agent và backup

- **PASS — target UAT:** API/UI loopback ở 8014/5177. Giao dịch chỉ đọc xác nhận `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; runtime và migration roles là non-superuser tách biệt. Chủ dự án đã đăng nhập; `/dashboard` render trong UAT.
- **PASS — Agent thật:** CA-verified Wazuh Manager API báo Agent 001 `cyberlab-windows-host` active. SSH user thường không có quyền đọc file `agent_control`; API là bằng chứng trạng thái có thẩm quyền. Không thay key, cấu hình hay service.
- **PASS — cursor preflight chỉ đọc:** production Collector vẫn disabled; target `cyberlab/public`, 8.336 alert và 2 quarantine rows. Preflight `--rebaseline-after-gap` báo READY ở EOF 7.540.972, `apply=false`. Nguồn đã tăng giữa các lần kiểm tra riêng, nên thao tác apply vẫn phải lấy EOF ổn định mới dưới advisory lock.
- **PASS — backup:** tạo dump custom-format local, Git-ignored; `pg_restore --list` đọc được 387 entries, kích thước 1.000.855 bytes, SHA-256 `d9a02df60aa931470d9f1ca19e05f82dab24c15da418afc0d0291ab0c438eea0`.
- **BLOCKED:** chưa có phê duyệt owner cho checkpoint-only rebaseline; không ghi cursor. Backup và preflight không thay đổi production DB. Collector giữ tắt.
- **NOT RUN:** event FIM mới và chuỗi production Dashboard/Notification/Incident/Audit/CSV; Narrator speech; app-mediated VM lifecycle. Dữ liệu đang thấy trên dashboard là UAT, không phải bằng chứng production. M07–M14 NOT READY; M03–M06 accepted; M15 unopened.


### 2026-12-25 09:45 UTC — inventory production chỉ đọc

- **PASS:** truy vấn read-only trên `cyberlab/public` xác nhận 5 VM, 5 VM-asset links; trạng thái tổng hợp 1 running, 3 stopped, 1 suspended; cả 5 observation không stale.
- **NOT RUN:** không gửi thao tác Start/Stop/Resume/Restart. Lifecycle acceptance vẫn cần VM/action cụ thể do owner chọn và đáp ứng cổng tài nguyên của goal.

### 2026-12-25 09:49 UTC — UAT Notification Center và giới hạn Narrator

- **PASS — UAT cô lập:** phiên Admin tại `127.0.0.1:5177/dashboard` mở/đóng Notification Center; trạng thái `Live updates connected`, một notification UAT còn unread. Không đánh dấu đã đọc và không ghi production.
- **NOT RUN — Narrator:** không có cửa sổ Narrator targetable; automation dừng trước khi gửi phím vào một cửa sổ Chrome khác. Cần bằng chứng nghe thực tế từ owner hoặc một cửa sổ Narrator điều khiển được.
- **BLOCKED — VM lifecycle:** Dashboard chỉ hiển thị một mẫu 2.6 GB RAM khả dụng, thấp hơn gate 4 GiB ổn định; không khởi động guest hoặc gửi lifecycle job.
- Production Collector vẫn tắt; rebaseline cursor chỉ có dry-run/backup PASS, chưa được apply. M07–M14 vẫn **NOT READY**.

### 2026-12-25 09:49 UTC — đối chiếu yêu cầu và release Wazuh

- **PASS — tương thích nền tảng:** tài liệu chính thức Wazuh 4.14 hỗ trợ Ubuntu 24.04; Manager tối thiểu 2 GB/2 core, khuyến nghị 4 GB/8 core và cần 20 GB trống trên volume `/var/ossec` trước first start. Guest Ubuntu 24.04.5 amd64 có 2 vCPU/3.8 GiB: đạt minimum nhưng thấp hơn mức CPU khuyến nghị; root LV 55 GiB có hơn 20 GB trống trước first start. Throughput bền vững chưa nghiệm thu.
- **PASS — phiên bản đã triển khai:** Manager và Windows Agent 4.14.11-1; Agent hiện active qua API đã pin CA. Release index liệt kê 4.14.12 ngày 21/12/2026, nên 4.14.11 không còn là patch mới nhất. Không nâng cấp.
- **NOT ESTABLISHED:** tài liệu release công khai được rà không công bố mốc hết hỗ trợ riêng cho 4.14.11. Không suy diễn thời hạn hỗ trợ.

### 2026-12-25 11:14 UTC — revalidation Wazuh, production và UAT

- **PASS — production read-only:** guard xác nhận `cyberlab/public`, runtime `cyberlab_app`, Alembic head `20261221_03`; 8,967 alerts, 1 incident, 1 notification, 0 policy bật. API/UI production và UAT đều HTTP 200. Không chạy migration hay ghi DB.
- **PASS — Wazuh:** Agent 001 active, last keepalive `11:11:20Z`; cursor healthy/no-gap/history-skipped tại EOF `8,150,949`, pending 0, SFTP không có bytes sau cursor. Ubuntu 24.04.5, Manager 4.14.11-1, 2 vCPU/3.8 GiB, root LV 55 GiB/còn khoảng 43 GiB. Guest đã chạy sẵn; không start/stop/restart.
- **PASS — ranh giới mạng quan sát được:** ảnh console owner cung cấp cho thấy UFW default-deny inbound, forwarding disabled và chỉ mở TCP 22/55000/1514/1515 từ host-only. NAT vẫn là default route và outbound allow, do đó egress isolation chưa được chứng minh.
- **PASS — UAT bổ sung:** 390px không tràn ngang; Escape đóng Notifications và trả focus về trigger, unread không đổi. **NOT RUN:** Narrator speech vì không có targetable window/audio capture.
- **BLOCKED — VM lifecycle:** chưa có VM/action không-vulnerable cụ thể được chọn; một snapshot RAM host là 2.58 GiB, dưới ngưỡng goal yêu cầu ≥4 GiB ổn định trong ba mẫu trước khi start guest. Không thao tác VM.
- M07–M14 tiếp tục **NOT READY**; M03–M06 accepted; M15 chưa mở. Không thay đổi package, firewall, route, Wazuh config, Collector cursor, production data hoặc VM state.

### 2026-12-25 11:23 UTC — cập nhật production chỉ đọc

- **PASS:** preflight transaction read-only xác nhận `cyberlab/public`, loopback, `cyberlab_app`; 8.979 alerts / 1 incident / 1 notification / 0 policy bật. Cursor healthy/no-gap/history-skipped ở EOF `8,161,940`, pending 0, source không có byte mới.
- **PASS:** API qua CA trả hai agent; Windows Agent 001 active lúc `11:23:00Z`. `configured_unverified` là nhãn tĩnh độ đầy đủ cấu hình trước live probe; lời gọi API có xác thực CA đã thành công. SSH host key pin vẫn PASS; Manager `4.14.11-1` active; alert source mount read-only.
- **BLOCKED:** host RAM hiện 2,71 GiB trong một mẫu, dưới gate ổn định ≥4 GiB qua ba mẫu. Một VMware Wazuh VM đang chạy sẵn; Kali VirtualBox dừng. Không phát lệnh lifecycle. Các alert tăng thêm chưa được phân loại thành FIM; không ghi event/policy mới.
- **Capacity plan:** host có 15,19 GiB RAM nhìn thấy, CPU load 43%, D: còn 111,04 GiB. Phương án Manager 5.0 tối thiểu 8 GB/4 cores không thể khởi động với headroom hiện tại 2,71 GiB; cần host có headroom cao hơn hoặc cửa sổ tài nguyên được owner quản lý. Không tạo VM/dịch vụ mới.

### 2026-12-25 11:24 UTC — xác minh Collector và phân loại alert

- **PASS:** preflight trước thấy 2 record hoàn chỉnh sau cursor `8,164,753`; khoảng 5 giây sau, cursor production đã tiến tới EOF `8,167,567`, pending 0, tổng alert tăng 8.982 → 8.985. Đây là bằng chứng Collector đang ingest nguồn thật; không bật/restart worker.
- **PASS:** metadata 12 alert mới nhất chỉ gồm Manager agent 000, rules `5501/5502/5715`, không có `syscheck`. Không tính đây là FIM. Raw payload không được chọn/hiển thị.
- FIM event-chain PASS trước đó vẫn là evidence riêng; lần này không tạo marker/policy và không có direct DB write từ verifier. Collector nền đã persist ba alert trạng thái Manager thật khi bắt kịp source.

### 2026-12-25 11:35 UTC — revalidation Wazuh và cổng nghiệm thu

- **PASS — production read-only:** `cyberlab/public`, `cyberlab_app`, loopback; 8.991 alert / 1 incident / 1 notification / 0 policy bật. Cursor healthy/no-gap/history-skipped ở EOF `8,173,112`, pending 0. So với 11:24, tổng tăng sáu alert khi Collector nền tiến tới EOF; không phân loại chúng là FIM.
- **PASS — Agent/Manager:** API qua CA báo Agent 001 active lúc `11:34:59Z`; SSH pin báo Manager active. Listener 1514 và API 55000 bind host-only; 1515 bind mọi IPv4 nhưng UFW owner xác nhận chỉ cho inbound từ host-only. Không đổi cấu hình.
- **PASS — local services:** production/UAT API health và UI roots HTTP 200. Chrome activation thất bại sau một lần làm mới handle; không gửi input và không có assertion UAT mới.
- **NOT RUN:** Narrator speech và app-mediated lifecycle; chưa có lựa chọn VM/action cụ thể và gate bắt buộc là ≥4 GiB qua ba mẫu ổn định. M07–M14 **NOT READY**, M03–M06 accepted, M15 chưa mở.

### 2026-12-25 11:42 UTC — phân loại metadata alert production

- **PASS — target guard:** truy vấn read-only xác nhận `cyberlab/public`, role `cyberlab_app`, schema `public`, kết nối loopback. Chỉ đọc ID/thời gian, agent, rule, level, severity và boolean `syscheck`; không đọc description/raw payload.
- 12 alert trong cửa sổ rà soát đều là PAM/SSH authentication/session rules `5501/5502/5715`, level thấp, `syscheck=false`; không phải Wazuh service status hoặc FIM. Cursor healthy/no-gap/history-skipped ở EOF `8,175,928`, không có bytes chờ/bytes mới; tổng hiện tại 8.994 alert / 1 incident / 1 notification / 0 policy bật.
- Không ghi DB, áp cursor, đổi policy, tạo marker hay thay đổi Wazuh/VM. Narrator, lifecycle qua ứng dụng và owner acceptance vẫn mở; M07–M14 **NOT READY**.

### 2026-12-25 17:29 UTC — xác minh event chain và Collector hiện tại

- **PASS — Collector:** preflight đầu thấy 4 record nguồn hoàn chỉnh sau cursor `8,178,744`; lần đọc tiếp theo xác nhận cursor tới EOF `8,184,283`, pending 0. Tổng alert tăng `8.997 → 9.003` do Collector nền tiếp tục nhập nguồn thật.
- **PASS — phân loại:** sáu alert mới nhất là PAM/SSH authentication/session rules `5501/5502/5715` của Manager, low severity, `syscheck=false`; không phải Wazuh service status hoặc FIM.
- **PASS — event chain đã có:** alert thật `8521` từ Windows Agent/SFTP, rule `554`, level 5/medium, có `syscheck`; truy vấn chỉ đọc xác nhận 1 incident, 1 notification và 1 auto-create audit liên kết. Audit CSV cho một lần export thành công, filter severity, 39 dòng; browser/download evidence trước đó xác nhận alert 8521 xuất hiện một lần trong CSV.
- Không phát sinh export/API mutation, alert, policy, ghi DB trực tiếp, apply cursor hay VM operation. Narrator, lifecycle qua ứng dụng và owner acceptance còn mở; M07–M14 **NOT READY**.
## 2026-12-25 17:34 UTC — owner screenshot và UAT dashboard

- [x] Ghi nhận ảnh owner gửi: Manager active sau restart; TCP/1514 lắng nghe trên host-only; UFW active, deny inbound, allow outbound, forwarding disabled, chỉ có rule host-only 22/55000/1514/1515 trên ens193.
- [x] Đọc Dashboard UAT `5177`: 5 VM (1 running, 3 stopped, 1 suspended), 5 asset và tất cả đã link; đây là `cyberlab_test`, không phải production evidence.
- [ ] Narrator speech, exact VM/action được owner chọn cho lifecycle qua ứng dụng, và owner acceptance còn mở. M07–M14 **NOT READY**; M15 chưa mở.
## 2026-12-25 17:38 UTC — guest và Agent read-only recheck

- [x] Strict SSH host-key pin PASS; guest Ubuntu Server 24.04.5 amd64, 2 vCPU, `/var/ossec` còn 43 GiB.
- [x] Manager active, zero restarts; Agent 001 active qua CA-configured read-only API; alerts mount `ro`.
- [ ] Default route vẫn qua VMware NAT và outbound allow; egress isolation chưa xác minh. Narrator, VM/action cụ thể và owner acceptance còn mở; M07–M14 **NOT READY**, M15 chưa mở.
- [ ] Điều kiện hiện hành trước khi start guest: VM/action được owner chọn chính xác và 3 mẫu host liên tiếp ≥4 GiB RAM trống. UAT hiện chỉ có một reading khoảng 2.6 GB; chưa đạt gate.
## 2026-12-25 17:43 UTC — Wazuh release/support review

- [x] Official docs confirm 4.14.12 is one patch ahead of deployed 4.14.11; no update performed. Public release index gives no explicit 4.14 EOL date.
- [x] 5.0 alternative assessed: Indexer-backed new deployment, Manager minimum 8 GB/4 cores; current 3.8 GiB/2-vCPU guest and no-Indexer topology are incompatible.
- [ ] Actual `<ciphers>` value remains **NOT VERIFIED** because pinned SSH `sudo -n` requires interactive sudo. No config was changed.

## 2026-12-25 17:49 UTC — Browser UAT continuation

- [x] Read-only UAT target guard PASS for `cyberlab_test` / `m12_test_164f760d21a644baa506437ee4b6ab8a` / `20261221_03`; DB is loopback, migration role is non-superuser and its URL role differs from runtime; UI/API root/health return 200.
- [x] Attempted to resume isolated UAT in a new Chrome tab; physical Escape interrupted automation before `127.0.0.1:5177` loaded. No UI assertion or application write occurred.
- [ ] Narrator spoken output, exact owner-selected lifecycle VM/action, three stable ≥4 GiB host samples before any guest start, and M07–M14 owner acceptance remain open.
- No UI/software tests were rerun; previous PASS evidence was retained. M15 remains unopened.

## 2026-12-25 17:56 UTC — host resource/lifecycle recheck

- [x] One finite read-only snapshot: 3 samples at 5-second intervals: 1.26/1.21/1.18 GiB available; CPU 42/50/68%; D: free 110.9 GiB.
- [x] VMware read-only inventory shows only already-running `CyberLab-Wazuh`; VirtualBox has no running guests.
- [ ] Current 4 GiB × 3 guest-start gate is NOT MET. No guest or lifecycle job was operated. Exact owner-selected safe VM/action, Narrator speech and owner acceptance remain open.

## 2026-12-25 18:00 UTC — Wazuh/production read-only refresh

- [x] Production DB/API guard confirms `cyberlab/public`, revision `20261221_03`, loopback; UI/API return HTTP 200.
- [x] CA-verified Wazuh API reports two active agents; Windows Agent 001 active at 17:59:31 UTC on 4.14.11.
- [x] Collector cursor read-only preflight: healthy/no-gap/history-skipped at EOF `8,193,660`, pending 0, source has no new bytes. Counts: 9,013 alerts / 1 incident / 1 notification / 0 enabled policies.
- No event, DB/cursor/policy, service, network or VM change. Existing genuine FIM evidence was not repeated.

## 2026-12-25 18:04 UTC — application availability and lifecycle gate

- [x] Production and isolated UAT UI/API are loopback-bound; both UI roots and API health endpoints returned HTTP 200.
- [x] Finite host snapshot: available RAM 0.88/1.02/1.02 GiB, CPU 63/57/57%, D: free 110.9 GiB. VMware still has only the already-running CyberLab-Wazuh guest; VirtualBox has none running.
- [ ] Three-sample ≥4 GiB guest-start gate remains unmet. No guest power or lifecycle job was issued. Narrator speech and owner acceptance remain open.

## 2026-12-25 18:10 UTC — owner Narrator observation

- [x] Owner reports Narrator spoke a label on UAT and Escape returned focus to Notifications.
- [ ] Capture exact spoken page/button/panel/live-update labels before closing the accessibility assertions.
- [ ] Lifecycle remains unrun: host RAM gate is unmet and no exact owner-selected safe VM/action is established. Owner acceptance is pending.

## 2026-12-25 18:12 UTC — Manager cipher read attempt

- [x] Host-key-pinned non-sudo SSH read was attempted for only the Manager `<ciphers>` element; guest ACL returned `Permission denied`.
- [ ] Cipher value remains NOT VERIFIED pending owner interactive sudo. No config or permissions were changed.
## 2026-12-27 — Simulation workflow completion in progress

- Root cause: correlated results used the first confirmed link, so insertion order could select a later alert and report the wrong detection/notification latency.
- Implemented selection by earliest Wazuh `event_at`, earliest durable notification timestamp per linked alert, and a persisted chronological evidence timeline. Running sessions load candidate alerts and refresh every 30 seconds; confirmation remains a user action and still revalidates against time plus target-agent/asset evidence. Polling is sequential and cancelled on unmount/terminal state.
- Added PostgreSQL and frontend regression coverage. Targeted PostgreSQL test passed on isolated `cyberlab_test`; full backend suite passed (192 tests + 13 subtests). Frontend suite 64/64, ESLint, full JSX/TypeScript typecheck and Vite production build (1,621 modules) passed. Ruff across backend `app`/`tests` and MyPy across 95 source files passed. Final staged review covered 15 intended paths; whitespace, credential, generated-artifact and secret scans passed. No production DB write, migration, Wazuh change, or VM action was performed.

## 2026-12-27 18:20 UTC — live VMware lifecycle timeout fix verified

- Real UI evidence: Start succeeded for the selected `Ubuntu 64-bit`; Restart dispatched graceful `vmrun stop ... soft` but exceeded the prior 30-second process timeout. A later read-only refresh confirmed the VM stopped. The job was closed as unconfirmed, no automatic retry occurred, and the VM currently has a concrete stopped observation.
- Code gives lifecycle commands a 90-second bound (runner maximum 120 seconds) and durable jobs a 300-second lease to cover graceful stop, positive stop observation, start and verification. Regression tests and docs are updated.
- Verification and deployment: M04 44/44, M05 4/4, full backend 194 passed + 13 subtests, Ruff and MyPy PASS; controlled backend/frontend restart passed. In the production Admin UI, Start job `aac74526` passed in 13.9s (`stopped → running`), Restart job `31f2dc49` passed in 47.6s (`running → running`), and graceful Shut down job `677a451f` passed in 41.8s (`running → stopped`). Final provider refresh confirmed the selected Ubuntu VM stopped, and the corresponding job/audit records were visible. No other VM was power-changed.
- At 18:20 UTC, Wazuh Collector reported `source_error` while `CyberLab-Wazuh` was off; the initial helper required Administrator. This was resolved in the 18:26 UTC entry below by starting only the previously approved VM and verifying live ingestion.

## 2026-12-27 18:26 UTC — real Wazuh ingest restored

- Started only the previously approved exact `CyberLab-Wazuh` VM with the located VMware CLI. Read-only inventory then showed one running VM, the Wazuh Manager guest.
- Read-only Wazuh API showed Manager 4.14.11 and Agent `001` (`cyberlab-windows-host`) active on 4.14.11. After alert `9053` was ingested, the production source checkpoint remained healthy with no gap, retained `initial_history_skipped=true`, and was at EOF (`offset=62,144`, source size `62,144`). Database guard verified `cyberlab/public`, runtime role `cyberlab_app`, loopback.
- Created one benign marker in the approved FIM test directory and retained it. Genuine alert `9053` (rule 554, level 5, Agent 001) was ingested and visible on the production Alerts page; source status read healthy. No fixture or synthetic alert was used.
- Two production policies remain disabled. No global incident policy or configuration was changed; this new alert was not represented as an incident/notification. Existing alert `8521` retains its prior verified downstream incident, notification, audit and CSV evidence.
- No migration, data import, network change, Wazuh upgrade, or additional VM power change occurred. Exact Narrator speech and owner acceptance remain open.

## 2026-12-27 18:31 UTC — production provider state synchronized

- Admin UI `Refresh providers` passed and recorded `inventory.sync` success. A read-only production DB query confirmed five real VMs, each linked to a matching asset.
- CyberLab now reflects `CyberLab-Wazuh` as Running from VMware's running list, with Restart/Shut down/Suspend available. Current other observations are Ubuntu, CentOS and Metasploitable2 stopped, Kali suspended. No other VM power action occurred during this refresh.
- Read-only downstream review confirmed genuine FIM Alert `9053` has no incident and no direct notification while both policies remain disabled. Two unread incident notices in the panel predate Alert `9053`; they were left unread. Existing Alert `8521` retains prior full incident/notification/audit/CSV evidence.
- No code/runtime/database migration was required for this sync. Exact Narrator speech and owner acceptance remain open.

## 2026-12-27 18:43 UTC — Kali saved-state resume verified

- Corrected the VirtualBox resume adapter: saved VMs now resume via `startvm <uuid> --type gui`; paused VMs still use `controlvm <uuid> resume`. Other states fail closed. Added both state-specific command regressions.
- Verification: `tests/test_m04_hypervisors.py` 46/46; Ruff passed. Restarted only project-tracked Backend/Frontend and passed the startup DB guard plus loopback health/UI checks.
- Actual production UI job `ef40994a` passed `suspended → running` in 25.9s after provider refresh; audit `vm.job.complete` succeeded. Kali remains running for owner use. The prior `incomplete_inventory` job remains a failed historical record and was not retried.
- Network boundary remains unresolved: read-only host configs show Kali host-only + NAT and Metasploitable2 NAT + VMware private LAN Segment, with no shared isolated segment confirmed. No target start, attack, network/firewall change or route change was made. Manual simulation/alert correlation using that target is not run; do not infer results from FIM Alert `9053`.
- Narrator exact spoken strings and M07–M14 owner acceptance remain open. M15 is not started.
- Final regression after the code correction: full backend suite 196 passed + 13 subtests, one upstream Starlette/httpx deprecation warning; MyPy passed across 95 source files. No frontend source changed.
## 2026-12-27 19:52 UTC — Simulation result path and current isolated lab layout

- **Simulation software — PASS:** added a manager UI to record an explicit observed yes/no result with notes. Backend requires a manually linked Wazuh alert whose event timestamp falls inside the session; unknown remains the only result without timestamped evidence. Manual results cannot include latency values. No command, VM action or automatic attack was introduced.
- **Verification — PASS:** `backend/.venv/Scripts/python.exe -B -m pytest -q tests/test_simulation_result_schema.py` — 8 passed; targeted PostgreSQL Simulation API regression — 1 passed in `cyberlab_test`; frontend test suite 65/65; ESLint; strict JSX typecheck; Vite production build (1,621 modules); Ruff and targeted MyPy. The browser form itself remains NOT RUN because the Windows desktop is locked.
- **Current lab evidence:** VMware reports the existing Wazuh Manager guest and an Ubuntu target guest running. The target is 2 vCPU/4 GiB, uses only VMware host-only networking, and VMware Tools reports its current host-only address; host-only TCP/22 is closed. Kali is running on a separate VirtualBox host-only adapter. Windows IPv4 forwarding and both host-only interface forwarding flags are disabled, so there is no host-routed path between Kali and the target subnet. The last owner-provided Manager UFW output allowed Agent ports only from the Windows host adapter, not the target guest. No VM names/addresses, network/firewall/VM configuration or power states were published or changed this turn.
- **Still open:** target guest console is inaccessible while Windows is locked; Linux Agent is not installed. Kali and target require an owner-approved isolated shared segment before manual source-to-target testing. Live Simulation correlation, guest acceptance and M07–M14 owner acceptance remain open; M15 is not started.
- **Browser UAT for the new manual-result form:** NOT RUN; the Windows interactive desktop remains locked, so no real UI action was possible.
- **Runtime sync:** project launcher restarted backend/frontend after a read-only target check confirmed production `cyberlab`, loopback, least privilege, and zero queued/running VM jobs. Existing `CYBERLAB_SECURITY_COLLECTOR_ENABLED=true` remained in effect. Post-restart read-only query found 9,067 alert rows and latest ingest `2026-12-27T19:50:26.279786+00:00`, up from the prior 9,062-row snapshot; Collector therefore imported five live source alerts during runtime recovery. No manual alert/policy/session or migration was created.
- **Production safety:** no migration, policy change, synthetic alert or production Simulation session was created; five alert rows entered through the already enabled real Collector. No commit/push was made.

## 2026-12-28 02:13 +07 — trạng thái P0 hiện tại

- **VM thực tế — PASS một phần:** inventory production đã đồng bộ 5 VM/5 asset links. CyberLab UI đã hoàn tất VMware Ubuntu Start/Restart/Shut down và VirtualBox Kali Resume với provider state, job và audit. Không gửi lifecycle action mới trong lượt này.
- **Wazuh/alert — PASS cho endpoint Windows:** Manager 4.14.11 và Agent Windows 001 đã có kết nối thật. FIM Alert `9039` đã tạo incident, notification và audit; Alert `8521` có thêm bằng chứng CSV. Alert `9053` là alert thật đã ingest/hiển thị, nhưng không có downstream incident/notification khi policy tắt.
- **Simulation — phần software PASS, live target correlation BLOCKED:** đã có candidate suggestions dựa trên time/asset-agent evidence, xác nhận tường minh và timeline/latency từ dữ liệu lưu. Chưa có alert thật từ Ubuntu target để xác minh phiên Kali→target; không dùng `9053` để suy diễn simulation.
- **Phòng lab:** Kali hiện duy trì NAT cable-off và chỉ dùng VBox host-only; Ubuntu target đã bỏ NAT NIC và còn VMware VMnet1. Hai hypervisor chưa có segment chung; target SSH/22 đóng và guest chưa được xác thực. Agent package `4.14.11-1` đã kiểm tra checksum/metadata nhưng chưa cài. Không đổi route/bridge/firewall trong bước này.
- **Còn blocker chính:** cần owner mở khóa desktop và đăng nhập trực tiếp console Ubuntu target để kiểm tra OS/arch/network rồi triển khai Agent. Sau đó vẫn phải thiết kế/duyệt segment host-only chung trước khi chạy bất kỳ thao tác Kali→target nào. Không cần RAM check theo chỉ đạo owner.
- **Regression tái sử dụng:** full regression cuối 2026-12-27: backend 196 passed + 13 subtests, frontend 64/64, M04 46/46, strict typecheck, lint, production build, Ruff và MyPy PASS. Không chạy lại vì lượt này chỉ đồng bộ bằng chứng; không có code thay đổi.
- **Trạng thái:** M03–M06 ACCEPTED; M07–M14 chưa được nghiệm thu; M15 chưa mở.
- **Notification contract:** incident notifications chỉ gửi bền vững tới Admin/Analyst active theo role triage; Viewer/Operator không nằm trong fan-out. Test recipient PostgreSQL hiện có đã xác nhận policy. Browser receipt của live WebSocket event vẫn chưa được khẳng định.
## 2026-12-28 — hoàn thiện điều hướng Alert–Incident–Audit

- Đã triển khai lọc audit chính xác theo `entity_type` và `entity_id` xuyên API/repository/UI; Audit Logs nhận deep link từ Alert/Incident và link ngược về Alert/Incident với ID hợp lệ. Link từ chi tiết Alert/Incident chỉ hiển thị khi permission `audit:read` có mặt.
- Không đổi schema, migration hoặc dữ liệu thật. PostgreSQL integration test trên `cyberlab_test` 1/1, frontend security tests 20/20, ESLint/typecheck/Ruff PASS.
- Runtime project được start có kiểm soát trên loopback; OpenAPI và source UI runtime xác nhận code mới đã được nạp. Admin UAT click-through hiện PASS trên `cyberlab_test`; test này ghi Incident #2/Audit trong schema test, không ghi `cyberlab`.
## 2027-01-02 02:48 UTC — nối Alert → Incident → Audit

- Từ Alert detail, user có quyền `incidents:manage` mở form tạo incident có sẵn Alert ID. Form gọi API create thật; backend lưu liên kết trong cùng transaction và audit `security.incident.create`. Người không có quyền không thấy action; API tiếp tục enforce RBAC.
- Verification: PostgreSQL test cô lập 1/1 trên `cyberlab_test`, xác minh `alert_ids` và audit; frontend 67/67; ESLint, strict typecheck, Vite build PASS (1,622 modules). Không sửa database thật hoặc chạy migration.
- Admin Browser UAT cho link mới **PASS**: Alert #2408 → Incident #2 → Audit success trong schema `cyberlab_test`; read-only DB xác minh association và đúng một audit. Viewer/browser role check chưa chạy. Cross-hypervisor target path còn **BLOCKED**; không đổi mạng/VM và không đánh dấu M07–M14 accepted.
- 2027-01-02 03:03 UTC recheck: `vmrun list` showed only the already-running Ubuntu guest; Wazuh guest was absent. Host TCP/22 and TCP/1514 were unreachable. The approved Wazuh start helper stopped at its Administrator guard (`VM_START=BLOCKED reason=Administrator_required`), so no VM was started. An elevated PowerShell run is the only current prerequisite for restoring this live check.
- 2027-01-02 03:12 UTC: started only the approved `CyberLab-Wazuh` VM through VMware Workstation; both Wazuh and Ubuntu now appear in `vmrun list`, and ports 22/1514/1515/55000 are reachable. Read-only Wazuh API shows Agent 001 active on 4.14.11. The guarded production helper paused Collector (`cyberlab/public`, health `ok`). SFTP is still blocked: mount unit inactive/disabled, `alerts.json` returns `FileNotFoundError`, checkpoint remains `gap=true`; no cursor apply or production alert write occurred.

## 2027-01-02 03:25 UTC — khôi phục Wazuh Collector và kiểm tra FIM thật

- [x] Owner đã khởi động mount SFTP đã duyệt; xác minh unit `active`, `disabled` khi boot và bind mount `ro` tới `/var/ossec/logs/alerts`. Không sửa file nguồn.
- [x] Cursor `--rebaseline-after-gap` read-only preflight **READY** trên `cyberlab/public`/`cyberlab_app`, giữ nguyên 9.067 alert và 2 quarantine. Chạy `--apply` sau khi preflight PASS; helper lấy advisory lock, giữ nguyên dữ liệu và chỉ đặt checkpoint ở EOF 51.943 byte.
- [x] Bật lại Collector qua helper có DB guard. Health `ok`, flag `true`; cursor healthy/no-gap, `offset=61.625` bằng source size. Tổng alert thật tăng lên 9.077; không import history.
- [x] Manager `4.14.11` và Agent Windows `001` active. Tạo đúng một marker lành tính trong FIM directory đã duyệt; alert thật `9081` (Agent `cyberlab-windows-host`, rule `554`, level 5) khớp filename trong source JSON. Cursor tiếp tục healthy/no-gap và đạt EOF; tổng hiện tại 9.087.
- [ ] **NOT RUN — downstream mới:** policy tạm `min_rule_level=5`, `enabled=true`, `auto_incident=true` đã được owner phê duyệt trước, nhưng chưa kích hoạt vì production browser chưa có session Admin. Khi bật, policy áp dụng mọi alert mới level 5+ trong thời gian ngắn của một event window; sau đó phải disable ngay. Alert `9081` chưa có Incident/Notification tự động. Owner cần đăng nhập Admin để hoàn tất Dashboard/CSV và chuỗi incident/audit; evidence cũ cho alert `8521` vẫn là luồng riêng.
- [ ] Kali→Ubuntu target, live Simulation correlation và owner acceptance M07–M14 còn mở. M03–M06 vẫn ACCEPTED; M15 chưa bắt đầu.

## 2027-01-02 05:26 UTC — final software regression

- **PASS — backend full suite:** `backend\.venv\Scripts\python.exe -B -m pytest -q --tb=short` — 212 passed, 0 failed, 13 subtests passed; one existing Starlette/httpx deprecation warning. Integration-test source guards require both test URLs to target `cyberlab_test` with separate runtime/migration roles.
- **PASS — backend quality:** Ruff `check app tests`; MyPy `app` (96 source files).
- **PASS — frontend:** Node test runner 70/70, ESLint, `tsc --noEmit`, and Vite production build (1,622 modules).
- **Unchanged live blocker:** the latest owner output shows Manager `alerts.json` present but the SFTP target unmounted. A non-interactive attempt to start the already-approved read-only mount returned `sudo: a password is required` before any state change. Cursor preflight/apply, Collector restart, policy, and production data remain untouched in this continuation.
- M07–M14 remains NOT READY pending restored SFTP visibility, downstream live event chain, Kali-to-target isolation/correlation, and owner acceptance. M03–M06 remain ACCEPTED; M15 remains unopened.

## 2027-01-02 21:36 +07 — live Collector và Alert → Incident evidence

- **PASS:** Owner bật read-only SFTP mount. Cursor recovery chạy trên `cyberlab/public`/`cyberlab_app`; preflight `READY` và apply đạt guard, giữ nguyên 9.087 alert cùng 2 quarantine rows, không nhập lịch sử. Collector được bật lại qua helper có DB guard; health `ok`, checkpoint healthy.
- **PASS:** Một benign marker mới tạo genuine Wazuh Alert 9095 (rule 554, level 5, Windows Agent `cyberlab-windows-host`). Incident #3 liên kết chính xác Alert #9095 và ghi `security.incident.auto_create`; Notification panel hiện notification mới; Dashboard hiển thị 9.095 persisted events và 3 incidents.
- **PASS:** Filtered production alerts CSV gồm 43 dòng, có Alert 9095 và không có raw JSON. Incident CSV gồm 3 incident rows. Cả hai export có `report.export` success audit.
- **PASS:** Temporary threshold-5 policy đã tắt lại sau một event; Collector vẫn chạy. Không migration, import history, sửa/xóa alert source hoặc thao tác VM/network.
- **OPEN:** Kali-to-target isolated path và genuine Simulation correlation chưa chạy; exact Narrator speech và owner acceptance chưa chốt. M07–M14 vẫn **NOT READY FOR ACCEPTANCE**; M03–M06 **ACCEPTED**; M15 unopened. Evidence: `docs/reports/m11-m14/E-PROD-FIM-CHAIN-2027-01-02.md`.

## 2027-01-03 01:09 +07 — sửa triage PostgreSQL và làm mới notifications

- **Root cause:** PostgreSQL log ghi `FOR UPDATE cannot be applied to the nullable side of an outer join`; `SecurityAlert.agent` dùng eager LEFT JOIN và repository khóa cả join thay vì chỉ khóa hàng alert.
- **Sửa source:** truy vấn dùng `FOR UPDATE OF security_alerts`, giữ nguyên column-only runtime grant và raw-alert immutability. Test PostgreSQL xác nhận triage, duplicate conflict, audit và quyền RBAC.
- **Notification:** thêm serialized refresh để event/reconnect khi request đang bay không bị bỏ; copy UI nêu rõ alert chưa thành incident không tạo notification. Production read-only kiểm tra thấy alert gần nhất chưa có incident link hay notification, nên không có notification mới theo policy hiện tại.
- **PASS:** backend `test_m07_security_postgres.py` 50/50; frontend 71/71; Ruff, MyPy, ESLint, TypeScript typecheck và Vite build PASS.
- **BLOCKED:** production backend restart bị automatic command review chặn trước khi thực thi; không process hay dữ liệu nào đổi. Live triage sau deploy chưa được xác minh. Xem `docs/reports/m11-m14/RECOVERY-LOG.md`.
