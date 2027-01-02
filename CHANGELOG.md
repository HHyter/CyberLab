## 2027-01-02 — xác minh Dashboard/Alert/CSV và inventory live

- Browser UAT production xác nhận phân nhóm Dashboard và deep link Alerts trên dữ liệu thật; Alert 9081 xuất hiện trong CSV 42 dòng với rule 554 và `security_event`; audit xuất báo cáo thành công. Làm mới provider qua UI xác nhận đủ 5 VM và trạng thái hiện tại. Collector đang tạm dừng; SFTP chưa thấy `alerts.json`, nên chưa áp dụng cursor hoặc tạo event mới.

## 2027-01-02 — phục hồi cursor sau source outage có guard

- Thêm `--rebaseline-after-source-unavailable` cho đúng checkpoint `degraded/source_unavailable`, không gap và không partial line. Preflight yêu cầu database production đúng target, lock Collector, hai metadata EOF ổn định; apply kiểm tra lại checkpoint và số lượng alert/quarantine trước khi chỉ cập nhật cursor.
- Toàn bộ `test_m07_security_postgres.py`: 49/49 PASS trên `cyberlab_test`; Ruff và targeted MyPy PASS. Xác minh alert/quarantine được giữ nguyên và unsupported/partial state hoặc count lệch bị từ chối. Chưa chạy live preflight hoặc apply vì bind mount hiện không gắn và SFTP target chưa thấy file.
- Làm mới `DEMO-SCRIPT.md` với dữ liệu production/browser gần nhất và các gate còn mở; không tuyên bố Alert 9081 đã có incident/notification chain.

## 2027-01-02 — tách category trên Dashboard và điều hướng sang Alerts

- Dashboard API bổ sung counts `security_event`, `system_status`, `unclassified`; UI giải thích severity/day totals vẫn gồm mọi Wazuh event và mở đúng bộ lọc Alerts theo category. Deep link `event_category` được khôi phục vào bộ lọc khi mở trang.
- PostgreSQL targeted tests 5/5; frontend 70/70; ESLint, strict typecheck, Vite build (1,622 modules), Ruff và MyPy PASS. Controlled restart không migration; health `ok`, UI 200, OpenAPI xác nhận `DashboardAlerts.by_category`. Phần kiểm tra trực tiếp bằng Admin được ghi ở mục production bên dưới.

## 2027-01-02 — phân loại Wazuh security events và service status

- Bổ sung phân loại an toàn dựa trên rule ID/groups, bộ lọc Alert list/CSV và correction cho ghi chú lịch sử đã gọi `5501/5502/5715` là status. Unknown metadata giữ `unclassified`.
- PostgreSQL targeted regression 5/5, frontend 68/68, ESLint, strict typecheck, Vite build (1,622 modules), Ruff và MyPy đều PASS. Production read-only guard phân loại 9,083 security events và 4 service-status records; rule 5501/5502/5715 là security/authentication events. Backend/frontend được controlled restart; health `ok`, OpenAPI có `event_category`, UI root 200. Browser click-through vẫn chờ Admin login; không migration, policy change hoặc manual/fixture production DB write nào được thực hiện. Collector tiếp tục hoạt động theo cấu hình đã bật.

## 2026-12-28 — ghi nhận blocker kết nối Kali–Ubuntu

- Ghi lại phép thử liên kết VirtualBox host-only sang VMware VMnet1 và kết quả không tương thích interface. Đã rollback NIC phụ Kali về NAT cable-off, xác minh trạng thái trước đó được giữ nguyên.
- Không ghi production DB, không đổi route/firewall, không cài Wazuh Agent trên target, không chạy simulation hoặc thao tác power state VM.

## 2026-12-27 19:52 UTC — hoàn thiện kết quả thủ công của Simulation

- UI cho phép ghi rõ quan sát `Detection observed` hoặc `No detection observed` với ghi chú sau khi một cảnh báo có timestamp trong phiên được liên kết thủ công.
- API từ chối manual result thiếu ghi chú, thiếu timestamped alert link hoặc tự khai báo latency. Kết quả vẫn `Unknown` khi thiếu timestamp; latency chỉ tính ở luồng correlated alert đã xác nhận.
- Verification: schema 8/8, PostgreSQL Simulation API 1/1 trên `cyberlab_test`, frontend 65/65, lint, typecheck, build, Ruff và MyPy PASS. Không migration hoặc manual record production; project runtime restart giữ Collector đang bật và tiếp nhận thêm 5 alert thật từ nguồn đã cấu hình.

## 2026-12-27 17:35 UTC — xử lý timeout lifecycle từ bằng chứng VMware

- Live Start trên Ubuntu 64-bit qua UI xác nhận `stopped → running` trong 18 giây. Live Restart đầu tiên phát hiện lỗi: timeout 8 giây làm job `uncertain` dù VMware sau đó xác nhận guest đã dừng. Job được ghi rõ unconfirmed qua audit; không retry.
- Root cause là timeout mặc định 8 giây chỉ được override cho Start, không áp dụng cho graceful shutdown/suspend/resume. Mọi provider lifecycle CLI call hiện dùng timeout tối đa 30 giây; vẫn giữ xác minh provider và không replay sau timeout.
- Regression adapter M04 43/43 PASS; full backend PASS với 192 passed và 13 subtests; Ruff, MyPy PASS. Runtime đã được restart có kiểm soát; health 200, unauthenticated session probe 401 như kỳ vọng. Read-only `vmrun list` hiện báo 0 VMware VM đang chạy và Collector ghi `source_error`; thao tác start đúng `CyberLab-Wazuh` bị script chặn vì shell hiện tại không có quyền Administrator. Live Restart retest qua UI và Collector retest chờ khôi phục guest/owner login.

## 2026-12-27 17:10 UTC — khôi phục khóa lifecycle job không xác định

- Thêm `POST /api/v1/jobs/{job_id}/resolve-unconfirmed` để người vận hành đóng job ambiguous sau khi review một provider observation mới và cụ thể. Trạng thái kết thúc là `failed`, giữ phase gốc và ghi audit `completion_confirmed=false`; không retry hoặc gửi hypervisor command.
- Jobs UI chỉ hiển thị hành động khi quyền, provider availability và observation freshness đạt; confirmation mô tả rõ hậu quả và lỗi giải thích khi còn thiếu điều kiện.
- Isolated PostgreSQL regression 1/1, frontend 63/63, ESLint, strict typecheck, Vite production build 1,621 modules, Ruff và MyPy 119 files PASS. Backend full suite 192 passed + 13 subtests; bootstrap health test đã được cô lập khỏi workers nền sau khi lần chạy đầu phát hiện tranh advisory lock với Collector runtime. Collector production không bị dừng hoặc sửa.

## 2026-12-27 16:33 UTC — Simulation latency dựa trên event đã lưu

- Simulation `correlated_alert` tự tính detection latency từ session start đến Wazuh event time; notification latency từ event time đến notification row đầu tiên liên kết alert.
- API không nhận số đo correlated do client gửi; interval thiếu, không timezone hoặc âm hiển thị Unknown. UI mô tả rõ các mốc và không gọi notification row là browser receipt.
- PostgreSQL API regression chạy trên `cyberlab_test`; backend full suite 191 tests + 13 subtests, frontend 62/62, lint/typecheck/build, Ruff và MyPy đều PASS. Runtime loopback được restart để phục vụ source mới. Không ghi production DB hoặc chạy VM lifecycle trong lượt này.

## 2026-12-27 16:08 UTC — core Wazuh pipeline và Simulation evidence

- Recovered the approved Wazuh source generation safely: read-only preflight and guarded `--apply` rebaseline to verified EOF; retained all 9,019 existing alerts and 2 quarantine rows. Collector imported only 16 post-baseline genuine alerts and reached healthy/no-gap EOF.
- One approved harmless FIM marker produced genuine alert 9039 (rule 554, medium), auto-incident 2, one notification and one success audit. The one-shot level-5 policy was immediately disabled; no policies remain enabled.
- Simulation correlation now suggests only alerts within the session time window with exact linked target-Agent/asset or source/target-asset IP evidence. Human confirmation is required and revalidated; unlinked `correlated_alert` results are rejected. Added PostgreSQL and frontend regression coverage.
- Targeted PostgreSQL Simulation test 1/1, frontend Simulation tests 3/3 and frontend typecheck passed; the full final regression is recorded below. The Git checkpoint for this diff is pending exact review.

## 2026-12-27 — final core regression

- Backend full suite: 190 passed + 13 subtests; one upstream Starlette/httpx deprecation warning.
- Frontend suite 62/62, ESLint, full JSX/TypeScript typecheck and production build (1,620 modules) passed. Ruff and MyPy passed for the changed simulation backend files.
- Owner-confirmed Browser UAT: Narrator announced the Notifications label and focus returned to the control after Escape.
- The 14-path implementation/evidence diff was reviewed and pushed as `a81a693b00055b40c9178e9d349b9e3740f5be1d` to `feature/final-live-integration`. No production migration or unrelated feature polish was performed.

## 2026-12-25 17:29 UTC — xác minh live FIM chain

- Cursor Wazuh đã bắt kịp EOF `8,184,283`; sáu alert mới nhất chỉ là status, không có `syscheck`.
- Truy vấn production read-only xác nhận alert FIM thật 8521 còn liên kết incident, notification, audit và CSV export evidence đã có. Không tạo event/export hay thay đổi DB.

## 2026-12-25 11:42 UTC — phân loại alert và cursor

- Ghi nhận truy vấn production chỉ đọc, target guard PASS; 12 alert được rà là trạng thái Manager, không có `syscheck`, không tính là FIM.
- Cursor healthy/no-gap ở EOF `8,175,928`, không có bytes chờ. Không tạo dữ liệu/policy, áp cursor hoặc thao tác VM.

## 2026-12-25 11:35 UTC — Wazuh/live revalidation

- Cập nhật bằng chứng read-only: production cursor healthy ở EOF `8,173,112`, Agent 001 active, Manager active, các API/UI loopback trả HTTP 200.
- Ghi rõ TCP/1515 bind wildcard nhưng UFW giới hạn ingress theo host-only; không thay listener hoặc firewall.
- Ghi nhận Chrome activation thất bại mà không gửi input; Narrator, VM lifecycle và owner acceptance còn mở. M07–M14 **NOT READY**; M15 chưa mở.

## 2026-12-25 11:01 UTC — xác minh UFW inbound và Wazuh runtime

- Ghi nhận ảnh console owner gửi: `wazuh-manager` active sau restart; listener TCP/1514 host-only có queue `0/128`; UFW active, deny inbound, allow outbound, forwarding disabled, chỉ mở inbound host-only TCP/22/55000/1514/1515.
- Read-only check xác nhận `cyberlab/public`, `cyberlab_app`, loopback; Agent 001 active; cursor healthy/no-gap tại EOF `8,142,684`; production/UAT API và UI HTTP 200.
- Alert total hiện 8,958, tăng 9 so với snapshot 10:52; do đó không gắn nhãn quiet-window cho snapshot hiện tại. Có 1 incident, 1 notification, 0 enabled policies.
- Ghi rõ outbound/NAT egress isolation vẫn chưa được bảo đảm. Không thay firewall/network, DB, policy hoặc VM power. RAM không còn là gate theo chỉ đạo owner; thao tác lifecycle vẫn cần owner chọn VM/action cụ thể. M07–M14 **NOT READY**, M15 chưa mở.

## 2026-12-25 10:52 UTC — xác minh DB/Collector sau kiểm tra guest

- `db_migrate --target app --verify-head` PASS ở `20261221_03`; read-only DB guard xác nhận `cyberlab/public`, `cyberlab_app`, loopback.
- Checkpoint healthy/no-gap, Agent active; 8,949 alert không tăng trong hai snapshot chỉ đọc cách nhau 35 giây.
- Không migration, policy change, VM action hoặc network change được khởi động trong lượt kiểm tra; Collector tiếp tục chạy theo cấu hình hiện hành.

## 2026-12-25 10:47 UTC — làm mới bằng chứng guest/network

- Xác minh read-only Ubuntu Server 24.04.5, Manager active, 43 GiB free trên Manager volume, alert bind mount `ro`, SSH host-key pin và TCP host-only/NAT path.
- Ghi rõ UFW defaults nhưng active rule list cần sudo; NAT default route nghĩa là chưa chứng minh egress isolation.
- Ghi RAM host 2.54 GiB; không gửi VM job. Không đổi firewall, route, database hoặc VM power.

## 2026-12-25 10:36 UTC — ghi rõ blocker nghiệm thu còn lại

- Ghi nhận UAT 5177 ở `cyberlab_test`, production/UAT UI và API đều HTTP 200; không phát sinh UAT write.
- Ghi nhận host preflight 2.41 GiB RAM khả dụng và 111.05 GiB trống trên ổ D:. Chưa đạt điều kiện RAM ≥4 GiB ổn định cho live lifecycle; không tạo VM job.
- Ghi checklist Narrator cần lời đọc thực tế, VM cần owner chọn chính xác VM/action và M07–M14 vẫn chờ owner acceptance.
- Checkpoint source/test/evidence đã push tại `cd4e94060e894bd6085feb2a2702d7d42632429a`; M15 chưa mở.

## 2026-12-25 10:32 UTC — production FIM browser/CSV và Collector ổn định

- Wazuh SFTP source giữ một SSH/SFTP session đã pin host key qua nhiều lượt poll; worker tái sử dụng source và đóng/tạo lại sau lỗi transport, khi cấu hình đổi hoặc khi worker dừng.
- Thêm regression cho một kết nối dùng lại qua nhiều lần đọc, reconnect sau lỗi SFTP và vòng đời source của Collector.
- Targeted verification: Wazuh parser/SFTP 37/37 PASS; M07 PostgreSQL 43/43 PASS trên `cyberlab_test`; Ruff/Mypy PASS. Collector production đã restart có guard và bật lại; health/DB target PASS. Hai snapshot cách nhau 35 giây giữ nguyên 8,939 alert; cửa sổ gần nhất không có alert mới.
- Production browser xác nhận alert 8521 → Incident #1 → Notification chưa đọc → Audit success; export CSV Medium có 39 dòng, chứa đúng một dòng alert 8521, 5,763 bytes; `report.export` audit thành công. File được tải vào Downloads; hash được ghi trong evidence, không đưa path máy vào source.
- Policy tạm đã tắt lại. Narrator speech, app-mediated VM lifecycle và owner acceptance vẫn mở. Không commit/push trong mục cập nhật này.

## 2026-12-25 08:47 UTC — đồng bộ VM production thứ năm

- Reload backend/frontend bằng launcher có PID guard sau khi phát hiện backend đã khởi chạy trước cấu hình VMware root mới; health/UI PASS.
- Provider sync qua Admin UI ghi đủ 5 VM production; tạo và liên kết Asset #5 `CyberLab-Wazuh`. Post-check DB và audit PASS: 5 VM/5 assets/5 links.
- Không chạy VM lifecycle, migration hay thay Wazuh/network. Các gate nghiệm thu M07–M14 khác vẫn mở.

## 2026-12-25 08:31 UTC — đối chiếu provider với production inventory

- VMware/VirtualBox read-only discovery xác nhận tổng cộng 5 VM; production DB vẫn có 4 VM, thiếu `CyberLab-Wazuh`.
- Không chạy provider sync hoặc tạo asset vì chưa có authenticated Admin session; bốn liên kết hiện có được giữ nguyên. Không thay đổi power state.
- Ghi nhận chính xác gap 4/5 vào TASKS, PROGRESS và báo cáo nghiệm thu.

## 2026-12-25 08:23 UTC — xác minh FIM production và chặn cursor rebase

- Xác minh chỉ đọc hai alert Wazuh/syscheck thật đã tồn tại cho marker được duyệt; ghi rõ chúng chưa có incident/notification và chưa đủ bằng chứng CSV/audit event-specific.
- Chạy cursor preflight mặc định read-only; guard từ chối checkpoint đã có dữ liệu và vẫn báo `gap=true`. Không apply, reset, import lịch sử, dừng Collector hoặc ghi production.
- Cập nhật tiến độ giữ M07–M14 **NOT READY** với các cổng UAT còn mở.

## 2026-12-25 08:10 UTC — nối asset production

- Nối 4/4 VM đã có trong production inventory với asset qua API được bảo vệ bởi RBAC/CSRF; ghi 4 asset và 4 quan hệ một-một.
- Không tự khai báo hostname/IP chưa xác minh; audit và truy vấn chỉ đọc sau thao tác đều PASS.
- Không thay đổi Wazuh, cursor, policy, migration, VM power state hoặc network; M07–M14 vẫn chưa nghiệm thu.

## 2026-12-25 08:01 UTC — recheck cursor production và giới hạn Narrator

- Chạy read-only preflight đúng target `cyberlab/public`; giữ `gap=true`, không áp dụng checkpoint và không điều khiển Collector.
- Xác nhận Narrator không có app/window targetable trong inventory hiện tại; lời đọc thực tế vẫn chưa được kiểm tra.
- Cập nhật báo cáo acceptance với snapshot cursor và các gate còn mở.

## 2026-12-25 07:57 UTC — cập nhật báo cáo nghiệm thu tổng hợp

- Ghi nhận production/UAT API và UI đều trả HTTP 200 trên loopback.
- Cập nhật báo cáo nghiệm thu tổng hợp; giữ trạng thái M07–M14 **NOT READY** vì production event chain, CSV save, Narrator, lifecycle thật và owner acceptance chưa đủ bằng chứng.

## 2026-12-25 07:51 UTC — xác minh asset links và sửa keyboard focus

- Xác minh lại 5/5 VM UAT đang liên kết asset; không tạo liên kết trùng và không sửa production.
- Dialog lifecycle nhận trigger element tường minh để giữ được focus restore sau khi nút kích hoạt bị disable. Escape và Cancel đều đưa focus về Start; chưa gửi Queue Start.
- Frontend: **62/62 tests PASS**, lint/typecheck/build **PASS**. M07–M14 vẫn chờ các cổng production và owner acceptance.

## 2026-12-25 07:32 UTC — liên kết VM với asset trong UAT

- Tạo 5 asset và liên kết nguyên tử cho 5 VM hiện có thông qua UAT UI; tên lấy từ inventory đã quan sát, hostname/IP để trống, loại `other`, criticality `unknown`.
- Read-only UAT guard sau thao tác xác nhận `cyberlab_test` / schema `m12_test_164f760d21a644baa506437ee4b6ab8a` / revision `20261221_03`, loopback, runtime và migration roles không-superuser; xác nhận 5 asset, 5 link và audit `5/5` thành công.
- Không ghi production, không migrate, không thao tác VM lifecycle, và không thay đổi Wazuh.

## 2026-12-25 07:22 UTC — xác minh lại Wazuh và cursor

- Owner-run read-only Manager snapshot and CA-verified API now agree: Agent 001 is active, one host-only TCP/1514 session is established, and the listener queue is `0/128`. No service, registration, key, firewall or network state changed.
- Rechecked only checkpoint and Wazuh tail metadata against guarded `cyberlab/public`: generation matches, checkpoint still carries `gap=true`, and three new complete records are Manager level-3 records with no FIM metadata. No cursor/Collector/DB write was attempted.
- Inspected current isolated UAT VM inventory/action availability without clicking lifecycle controls. No app-mediated VM operation, production event, policy activation, migration or acceptance was performed.

## 2026-12-25 07:10 UTC — VM inventory và notification transaction cleanup

- Sửa transaction lifecycle cho WebSocket auth revalidation; thêm PostgreSQL test chứng minh socket idle/heartbeat không giữ transaction mở.
- Sửa cấu hình hypervisor local bị ignore để discovery bao gồm VMX root của CyberLab-Wazuh; UAT hiển thị chính xác 3 VMware stopped, 1 VMware running và VirtualBox suspended.
- Regression: M07 PostgreSQL **38/38 PASS**, Ruff/Mypy **PASS**, hypervisor **43/43 PASS**. Không đổi production data hoặc trạng thái VM.

## 2026-12-25 06:52 UTC — Wazuh live revalidation

- Cập nhật evidence Manager/Agent, production DB/source cursor và isolated UAT Audit view.
- Xác nhận production Collector đang ghi alert thật, nhưng cursor còn `gap=true`; tail sample không có Windows FIM record, incident hoặc notification.
- Không đổi source code, database, cursor, policy, service, network hoặc VM; không đánh dấu M07–M14 accepted.

## 2026-12-25 06:34 UTC — evidence update

- Updated final integration records with the current read-only Wazuh Agent heartbeat, production cursor/source gap state, live alert counts, and the isolated UAT Audit refresh.
- Clarified that the production policy model is global by rule level and that actual Narrator speech was not verified because the available audio capture cannot run with this model.
- No application code, migration, production policy, cursor, network, firewall, or VM state was changed by this evidence update.

## 2026-12-25 06:11 UTC — tiếp tục thu thập Wazuh đã được duyệt

- Khởi động lại ứng dụng loopback đúng theo tiến trình đã theo dõi, bật Wazuh Collector và tắt các worker VM/inventory/metrics không cần thiết.
- Ghi nhận dữ liệu Wazuh thật: 625 cảnh báo production; cursor tiếp tục tiến trong generation hiện tại nhưng vẫn giữ `gap=true`; không có policy bật, incident hoặc notification. Agent 001 đang active.
- Nghiệm thu trình duyệt production có xác thực và sự kiện FIM lành tính mới vẫn còn mở; không tạo marker hoặc policy.

## 2026-12-25 06:01 UTC — đính chính trạng thái cursor production

- Bổ sung kiểm tra chỉ đọc: production hiện có 394 cảnh báo; cursor thuộc generation hiện tại và mang cờ `gap=true`; snapshot source còn bốn bản ghi hoàn chỉnh sau vị trí cursor.
- Đính chính bằng chứng trạng thái Collector: biến trong `.env` bị Git ignore là `true`, nhưng chưa xác minh giá trị hiệu lực của tiến trình đang chạy hoặc nguyên nhân dữ liệu tiến lên. Lần kiểm tra này không ghi production hay điều khiển dịch vụ.

## 2026-12-25 05:52 UTC — Wazuh generation-gap safety

- Added regression tests for a missing rotated source generation and for ingestion that retains an explicit source-gap state in PostgreSQL.
- Recorded the latest read-only Manager socket evidence and targeted test results. Production Collector remains disabled; no production records or cursor were changed.

## Local production runtime restored — 2026-12-25 05:45 UTC

- Khởi động lại giao diện/API local sau khi guarded DB-role/target check PASS.
- Process-only overrides giữ Collector, VM worker, inventory sync và metrics tắt; `.env` và production data không thay đổi.
- Production và isolated UAT endpoints trả HTTP 200; M07–M14 vẫn NOT READY.

## Wazuh heartbeat and UAT evidence — 2026-12-25 05:41 UTC

- Ghi nhận Agent 001 hoạt động trở lại qua Manager API và kết nối TCP/1514 đã được thiết lập, không cần restart hoặc đổi identity.
- Phát hiện source generation mới không khớp cursor production; giữ Collector tắt và không import/skip dữ liệu. Ghi rõ 29 record metadata-only, không có syscheck record.
- Khôi phục Browser UAT cô lập trên `cyberlab_test`; xác nhận Audit và Dashboard tải được. UAT data không được tính là production evidence.
- M07–M14 vẫn NOT READY; không mở M15.

## Browser focus contrast and Wazuh source diagnostic — 2026-12-24

- Replaced the translucent keyboard focus outline with a solid high-contrast indicator and verified the live UAT Sign in button at 7.37:1 against white. Frontend tests 62/62, lint and production build passed after the CSS change.
- Recorded the owner's read-only guest output: the SFTP bind mount remains disabled/inactive and unmounted; the 18,852,518-byte Manager alerts file is absent from the restricted SFTP view. No source payload, database, mount, policy or Collector state was changed.
- Narrator speech, production event-chain acceptance and app-mediated VM lifecycle remain open; M07–M14 remains NOT READY.

## Browser UAT login accessibility — 2026-12-24

- Verified the isolated UAT sign-in page's accessible labels, password input semantics and forward/reverse keyboard focus order without submitting credentials.
- Narrator speech and visual focus-ring contrast remain unverified; no database changes were made.

## Wazuh cursor recovery guard — 2026-12-24

- Cursor preflight and the one-time EOF baseline now accept the exact empty missing-source sentinel when the prior poll recorded `degraded/source_unavailable`; other errors and any partial/existing data state remain fail-closed.
- Added PostgreSQL regressions for recovered source-unavailable state and rejected health/error combinations. M07 security/Collector tests pass 36/36, targeted Ruff/Mypy pass.
- Current production SFTP mount remains absent and preflight remains blocked. No cursor apply, Collector start, policy change, marker creation or production data write was performed.

## SFTP cursor rotation guard — 2026-12-23

- Initial cursor preflight now rejects a source whose size, mtime or first-line generation changes during inspection.
- Added a fake-SFTP rotation regression. Parser/SFTP 33/33, PostgreSQL Collector/security 32/32, Ruff and Mypy passed. No live source or production data was changed.

## Guarded Wazuh cursor preflight — 2026-12-23

- Added a guarded one-time initial cursor baseline tool. It defaults to read-only and requires explicit `--apply`, exact target/sentinel/empty-data checks, pinned SFTP metadata and an idle Collector lock.
- Added PostgreSQL regression coverage for history-skip guard and lock behavior; 32 M07 security/collector tests, Ruff and Mypy passed.
- Live preflight remains blocked while SFTP is intentionally unmounted; no production cursor/data mutation occurred.
- Reviewed and pushed as `c3f42e9baa52e9aae23a5399d022067828067c4b` on `feature/final-live-integration`; no merge or production event was performed.

## Wazuh SFTP source and UAT continuation — 2026-12-23

- Fixed the known Wazuh alert bind-mount ordering cycle with a guarded, backed-up helper. The corrected unit is verified but intentionally disabled and inactive pending a safe production cursor baseline.
- Added current Manager-side FIM source evidence and a read-only production database checkpoint; no historical alerts were ingested.
- Recorded current-source Admin and keyboard smoke evidence from the isolated `cyberlab_test` UAT environment. No milestone was owner-accepted.

## Owner VM listing and Wazuh heartbeat revalidated — 2026-12-23 16:06 UTC

- Corroborated the owner-reported running `dedicated Wazuh VM` VM with exact provider inventory and pinned SSH.
- Reconfirmed Manager 4.14.11 and Windows Agent `active` via the CA-verified API; SFTP metadata still shows no alert file/event.
- Kept Collector disabled and recorded no database, firewall, network or VM restart action.

## Wazuh guest and Agent live recheck — 2026-12-23 16:00 UTC

- Confirmed the exact dedicated guest is running, pinned SSH succeeds, Wazuh Manager 4.14.11 is active, and the Windows Agent is active via the CA-verified read-only API.
- Confirmed metadata-only SFTP sees no `alerts.json`; no event was generated and production Collector/database remain untouched.
- Recorded host-only vs NAT port probes, NAT default route and the unresolved interactive-sudo UFW verification. No RAM measurement was made per owner instruction.

## Wazuh guest state and integration recheck — 2026-12-23 15:53 UTC

- Recorded the latest owner Agent wrapper result and corrected current status: the Agent last reported connected, but its Manager guest is now stopped and no fresh heartbeat can be verified.
- Verified production and isolated UAT services return HTTP 200 on loopback with background workers/production Collector disabled. No database or alert data was written.
- Documented that the approved Wazuh VM start requires an elevated PowerShell because `VMAuthdService` is stopped; the non-elevated attempt made no VM changes. Owner instructed skipping RAM measurement.
- Read-only Browser UAT check found Chrome on a non-CyberLab page; no UI action was sent. No Playwright/Cypress E2E harness is declared; previous PASS evidence and the Narrator NOT RUN status remain unchanged.

## Wazuh endpoint verification — 2026-12-23 09:54 UTC

- Confirmed the owner-run Windows Wazuh Agent 4.14.11-1 is Running and connected; an independent read-only Manager API query reports the endpoint active.
- Kept the Agent scope restricted to the approved FIM directory and kept the other collection/security modules disabled. No FIM event or production database write was made.
- Recorded the remaining production event, browser, live VM lifecycle and owner-acceptance gates; production Collector remains disabled pending approval.

## Live integration evidence refresh — 2026-12-23 10:44 UTC

- Confirmed the Windows Wazuh Agent 4.14.11-1 is Running/connected through the owner wrapper and independently through the CA-verified read-only Manager API. The approved FIM-only scope remains intact; no event or MSI reinstall occurred.
- Re-ran focused Wazuh parser, deployment helper and PowerShell Agent config/diagnostic regressions; all passed.
- Recorded 2.89 GiB available host RAM and retained the no-new-VM gate. Production Collector, genuine event, Narrator, VM lifecycle and owner acceptance remain open.

## Loopback and alert-source check — 2026-12-23 10:47 UTC

- Rechecked loopback UI/API health for production and UAT (HTTP 200) and production OpenAPI (78 paths).
- Confirmed the host-key-pinned SFTP source remains empty at 0 bytes; no alert payload or production record was ingested.

## Production database privilege verification — 2026-12-23 10:53 UTC

- Confirmed with guarded read-only transactions that `cyberlab` remains at revision `20261221_03`, with no security policy or local-manager checkpoint.
- Confirmed the runtime role cannot read Alembic metadata; used the separate migration role for schema verification and made no privilege change.

## Wazuh gateway live ACL verification — 2026-12-23 10:55 UTC

- Verified the CA-protected live gateway denies an agent-key route (403) and refuses POST on the read-only agent route (405); no credential or response payload was exposed.

## Live integration checkpoint — 2026-12-23 06:34 UTC

- Updated the M00–M14 gap register and progress evidence to reflect the current stopped Windows Agent and Wazuh guest states, VMware Authorization Service crash evidence, isolated UAT health, and the owner-provided Agent ACL result.
- The ACL check did not resolve the native Wazuh `(1226)` error. The next required endpoint check is a sanitized read-only diagnostic from elevated PowerShell; no service start, VM operation, production event, or Git publication is recorded as complete.

## Live integration continuation — 2026-12-23 08:37 UTC

- Fixed the Windows Agent configuration writer to omit the XML declaration rejected by the Wazuh 4.14.11 native parser; config and diagnostic regression tests pass. The installed Agent is still stopped until the owner applies the fix from elevated PowerShell.
- Reverified Manager and gateway service activity, host-only port reachability, guest NAT limitation, low host RAM, and the isolated `cyberlab_test` UAT target. No production data, VM lifecycle state, Git index or remote history changed.

## Agent state recheck — 2026-12-23 08:42 UTC

- The owner-run wrapper safely refused in-place recovery while `WazuhSvc` was Running. Read-only checks found a state file, but the Manager API still lists only built-in agent `000`; no Windows Agent heartbeat is proven. The next step is a read-only elevated diagnostic, not another wrapper retry.
- Updated Wazuh release evidence: 4.14.12 is now listed after deployed 4.14.11-1. The selected 4.14.11 installation is unchanged; no patch upgrade occurred.

## UAT target/browser refresh — 2026-12-23 06:43 UTC

- Verified the live UAT process launch guard and directly queried the isolated DB target read-only: `cyberlab_test`, expected schema and runtime role; UI/API return 200, workers are disabled.
- Recorded the Chrome profile chooser and exact `failed to activate captured window` result on Guest-mode input and one retry after re-observation. No login, form submission or database write occurred.

## Wazuh guest preflight refresh — 2026-12-23 06:45 UTC

- Re-ran the exact-VM guarded preflight without action. It passed with stable 6.85/6.85/6.87 GiB RAM, confirmed zero running VMware guests and left the stopped auth service unchanged. The approved normal helper still requires Administrator elevation.

## Wazuh Manager-only deployment readiness — 2026-12-22 02:25 UTC

- **PASS — local preflight:** the signed Wazuh Manager 4.14.11-1 amd64 package digest, pinned Ubuntu host key, local SSH tools, guest setup scripts and host-only adapter matched the reviewed deployment profile. A pinned key-only SSH attempt was rejected; no authenticated session or guest mutation occurred.
- **PASS — local tests:** 17 isolated deployment/security tests passed, including a regression for staging cleanup across package-install success/failure. PowerShell parser, Bash syntax and Python compile checks passed. Read-only inspection of the verified DEB postinst confirmed its service group is wazuh; the guest bootstrap now uses that actual package identity.
- Closed an unnecessary exposure before deployment: initial guest firewall rules now allow only host VMnet1 traffic to SSH/22 and the read-only API gateway/55000. Agent listener/enrollment traffic is not opened until a separate endpoint is selected and verified. Staging files are removed only from the validated task-generated temporary directory.
- Wazuh 4.14.11 RBAC maps agent-key export to the broad agent:read action. The prepared design confines the Wazuh API to guest loopback and places a TLS gateway on host-only 55000; route policy allows only authentication, manager info and bounded agent-list reads. Agent-key, configuration, write and unrecognized API routes are denied. This is code/test evidence only; the guest gateway is not installed.
- **BLOCKED — interactive guest credentials:** Manager package installation, service startup, live API negative tests, restricted SFTP, Collector configuration, Agent choice/enrollment and genuine FIM evidence have not run. The owner must enter Ubuntu account/sudo credentials in the PowerShell prompts when available; no password was placed in source or logs.
- Host snapshot: 2.28/15.19 GiB free RAM, average CPU load 27%, D: 115.3 GiB free; only the dedicated dedicated Wazuh VM VM is running. The owner waived the earlier headroom delay. No other VM, database, process or host network was changed.

## M08 agent placement finding — 2026-12-21 16:08 UTC

- Wazuh 4.14.11 Manager and Agent DEBs are mutually conflicting; Agent must be installed on a separate supported target. The current Manager guest stays Manager-only. No suitable agent target has been selected; inventory names alone are insufficient proof. Keep Metasploitable2 excluded.
- Future Agent connection requires an approved, verified host-only path and minimum listener/enrollment exposure to the chosen endpoint. No guest firewall, listener, agent, service, VM or database was changed.
- Installer remains at guest profile handoff. Package-manager dependency resolution and runtime smoke remain NOT RUN.
## Resource gate update — 2026-12-21 16:06 UTC

- Ubuntu Server installer vẫn chờ owner ở Profile configuration. RAM host ổn định 2.14/2.14/2.14 GiB (mẫu tức thời 2.27 GiB), trên 2 GiB floor nhưng chưa đủ dư địa cho build/install nặng. D: còn 116.39 GiB; VMware `vmem` 4 GiB, VMDK mới khoảng 0.01 GiB.
- Hoãn Manager/Agent deployment và các workload nặng đến khi có thêm RAM/guest facts. Chỉ VM `dedicated Wazuh VM` đang chạy; không dừng tiến trình owner.

## Ubuntu Server first boot — 2026-12-21 16:20 UTC

- Xác minh owner-visible console: guest đã boot Ubuntu Server 24.04.5 LTS x86_64 tới logged-in shell. Không có desktop GUI theo cấu hình Server; CyberLab là giao diện quản lý.
- Read-only host checks xác nhận VMnet8 NAT + VMnet1, không bridged, TCP/22 reachable từ host. ED25519 host key do WSL OpenSSH đọc được khớp public key cloud-init hiển thị trong guest console và đã pin vào file local ngoài repo; chưa tạo client key/đăng nhập SSH hay thay đổi firewall.
- Wazuh 4.14.11 chưa cài. Host RAM còn khoảng 2.71 GiB; hoãn cài đặt. Guest console báo root filesystem 27.86 GB so với virtual disk 60 GiB; cần xác minh exact free space trước Manager first start.
### Khắc phục PCIe và boot Ubuntu cho VM Wazuh — 2026-12-21 16:04 UTC

- Sửa PCIe root-port/adapter slots trong VMX riêng `dedicated Wazuh VM`. VMware boot thành công ISO Ubuntu Server 24.04.5; settings/runtime log xác nhận 4096 MiB, 2 vCPU, NAT + VMnet1. Không thay đổi VM khác/mạng host.
- RAM ổn định trước start 4.07/4.06/4.05 GiB; sau start 4.84/4.82/4.67 GiB. Installer đang chờ owner nhập local credentials và xác nhận ổ ảo mới; chưa ghi OS hoặc cài Wazuh.
- Wazuh Agent 4.14.11 embedded DEB signature và signed member hashes/sizes PASS; package chưa cài.
- Wazuh live service, SSH pinning, Collector, genuine event, DB writes và owner acceptance vẫn NOT RUN/BLOCKED. Không Git write, merge hoặc M15.
# Changelog

### Wazuh Manager live recovery — 2026-12-23 08:20 UTC

- Recorded the owner-started dedicated Manager VM and read-only verification of Wazuh 4.14.11-1, active Manager/API gateway, guest capacity, and host-only port reachability. No production data, firewall, Agent service, or Git history was changed in this check.

### Windows Agent XML parser fix — 2026-12-23 08:28 UTC

- Fixed the approved Windows Agent configuration writer to omit an XML declaration rejected by Wazuh's legacy reader. Added a regression for rewriting a declared input file and changed the elevated diagnostic from a brittle fixed hash to validation of the approved config scope. Live application and heartbeat verification are still pending; no package reinstall or FIM event was performed.

### Wazuh integration continuation — 2026-12-21 16:45 UTC

- Recorded the owner direction to continue without waiting for a higher host free-RAM sample. The dedicated Ubuntu Server 24.04.5 guest remains the Manager target; its exact disk/network facts are still pending.
- Rechecked Manager 4.14.11 package metadata and install scripts. There is no explicit fresh-install service start in its maintainer scripts; defaults enable Indexer/vulnerability and broad agent/enrollment listeners, so the planned install must configure and verify these before first service start.
- Selected the Windows 11 Pro host as the separate Agent endpoint. Downloaded the official Wazuh Agent 4.14.11-1 MSI outside the repository; Authenticode signature is valid and SHA-512 recorded. No service, firewall, database or VM change occurred.

### Chuẩn bị VM Wazuh riêng — 2026-12-21 15:35 UTC

- Chuẩn bị VM `dedicated Wazuh VM` ngoài repository theo Ubuntu Server 24.04.5, 2 vCPU/4 GiB RAM, growable VMDK 60 GB trên D:, NAT + host-only, không bridge. Không khởi động vì host RAM chưa đạt ngưỡng ổn định 6 GiB.
- Xác minh chữ ký/checksum ISO Ubuntu, fingerprint và chữ ký Wazuh APT metadata, digest và embedded DEB signature/member hashes của `wazuh-manager=4.14.11-1` (**PASS**). Không cài package, không sửa production DB, VM khác hoặc Git history.
- Ghi kế hoạch Manager-only không Indexer/Filebeat/Dashboard; runtime smoke, guest install, >=20 GiB trước first Manager start, API/SFTP hardening và Collector integration vẫn **BLOCKED**. Xem `docs/reports/m07-m10/M07-WAZUH-DEDICATED-VM.md`.

### VMware console / verifier check — 2026-12-21 13:53 UTC

- Read-only desktop capture confirms the owner-opened VMware window is present but shows no terminal or guest OS/resource facts. No input or authentication was sent.
- No GPG verifier exists in PATH/checked standard locations or the project venv. No software was installed; Wazuh package signature remains NOT RUN (published SHA-512 matches remain PASS).

### Runtime and production recheck — 2026-12-21 13:45 UTC

- Reverified PostgreSQL service and production Alembic head with a read-only command: `cyberlab` is at `20261221_03` (**PASS**); no migration or row write occurred.
- UI/API pairs 5173/8000 and 5174/8011 return HTTP 200. Production OpenAPI has 78 paths; the older UAT backend has 66. All four listeners bind only to `127.0.0.1`; existing processes were left running.
- Host has 3.78 GiB free RAM. Guest-side Ubuntu facts and SSH host identity remain unverified. No Wazuh/SSH install, VM/network/service/database mutation, or Git write occurred.
- Final Git hygiene check: branch/HEAD remain `feature/final-live-integration` / `bcc9ca135613831267b81edbfb3e8b52105a03aa`, 19 modified paths and zero staged; diff checks PASS, secret-pattern scan 0 matches. Host policy rejected cleanup of the two exact temporary Wazuh DEBs before execution; they remain outside the repo and no alternate deletion path was used.

### Wazuh trust and package review — 2026-12-21 13:34 UTC

- Reviewed Collector source, Wazuh 4.14 API exposure defaults and DEB metadata. The API must bind to the verified host-only address with matching CA/SAN, and the package's embedded `_gpgbuilder` signature remains unverified despite SHA-512 PASS. Added an explicit least-privilege API/SFTP transport plan; no live service or package was changed.

### Guest reachability — 2026-12-21 13:37 UTC

- Read-only host probes found TCP/22 and 55000 closed. The ignored local backend env file has no Wazuh settings; source default keeps Collector disabled, while process-level override remains unverified. No guest, database, network, service or Git mutation occurred.

### Ubuntu guest resource recheck — 2026-12-21 13:25 UTC

- Verified read-only that the owner-opened VMware guest `Ubuntu 64-bit` is configured with 2 vCPU, 4 GiB, NAT and VMnet1. Host has 3.87 GiB free RAM, 21.67 GiB free on C: and 123.61 GiB free on D:. Local VMX path was omitted from shared documentation. No guest power, network, package, application database or Git state changed; guest-side facts remain pending.

### Git checkpoint audit — 2026-12-21 13:22 UTC

- Rechecked branch ancestry and working tree: local HEAD equals origin feature branch, 19 modified paths, none staged, diff hygiene and secret-pattern scan pass. No Git write performed because the current set is outside the prior reviewed bundle.

### Production schema verification — 2026-12-21 13:18 UTC

- Read-only Alembic `--verify-head` confirmed `cyberlab` is at `20261221_03`; no migration or data write was run.

### Wazuh package integrity check — 2026-12-21 13:14 UTC

- Downloaded only to `%TEMP%` and verified SHA-512 against official sidecars for Ubuntu amd64 Wazuh Manager/Agent 4.14.11 packages (642,427,378 and 13,673,850 bytes). Manager transfer resumed after an HTTP reset. No installation or execution occurred.
- GPG signature verification remains NOT RUN because `gpg`/`gpgv` are unavailable and no system verifier was installed. Temporary public package files remain outside the repo; cleanup was rejected by host policy.

### Production loopback smoke — 2026-12-21 13:07 UTC

- Verified current UI, Health API and OpenAPI respond 200 on loopback; the API surface contains 78 paths and ports 5173/8000 listen only on `127.0.0.1`. No database or configuration writes were made.

### Guest host reachability recheck — 2026-12-21 13:05 UTC

- Read-only host checks after the owner opened Ubuntu: VMware reports one running guest and provides a guest address, withheld from logs. TCP/22 and TCP/55000 remain closed; 3.95 GiB host RAM is free.
- No guest authentication, command execution, service/network/VM/database mutation or Git write occurred. Guest facts still require the owner-run read-only console block.

### Wazuh package provenance and UAT regression — 2026-12-21 13:06 UTC

- Confirmed the official Wazuh 4.14.11 Ubuntu amd64 Manager and Agent DEB identifiers and their SHA-512 sidecars. No package was downloaded, so cryptographic verification remains NOT RUN pending guest OS/resource evidence.
- Re-ran frontend regression after the current login-race fix: 61 tests, typecheck, ESLint and production build (1,619 modules) all passed. The build began with 4.11 GiB host RAM free.
- No Wazuh/SSH install, guest/network/firewall/VM operation, production data write, or Git stage/commit/push occurred.

Project changes are recorded by milestone. Entries describe committed or locally prepared work only; they do not imply a milestone has been accepted.

## Unreleased

### Wazuh 4.14 sizing and guest refresh — 2026-12-21 12:41 UTC

- Reconciled the low-resource candidate against the official 4.14 Server, Quickstart, package, Indexer connector and alert-management guides. Manager-only 4.14 has a 2 GiB/2 CPU minimum (4 GiB/8 CPU recommended); it needs 20 GB free on `/var/ossec` before first start. The all-in-one recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB.
- Guest metadata (4 GiB/2 vCPU) meets only the Manager-only minimum. The OS and guest free storage/RAM are still unverified; Wazuh 4.14 package hash/signature checks remain NOT RUN. No package, Wazuh service, SSH, firewall, network, database, or real alert was changed.
- Read-only host snapshot: 4.01 GiB free RAM, one VMware guest running under owner control, zero VirtualBox VMs. Desktop automation failed to activate the VMware window twice and sent no guest input. M07–M14 live acceptance remains pending.
- Branch remains at baseline `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 12 modified files, zero staged. `git diff --check` PASS and a custom high-confidence secret scan found zero matches. No commit or push.
- 12:51 UTC follow-up: VMware Tools provided a guest address privately; host TCP/22 and TCP/55000 checks were closed. No login, guest config, firewall, network or service changes occurred.

### Final live integration continuation — 2026-12-21 12:27 UTC

- Fixed a frontend authentication race where an older session check could overwrite a successful login. Session probes now avoid emitting a global expiry event for their own stale `401`; generation checks prevent stale login/session completions from changing current auth state.
- Current-source browser UAT confirmed Admin lands on Dashboard after sign in. Frontend tests: 61/61 PASS; lint, full JSX/JavaScript typecheck, and production build PASS.
- Stopped only task-owned isolated UAT processes after verification. No production database, production process, guest power state, network, Wazuh service, or Git history was changed.
- Wazuh installation, SSH enablement, real event generation, and M07–M14 acceptance remain pending guest facts and scoped approval.

### Live integration refresh — 2026-12-21 11:39 UTC

- Xác minh production `cyberlab` ở Alembic `20261221_03`, 39 bảng cơ sở; bảy relation M04–M14 hiện diện. Có 31 dòng host metrics; sáu bảng inventory mới rỗng, không có fixture/UAT copy.
- API/UI production trả HTTP 200; OpenAPI có 78 path. API UAT 8011 vẫn là source cũ 66 path nên current-source Browser UAT chưa được xác nhận.
- Ubuntu guest đang chạy nhưng console khóa PIN; host RAM trống 3.76 GiB, guest TCP/22 đóng. Wazuh chưa cài, không đổi mạng/VM hay tạo alert. 4.14.11 vẫn là candidate; 5.0 không khớp contract no-Indexer.
- Ghi bằng chứng và trạng thái hiện tại vào live results, gap register và OWNER-UAT; owner acceptance vẫn pending. Không có Git commit/push trong lần cập nhật này.

### Final integration read-only checkpoint — 2026-12-21 08:05 UTC

- Production `cyberlab` was verified in a PostgreSQL read-only transaction and remains at `20261219_02`; the source head is `20261221_03`. Exact table counts and privilege facts are in ignored local evidence; no row payload was read and no migration ran.
- PostgreSQL 18.7 is running on loopback. The runtime role remains non-superuser without schema CREATE or audit UPDATE/DELETE. Runtime API processes still use old source. Host RAM is 4.31/15.19 GiB, below the 6 GiB guest-start gate.
- Đã tạo custom-format backup production trong thư mục riêng `%LOCALAPPDATA%\CyberLab\backups` có ACL giới hạn current account/SYSTEM/Administrators. Dump 128,583 bytes; SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`; `pg_restore --list` 320 entries và data-only stream-to-NUL PASS. Không overwrite backup cũ, không restore và không migrate. `logs\backups` không dùng vì quyền BUILTIN Users rộng.
- Working tree: 93 candidate paths (70 tracked, 23 untracked), 0 staged. `git diff --check` and high-confidence secret scan PASS. The previous 17-file/2-commit/push approval is complete and does not cover this diff.
- Ghi nhận trong recovery log lỗi wrapper backup đầu tiên: SQLAlchemy connect hook đã mở transaction trước `SET TRANSACTION`; đổi sang Psycopg trực tiếp với exported read-only snapshot và backup đạt kiểm tra. Database không bị thay đổi.

### Wazuh compatibility and host preflight — 2026-12-20 22:11 UTC

- Làm mới đánh giá bằng tài liệu Wazuh chính thức: 4.14.11 là candidate cho contract collector 4.x; Wazuh 5.0 yêu cầu Indexer credentials/certificates và không tương thích drop-in. Hướng dẫn 4.14 chưa xác nhận topology bỏ cả Filebeat lẫn Indexer.
- Đo lại host chỉ đọc: 5.62 GiB RAM trống, CPU trung bình 5.8%, D: còn 127.62 GiB, không VM nào chạy và không có Wazuh service. Guest-start gate 6 GiB chưa đạt; không thay đổi VM/service/network.
- Package/signature chưa xác minh; không cài Wazuh. Git vẫn local, 91 candidate paths/0 staged; chưa commit hoặc push do phê duyệt cũ nêu tập/branch khác.

### Runtime and database read-only recheck — 2026-12-20 22:30 UTC

- Xác minh `cyberlab` vẫn ở `20261219_02`, thiếu các bảng/cột của local head `20261221_03`; không chạy migration. OpenAPI 8000/8011 vẫn dùng route set cũ (66 routes), không restart service.
- Host chỉ còn 5.43 GiB RAM trống; không bật guest. Chrome Computer Use activation lỗi sau một lần retry theo hướng dẫn; không phát sinh browser input hay UAT write.

### Sequential regression and isolated migration recheck — 2026-12-20 22:39 UTC

- Full backend suite PASS: 167 tests + 13 subtests, exit 0; isolated frontend suite 60/60, strict typecheck, lint và production build (1,619 modules) PASS. Ruff và MyPy 94 files PASS; còn một Starlette/httpx deprecation warning.
- Alembic `--target test` PASS tới `20261221_03` trong schema dùng một lần trên `cyberlab_test`, schema được cleanup tự động. Không chạy migration trên `cyberlab`.
- Compileall mặc định bị Windows WinError 5 khi thay `.pyc` hiện có; compileall với `pycache_prefix=.cache\python-bytecode` PASS. Không đổi ACL.
- Git vẫn 91 candidate paths/0 staged. Phê duyệt 17 paths chưa bao phủ working tree hiện tại; chưa stage/commit/push.
- Ancestry recheck: tree `HEAD` khớp `origin/feature/m07-wazuh`; 17 path delta từ `2b0de015` đã có trên remote. Push trực tiếp HEAD chỉ đưa 5 merge commits từ main, nên sẽ không dùng. Hai commit source/docs có thể dựa trực tiếp trên local M07 branch nếu 91-path scope được duyệt.

### Runtime and origin read-only recheck — 2026-12-20 22:56 UTC

- GET UI/health returned 200; the UAT origin `127.0.0.1:5174` passed an OPTIONS preflight to 8011. This did not submit credentials or retest login. OpenAPI on both backends is still the old 66-path set; source/runtime parity remains FAIL.
- VMware and VirtualBox report no running guests; PostgreSQL 18 is Running, Wazuh Windows service absent. RAM was 5.91 GiB free, still below the 6 GiB guest-start gate. No service, VM, database or network state was changed.

### Final integration gap closure — 2026-12-20

- Completed software implementations for asset groups/tags and composite VM restart. The restart workflow requires fresh provider state, graceful shutdown, positive stopped confirmation and final running verification; unknown/timeout does not auto-start or replay. Asset linking is not required for a permitted restart. Changes are tested only in isolated PostgreSQL test schemas.
- Added migration `20261221_03` after `20261221_01` and `20261221_02`; current Alembic graph has one head. Production remains at `20261219_02`; no new migration or application data was written to `cyberlab`.
- Final source checks: backend 167 passed + 13 subtests, frontend 60/60, strict full-source typecheck, ESLint, build (1,619 modules), Ruff, MyPy (94 files), compileall, Alembic graph/drift, diff check and custom secret scan all PASS. One Starlette/httpx deprecation warning remains.
- Read-only runtime refresh confirmed the old backend processes do not expose current working-tree routes. Host RAM is below the 6 GiB guest-start threshold; no VM was running and no Wazuh service was installed. No live Wazuh/alert acceptance is claimed.
- No Git history, production DB, VM power state or network was changed. The previous Git approval (17 paths, 2 commits, push to `feature/m07-wazuh`) does not cover the current 91-path working tree on `feature/final-live-integration`.

### Current-source integration review — 2026-12-20

- Isolated Browser UAT verified Admin network/interface/IP create, update, cancel-delete and audit persistence in a temporary `cyberlab_test` schema; schema and only the temporary 5175/8012 services were cleaned up.
- Added Audit UI filters and action labels for network, network interface and IP address records after the browser review found those entity types missing from the filter list.
- Frontend 57/57 tests, lint, strict typecheck and production build passed after the UI fix. No production migration, production data write, VM operation or Git history change occurred.
- Prepared local current-source RC r6 with 408 source files, internal SHA-256 manifest, 410 verified archive entries and external checksum sidecar; not deployed or published.
- Continued isolated browser authorization UAT for Analyst: Users/Roles are absent from navigation, direct `/users` is denied, and Reports/Profile render. Operator/Viewer current-source checks remain NOT RUN. Dropped the exact task-created schema in `cyberlab_test`; confirmed the temporary 5175/8012 listeners stopped while retaining pre-existing 5174/8011 sessions. Current host sample is 5.47 GiB free RAM, below the 6 GiB guest-start gate.
- A later current-source role-UAT attempt recreated only a disposable schema at Alembic head `20261221_02` and started loopback-only 5175/8012; health returned 200. Windows was locked, so Chrome could not enter Guest mode and no role login was attempted. Stopped those two processes and dropped the exact schema after the database/loopback/owner/revision guard passed. Operator/Viewer UAT remains NOT RUN until the desktop is unlocked; production data and Git history were untouched.
- Verified Wazuh 4.14.11 component-level install guidance: Manager package can be selected separately; Filebeat forwards to Indexer, Indexer integration can be skipped for unused vulnerability detection and the Manager connector can be disabled. The published quickstart sizing is all-in-one only; Manager-only capacity is not established.
- Tightened the Wazuh deployment evidence because the official 4.14 guide defines Wazuh Server as Manager plus Filebeat; omitting Filebeat remains unverified. APT amd64 repository metadata reports 4.14.11-1 size 642,427,378 bytes; GPG signature and package hash verification are NOT RUN because no verifier is available. Host snapshot at 21:07:24 UTC: 5.79 GiB free, below the 6 GiB guest-start gate; no VM/package/network operation occurred.
- Read-only host refresh at 21:15:41 UTC: 5.68 GiB RAM free, CPU mean 14% across three samples, 127.63 GiB free on D:, VMware and VirtualBox running lists both empty, and no Wazuh Windows service. Guest start remains below the 6 GiB gate. Git still has 71 unstaged candidates on `feature/final-live-integration`; the prior 17-file authorization does not match this branch/scope. Gpg4win was inspected in Winget metadata only and was not installed; Wazuh APT signature verification remains NOT RUN.

### M06 network inventory gap closure — local working tree

- Thêm migration PostgreSQL additive `20261221_02` cho `networks`, `network_interfaces`, `ip_addresses` với `CIDR`, `INET`, unique/FK/index constraints, quyền runtime table-scoped và `networks:manage` riêng cho Admin/Operator.
- Thêm backend REST CRUD, validation canonical CIDR/gateway/subnet, conflict guards và sanitized audit; nối Lab Networks UI với PostgreSQL API cho network/interface/IP inventory, giữ topology tĩnh tách biệt.
- PostgreSQL test schema `cyberlab_test`: 4/4 network integration cases PASS. Frontend: 57/57, strict typecheck PASS; full suite/build verification is tracked separately. Không migrate `cyberlab`, không đổi network/VM thật, không stage/commit/push.

### Final integration gap closure — 2026-12-20 UTC

- Thống nhất Dashboard/security aggregates với dữ liệu `security_alerts` và `incidents` đã lưu; giữ server-side permission filtering.
- Bổ sung Admin password reset với Argon2id, revoke sessions và audit redaction; bổ sung VM unregister bằng archive CyberLab-only, từ chối khi có lifecycle job active/uncertain.
- Bổ sung historical host metrics (append-only table, bounded API/query, opt-in sampler mặc định disabled) qua migration mới `20261221_01`. Migration chỉ được kiểm tra trong isolated test schemas; production vẫn `20261219_02`.
- Backend 159 passed + 13 subtests và frontend 54 tests cùng typecheck/lint/build/tooling checks đã PASS. Đây là local software evidence, không phải live acceptance.
- Bổ sung network inventory gap closure: test backend hiện 163 passed + 13 subtests; frontend 57/57, lint, strict typecheck, Vite build (1,618 modules), Ruff, MyPy 74 files, compileall và Alembic graph đều PASS. Production đang ở `20261219_02`; hai migration mới vẫn chưa áp dụng.
- Tạo gap register, live integration results, final acceptance report và resume checkpoint. M07–M14 chưa owner-accepted; không có Wazuh install, genuine alert, production migration, VM operation, Git publication hoặc M15.

### Historical live environment synchronization — 2026-12-21 local (superseded)

Snapshot này đã được supersede bởi phần “Final integration gap closure” ở trên. Chỉ giữ làm lịch sử của release candidate r14; không dùng để khẳng định source/runtime parity hiện tại.

- Verified release candidate r14 archive SHA-256 and all 386 manifest entries against the archive; current application source matches the candidate. `cyberlab` remains at Alembic head `20261219_02`, and `alembic check` found no schema changes. No production migration or fixture import was needed.
- Started the production backend/UI on loopback ports 8000/5173; UI, Swagger, OpenAPI and Health returned HTTP 200, and protected Users API returned 401 without a session. UAT remains isolated on 8011/5174 against `cyberlab_test`.
- Aligned the local project venv from Paramiko 4.0.0 to 5.1.0, matching the approved constraint and RC resolution. `pip check` and 28 Wazuh parser regression tests passed. Wazuh deployment remains blocked pending host RAM headroom and verified Ubuntu guest/SSH identity; no VM or Wazuh service was started.

### Final integration QA — 2026-12-20

- Fixed the Paramiko dependency range after the clean release-candidate audit found an advisory affecting releases through 4.0.0: `backend/requirements.txt` now allows `>=5.0,<6.0`. A clean Python 3.14 install resolved Paramiko 5.1.0; `pip-audit --strict` found no known vulnerabilities. Release candidate r14 passed backend/frontend regression, typecheck, lint, build and archive integrity checks. Full evidence and remaining live/UAT gates are in `docs/reports/final-integration/OVERNIGHT-QA-REPORT.md`; no Git history or production data was changed.

### M11–M14 blocker resolution — 2026-12-19

- Continued isolated Browser UAT in Incognito against a disposable `cyberlab_test` schema. Fixed the Simulation page VM inventory URL from `/api/v1/vms` (404) to `/api/v1/inventory/vms` (200); scenario loading now succeeds with the parallel inventory/session requests. Verified all four roles and sampled RBAC, role matrix, CSV download, notification empty state, session persistence, confirmation cancellation, metadata-only simulation create/start/finish with `unknown` evidence, Admin last-account protection and required-field validation. No production DB write, alert/incident, or VM power operation occurred. Workspace frontend: 51/51 tests, lint, typecheck and production build PASS. Exact 390 px, full keyboard, duplicate-submit, screen-reader speech and owner acceptance remain pending.
- Completed M11 notification persistence/API/WebSocket/reconnect and M12 security/simulation/report software slices. Added a bounded CSV API, role-gated pages, manual-only simulation metadata, and M12 UI coverage matrix; no VM command or synthetic live alert was added.
- Applied additive Alembic revisions `20261219_01` and `20261219_02` to `cyberlab` from `20261218_03` after the owner instructed autonomous blocker resolution and a custom-format backup was verified (280 archive entries; SHA-256 recorded in the local acceptance report). Counts across the 27 existing tables remained unchanged; one fixed manual-review scenario catalog row was added. No SQLite import or alert/incident/notification/simulation evidence was created.
- Fixed five Mypy issues in notification DML typing and PostgreSQL regression test narrowing; fixed `npm ci` EPERM by stopping only the tracked CyberLab servers that held Vite/esbuild files, then reinstalling 180 lockfile packages in the workspace. Lockfile was unchanged.
- Reconciled the audit UI/API contract and completed M12-004: read-only exact actor, action, entity, result and inclusive timezone-aware `from`/`to` filters are wired through PostgreSQL and the React page; no migration or live DB write. Added an RBAC-protected safe alert-detail endpoint/dialog, exact alert-ID filter for incident navigation, and actor/UTC incident timeline display. Backend workspace and extracted candidate r2: 153 passed + 13 subtests each; frontend workspace and r2: 48 tests, full typecheck/lint and 1,616-module build pass. Candidate `npm audit` found 0 vulnerabilities; clean `npm ci` added 180 packages. Full Mypy over app/tests/migrations passes (103 files); Ruff passes. R3 and final r4 report-complete archives were hash/path checked; final r4 backend/frontend sources match candidate r2.
- Fixed the notification destination gap: toast/history links retain exact alert/incident IDs, internal navigation preserves the query string, and incident links load the authorized exact record while viewer access remains summary-only. Added bounded `incident_id` filtering (1..2,147,483,647) and PostgreSQL RBAC/validation regression coverage. Targeted result: 1 PostgreSQL integration test PASS; frontend 50/50, typecheck and lint PASS. Completed M14-006 scoped decision/date fields without recording any pending owner decision as approval; ticket assertion now PASS. Current aggregate: 29 VERIFIED / 4 IMPLEMENTED / 4 BLOCKED; 97 PASS / 15 BLOCKED / 0 FAIL / 0 NOT RUN.
- Clean-extracted r5 passed lockfile install, frontend 50/50, typecheck, lint, 1,617-module build, audit (0 vulnerabilities), and backend 153 tests + 13 subtests on loopback `cyberlab_test`. Candidate r6 includes the final test-URL fixture cleanup and passed the full PostgreSQL suite. Earlier report-complete r7 passed independent manifest, exclusion, hash and tested-source checks; final report-complete r12 supersedes it with runtime refresh, UTC timeline, role-boundary, and corrected checkpoint evidence. Artifacts are local/ignored; no Git publication occurred.
- Built and verified a local M11–M14 release candidate with an internal per-file SHA-256 manifest and external archive hash sidecar; clean extraction passed frontend and backend verification and a temporary loopback preview. It is not published or deployed.
- Restarted the tracked local app after migration/dependency repair: UI, API and Health returned HTTP 200 and OpenAPI exposes M11/M12 routes. PostgreSQL listens only on loopback; no Wazuh Windows service or running VMware/VirtualBox VM was found. No VM power command was issued.
- Final local integration smoke detected an old API process missing the exact incident filter. After verifying tracked PID identities, zero active UI/API connections and a read-only queue with no queued/running VM jobs, restarted only the tracked CyberLab services. Health/OpenAPI/UI and loopback binding then passed; the existing succeeded/uncertain job counts did not change. No VM provider command, migration or live application row change occurred.
- Fixed the simulation timeline display: UTC is explicit for session, event and link timestamps; manual match method/reason are visible; Unknown stays Unknown and source/target labels do not imply an attack path. Full frontend regression passed 51/51, typecheck, lint and 1,618-module build.
- M11–M14 ticket status: 29 VERIFIED, 4 IMPLEMENTED, 4 BLOCKED; direct reconciliation of the 112 ticket assertions gives 97 PASS, 15 BLOCKED, 0 FAIL and 0 NOT RUN. Owner acceptance remains PENDING. Browser visual/accessibility and screen-reader acceptance, genuine Wazuh alert-to-toast workflow, M07–M10 live prerequisites, and Git publication are not claimed complete. No stage/commit/push, merge, tag or M15 work occurred. See `docs/reports/m11-m14/HANDOVER.md`.

### M07–M10 blocker recovery — 2026-12-19

- Applied additive Alembic revisions `20261218_02` and `20261218_03` to `cyberlab` after a fresh custom-format backup was validated. Existing application table counts were preserved; the 10 new M07–M10 tables are empty. Runtime role ownership, inherited privileges, DDL access and table-scoped grants were rechecked. No SQLite import or security event was written.
- Re-ran test-database migration, application migration idempotency/head verification, and the full backend PostgreSQL suite (144 passed + 13 subtests); frontend clean `npm ci`, strict JS/JSX typecheck, lint, 38 tests and production build passed in an isolated copy. See TV-45–TV-49.
- Started the local backend and frontend. Health, UI and Swagger returned HTTP 200; unauthenticated protected security routes returned 401. Wazuh Manager, agent enrollment and genuine alert evidence remain blocked by missing guest login/source access; no alert was fabricated. M03–M06 remain accepted; M11 has not started.

### Cross-milestone verification follow-up — 2026-12-18

- Rà soát lại trạng thái M00–M10. M02 clean-environment tooling gap được xác minh bổ sung: cài sạch backend dependencies vào venv Python 3.14.3 dùng một lần; pip check, Ruff, Mypy (56 files), external-cache compileall và toàn bộ PostgreSQL tests (144 passed + 13 subtests) PASS. Frontend clean npm ci, strict JS/JSX typecheck, lint, 38 tests và production build PASS. Không thay lockfile hoặc venv dự án.
- Theo phê duyệt read-only giới hạn, start/soft-stop VMware Ubuntu 64-bit một lần; VMware Tools và DHCP lease có mặt, console đến GNOME login. Không có guest authentication, cấu hình, package, network, DB hay dữ liệu nào thay đổi; OS release, route, resources trong guest và isolation vẫn BLOCKED.
- VirtualBox RPC diagnostic: VBoxSDS/VBoxSVC are available and current logs do not reproduce the reported RPC code. One direct VBoxManage start of Kali succeeded; ACPI did not stop the guest, so a VirtualBox savestate preserved it and released RAM. Kali is currently saved, not poweroff, and will resume on next start. The CyberLab API/UI lifecycle route was not invoked because that writes a real job/audit record.
- M03–M06 vẫn ACCEPTED. Không cài Wazuh, không chạy migration trên cyberlab, không tạo alert giả, không commit/push M07–M10 và không bắt đầu M11.
- Rà soát evidence hiện hành: M09-010 (Alerts UI) và M10-003 (Incident CRUD/API) có toàn bộ software assertions PASS, được chuyển từ IMPLEMENTED sang VERIFIED; M07–M10 tổng cộng 22 VERIFIED, 3 IMPLEMENTED, 10 BLOCKED trên 35 ticket. TV-44 xác nhận read-only VBoxManage/VMware inventory thành công, Kali vẫn saved, không VM đang chạy, PostgreSQL chỉ loopback; VBoxSDS được quan sát Stopped rồi Running (Manual) trong chuỗi CLI reads, không điều khiển service hoặc VM. Live/owner gates không đổi.

### M07–M10 software implementation and live acceptance gates — 2026-12-18

- Implemented Wazuh Manager read-only API/SFTP adapters with explicit 4.x version contract, CA and pinned-host verification, bounded reads, timeouts and redacted failures; source/collector remains disabled unless local settings are explicitly supplied.
- Added additive PostgreSQL agent, alert/quarantine/checkpoint, incident/policy/history and notification-intent migrations, repositories, services, APIs, RBAC and connected React views. Regression data stays in `cyberlab_test` disposable schemas; the existing `cyberlab` database was not migrated or written.
- Implemented deduplicated alert ingestion, partial-line and rotation recovery, immutable raw evidence, incident state validation, alert links/comments/assignment, automatic threshold rules and durable notification intent. No M11 WebSocket/email/toast delivery was added.
- Added viewer-safe incident summaries; the API exposes only id/title/priority/status/timestamps to summary-only roles, while detail, comments, evidence and mutations stay server-side restricted. UI does not request analyst-only detail or assignees for viewers.
- Latest isolated software checks are recorded in `docs/reports/m07-m10/TEST-RESULTS.md`; live deployment, agent enrollment, real alert ingestion and owner UAT remain BLOCKED/PENDING. No Manager or exporter was installed and no real VM lifecycle acceptance test was run. One Ubuntu guest was started and soft-stopped solely for the separately approved read-only inspection recorded below; no live alert or incident was fabricated.
- Final local verification: backend `144 passed, 1 warning, 13 subtests passed`; frontend `38 passed`; mypy (56 files), Ruff, `pip check`, external-cache `compileall`, whole-source typecheck, ESLint and production build passed. Ticket evidence records 143 PASS, 0 FAIL, 16 BLOCKED and 0 NOT RUN assertions across 159 rows; M07-003-T01 is BLOCKED pending actual Manager-only footprint measurement. Live and owner gates remain separate. Added documented severity/agent/rule/IP/time filters with PostgreSQL validation and UI query mapping. Browser-local AlertsPage fixtures verified loading/empty/error/pagination/forbidden/XSS/cancel behavior, exposed duplicate triage and Agent ID validation defects, and confirmed both fixes. No fixture request reached the API or real database.
- Follow-up review of versioned official Wazuh 4.14 documentation established a lighter documented component plan: install only `wazuh-manager=4.14.11-1` from the official 4.x APT source, set the Indexer connector to `no`, omit Filebeat/Indexer/Dashboard, and retain local JSON alerts. This resolves the earlier uncertainty about a 4.14 no-Indexer configuration; it does not establish a Manager-only resource floor or 4.14 maintenance duration. Provider/run-state sample at 15:14:13 UTC showed 2.16 GiB free RAM, 78.7% average CPU across five 1-second samples, and no running VMs. Frontend test worker concurrency is pinned to one; the post-change frontend rerun passed 38/38 after a 2.43 GiB preflight. The next resource-only sample at 15:43:02 UTC showed 1.68 GiB free and 84.5% mean CPU, below the 2 GiB floor, so further intensive checks were deferred. It did not refresh providers/services/disks. No suitable guest was selected and no VM/service/package was changed. M07 live capacity/provisioning remains BLOCKED pending verified guest and scoped approval. Exact evidence is in `docs/reports/m07-m10/`.
- Current-source reconciliation confirms Wazuh 5.0.0 was released on 2026-12-15 and its Manager requires Indexer credentials/certificates with a published minimum of 8 GiB/4 CPU; versioned 4.14 docs support disabling the Indexer connector, but do not publish a Manager-only sizing floor or maintenance end date. The 4.14.11 Manager-only choice remains a candidate, not a proven low-resource or support-duration guarantee. The browser handover adds TV-22 for a read-only authenticated dashboard view; TV-B06 accurately records the unverified Narrator speech attempt and cleanup. Historical roadmap/TASKS/SOURCES status wording was reconciled. No code tests were rerun because this continuation changed documentation only.
- Low-resource continuation: the post-worker-cap frontend run passed 38/38 after a 2.43 GiB preflight. RAM measured 1.68 GiB at 15:43:02 UTC and 2.18 GiB at 15:52:33 UTC (88.1% mean CPU); those were resource-only, marginal samples and did not refresh provider/service/disk state. At that checkpoint no build/backend suite or live change was performed; a later backend rerun is recorded below.
- Sequential backend regression after resuming: at 22:16:56 UTC, preflight showed 4.90 GiB free RAM and CPU samples at 100%; `pytest -q` passed 144 tests + 13 subtests, one Starlette/httpx warning, exit 0 in 74.99 seconds. At 22:18:34 UTC, free RAM was 5.42 GiB and CPU remained at 100% in three brief samples. No provider/service state was refreshed; defer additional CPU-heavy validation.
- Read-only follow-up at 22:23:58 UTC found 6.29 GiB free RAM. Three CPU samples at 22:24:39 UTC remained at 100%; `MsMpEng` was the leading per-process counter. No Python/pytest process remained; no user process, VM, service, or security setting was stopped or modified. Further CPU-heavy work was deferred.
- Resource-only check at 22:27:36 UTC found 6.32 GiB free RAM and 100% mean total CPU over three one-second samples. No provider/service/disk state or CPU process attribution was collected; no process, VM, or service was stopped. CPU-heavy work remains deferred.
- Resource-only check at 22:31:06 UTC found 6.27 GiB free RAM and 100% CPU in all three one-second samples. No provider/service/disk state or process attribution was collected; no host resources were changed. CPU-heavy work remains deferred.
- Revalidated after CPU eased: isolated clean frontend install, strict JS/JSX typecheck, ESLint, 38 tests, Vite build (1,612 modules), and full sequential backend suite passed. Backend result was 144 passed + 13 subtests, 1 warning, exit 0 in 34.97 s. At 22:40:04 UTC post-suite RAM was 6.96 GiB free and CPU mean 2.0%. Read-only host refresh found no running VMs/Wazuh Windows service; no host state changed.
- Changes remain local on `feature/m07-wazuh` and are uncommitted pending explicit Git approval.

### M00–M06 post-acceptance audit — 2026-12-18

- Rechecked the accepted M00–M06 code and project state. Backend suite (100 passed, 13 subtests), Ruff, Mypy, compileall, migration-head verification, frontend suite (26 passed), ESLint, strict JS/JSX typecheck, and production build passed; PostgreSQL/host checks found no data-integrity or loopback-security anomaly.
- Corrected stale status/runbook statements: `cyberlab` is at `20261218_01`, M04–M06 are accepted, and frontend JavaScript/JSX is checked by strict TypeScript `checkJs`.
- Resolved the repo-local frontend install failure: the cache file was not locked; descendant ACLs under ignored `frontend/node_modules` gave the normal operator write but not delete access. After an elevated, scoped Modify grant over that dependency tree, `npm ci` added 180 packages without changing the lockfile. Frontend tests (26), lint, strict JS/JSX typecheck and build (1607 modules) passed. `scripts/start.ps1` started backend/frontend; health, Swagger and UI returned HTTP 200 on loopback. Authenticated live Dashboard and Host Resources pages rendered PostgreSQL-backed data read-only; missing VM capacity metadata remained Unknown. No database data or VM power state was changed.

### M04–M06 owner acceptance and application migration — 2026-12-18

- The project owner accepted M04, M05 and M06. M03 remains the accepted baseline. At that acceptance checkpoint M07 had not started; a separate owner authorization for the combined M07–M10 goal is recorded in the current unreleased section above.
- After explicit approval, verified test migration and PostgreSQL regression tests, Alembic revision `20261218_01` was applied to `cyberlab` from `20261217_03`. A fresh ignored custom-format backup was verified (`pg_restore --list`: 149 archive items; SHA-256 is recorded in the M05 acceptance report). A repeated upgrade was a no-op at head.
- Post-migration checks confirmed revision `20261218_01`, the new `assets.registration_source` column/check constraints, least-privilege `cyberlab_app` grants, and unchanged row counts in all 16 application tables. No SQLite data was imported.
- The migration test command and focused PostgreSQL regression run passed (33 tests). Previously recorded full backend/frontend, lint, typecheck, accessibility, read-only host and isolated browser results remain in the acceptance reports. Spoken screen-reader output, real VM lifecycle and real SQLite import remain NOT RUN under their stated capability/approval boundaries.
- Published the accepted M04–M06 implementation to [feature/m04-hypervisors](https://github.com/HHyter/CyberLab/tree/feature/m04-hypervisors) at commit `9f5748601d6a1ca98c9ce15de5bffd21316d55a8`; `git ls-remote` matched the remote hash. No merge, force-push, tag or M07 work is included.

### Milestones 04–06 — Hypervisors, Inventory and Product UI (pre-acceptance verification record)

- Added typed VMware and VirtualBox adapters, a bounded shell-free command runner, conservative state normalization, and discovery through explicit configuration, PATH, Windows Registry and standard installation directories. The ignored local config points to the operator-supplied VMware executable and three inventory roots. Post-fix read-only smoke found 3 VMware entries (2 stopped from validated VMX evidence, 1 unknown due to a lock marker) and one VirtualBox observation `stopped`. No lifecycle command was issued.
- Fixed **BUG-M04-002**: VMware stopped/suspended detection now requires validated inventory, VMX identity, checkpoint and lock evidence; absence from `vmrun list` alone never means stopped. Start/Resume now request GUI mode for VMware and VirtualBox, and the VM page explains why actions remain unavailable in Vietnamese. Actions are withheld when the provider itself is unavailable, even if a previously persisted VM observation is fresh. An authorized VMware VM can queue lifecycle work without an Asset link; RBAC, freshness, state, idempotency, concurrency and audit checks remain in place. One lock-marked real VMware VM intentionally remains unknown pending owner review.
- Added the PostgreSQL assets, VM links, inventory sync and durable jobs schema as additive migration 20261217_03, with repositories/services/APIs, RBAC, audit, validation, concurrency and recovery tests. After separate owner approval and a verified local backup, applied it to cyberlab and repeated the migration as a no-op.
- Added API-connected React pages for provider/VM inventory, assets, jobs and audit using the current authentication shell and shared same-origin client.
- Fixed a VM-job authorization time-of-check/time-of-use gap: after the service's final provider discovery and adapter executable resolution, the worker rechecks actor activity and `vm:operate`, claim token/lease, and persisted VM freshness/state immediately before the CLI runner. No database session remains open during provider I/O. A PostgreSQL regression changes the actor to a read-only role while provider discovery is blocked and verifies an audited denial with no adapter command.
- Final backend suite after BUG-M04-002: 92 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Targeted M04/M05 suite: 59 passed; BUG-M03-001 regression suite: 9 passed; five isolated SQLite importer regressions passed.
- Frontend: clean isolated `npm ci` using the existing lockfile passed; 24 tests, configured lint, full-source ESLint, strict TypeScript checking across all production JS/JSX source, declarations and Vite config, and 1602-module production build passed.
- Isolated browser workflows verified session persistence/logout/protected routes, dashboard, viewer RBAC, provider status refresh, asset CRUD/archive/duplicate rejection/link/unlink, fake job cancel/success/failure/uncertain, audit, unknown-route handling and 390 px keyboard navigation. A stale raw-state display was fixed and reverified.
- Fixed narrow-screen overflow in Audit, Users and Roles and gave the icon-only mobile Sign out control an accessible name; tested pages fit at 390 px and mobile menu keyboard focus/tab order passed.
- Marked decorative sign-in, shell and dashboard SVGs aria-hidden/non-focusable and added screen-reader text for role-matrix Allowed/Denied states after browser AX inspection found an unnamed login image. This continuation asserted login AX names and the Username → Password → Sign in keyboard order. Actual spoken screen-reader/native-dialog output is NOT RUN because the current request makes it conditional and audio input is unavailable.
- The application DB now runs 20261217_03. Existing users/roles/sessions/audit and legacy row counts were preserved; migration-added permissions were expected. Runtime grants match the least-privilege allowlist. No SQLite import occurred.
- Authenticated provider discovery through the UI previously persisted both local providers, three VMware inventory entries (then `unknown`), one stopped VirtualBox record and eight sync-run records. Post-fix host smoke confirms two VMware stopped and one unknown due to a lock marker; an app refresh is needed to persist the corrected observations. No VM lifecycle commands ran; no VM names, IDs or paths were recorded. Assets, links and jobs contain no records.
- Post-fix authenticated UI refresh is not yet verified: Chrome activation failed twice in desktop automation. UI and health endpoints return HTTP 200; the owner can refresh Virtual machines to persist the new observations. M04 remains pending owner review.
- Automated confirmation/cancellation, duplicate submission, session-expiry, request abort, timer cleanup and JobsPage effect-cleanup checks PASS. Spoken screen-reader/native-dialog announcements are NOT RUN because no suitable audio-input tool is available; this is conditional under the current instruction. Real VM lifecycle and import of real SQLite data remain NOT RUN under the current safety boundaries.
- A local credential was exposed in diagnostic tool output and rotated with owner approval. Both API backends were restarted; the value is not present in repository files.
- The authenticated post-fix provider refresh and owner review remain outstanding. M04–M06 are not marked accepted; no real VM lifecycle action ran.
- Published `feature/m04-hypervisors` at commit `63ba87a2957ef58f524929ec691829786ae7772d` after staged diff, secret-pattern and history checks; the remote ref was verified at the same hash. No merge to `main` was performed.

### Supplemental M04–M06 enhancements — pre-acceptance verification record (2026-12-18)

- Completed ENH-M05-M06-001 VM–Asset integration: create Asset from a discovered VM, search/select and link an existing Asset, explicit link/unlink, Asset/VM detail navigation and authorized lifecycle controls through the existing job path. Guest hostname/IP/OS remain unknown unless verified; atomicity, one-to-one constraints, concurrency, RBAC and audit remain covered by PostgreSQL tests. Migration `20261218_01` is verified in isolated `cyberlab_test` schemas only and has not been applied to `cyberlab`.
- Completed ENH-M04-M06-002 consistency and UX changes: Overview, VM inventory and Host Resources share canonical PostgreSQL data; missing configured CPU/RAM/disk remain null/Unknown; uncertain VM jobs support safe read-only observation refresh and are never replayed. Alert timestamps now communicate freshness without implying live source health; network data remains declared/unverified.
- Expanded the frontend ESLint scope to all `src/**/*.js` and `src/**/*.jsx` after review found the old script omitted legacy pages. Removed a render-time `Date.now()` check from Alerts and made the stored timestamp/source-health explanation explicit.
- Latest backend suite: 100 passed, 0 failed/skipped, 13 subtests passed; Ruff, Mypy (63 source files) and compileall using an external bytecode cache passed. One Starlette/httpx deprecation warning remains.
- In an isolated frontend copy, `npm ci` used the unchanged lockfile and added 180 packages; full-source ESLint, strict JS/JSX typecheck, 26 frontend tests and 1607-module production build passed.
- Isolated browser verification used a temporary schema in `cyberlab_test`: provider refresh displayed four read-only discovered VMs stopped; create-from-VM, Asset details/list, unlink cancellation, Overview counts and audit worked. The temporary schema and listeners were removed. No live DB write, SQLite import or VM power change occurred.
- Read-only checks confirmed `cyberlab` remains at `20261217_03`, lacks the new `registration_source` column, and has one historical uncertain VM job. M04–M06 remain unaccepted; no commit/push, merge, tag or M07 work occurred.
- A local migration-role credential was rotated after a diagnostic error echoed its connection URL. Updated URLs remain only in ignored `backend/.env`; both databases authenticate with the non-superuser migration role. Database data/schema and runtime-role privileges were not changed.

### Milestone 03 — PostgreSQL and Authentication (accepted 2026-12-17)

- Project owner confirmed M03 acceptance on 2026-12-17. The later M05 migration received separate approval and was applied after a verified backup; M03 acceptance remains unchanged.

- Replaced application SQLite runtime access with PostgreSQL through SQLAlchemy 2.0.59, Psycopg 3, and Alembic; added a read-only SQLite migration tool restricted to `*_test` databases.
- Added Argon2id login, hashed server sessions, logout/profile, CSRF/Origin checks, login throttling, RBAC, user/role management, and audit APIs.
- Added React login, protected shell, live database overview, users/roles/profile/audit pages, and real API integration.
- Disabled legacy VM action simulation in M03; VM status is displayed as a stored record and can be stale.
- Added backend security/unit, PostgreSQL integration, and frontend API-client tests. PostgreSQL-backed checks pass on the dedicated test database; browser authentication and management workflows were verified against the local application database.
- Added an interactive local PostgreSQL provisioner that preserves existing databases, creates only missing targets and stores a generated app credential in ignored `backend/.env` without printing it. Verified the PostgreSQL 18.7 service is already bound to loopback; no restart was needed.
- Isolated both PostgreSQL migration verification and integration tests in temporary schemas so pre-existing schemas and rows in `cyberlab_test` are preserved. The app migration refuses an unknown existing schema/revision.
- Hardened `scripts/start.ps1` with a least-privilege database check, loopback readiness checks, and rollback of processes it started on failure; it works with the existing `scripts/stop.ps1`. Added ESLint for the M03 JavaScript/JSX slice. TypeScript checking does not apply to the current JS/JSX source.
- Added Ruff and Mypy checks scoped to M03 backend modules; corrected import ordering and type issues found by the checks.
- Corrected the legacy Alerts page hint so PostgreSQL event records are not mislabeled as demo data.
- Provisioned local `cyberlab`/`cyberlab_test` with a dedicated non-superuser application role, migrated both databases without replacing existing contents, and ran the PostgreSQL suite (17 passed, 13 subtests). A copied SQLite source was imported only to `cyberlab_test`; all 8 legacy rows matched and the original file hash remained unchanged.
- Started backend/frontend locally; Health API returned HTTP 200. The first Admin was created interactively and logged in on Chrome; session persistence, dashboard, users, roles, profile, audit, user create/update/disable, role permission save/restore, logout and protected-route redirect all worked against PostgreSQL. Audit records confirmed the writes without recording passwords or session tokens. One temporary UI test account remains disabled in local `cyberlab`.
- Lowered the one-time local first-admin bootstrap minimum to 6 characters for testing; API user creation and password change still require 12 characters. Added boundary tests and documented the scope.
- Updated agent workflow and roadmap to require vertical slices from M03 onward.
- Final acceptance review added a dedicated non-superuser migration role, PostgreSQL table-scoped runtime grants, an append-only audit privilege boundary, and a guarded local hardening script. Ownership/grants were applied to `cyberlab` after regression tests passed; row counts were preserved.
- Fixed **BUG-M03-001**: migration validation now follows Alembic's linear revision graph instead of rejecting all revisions except a hardcoded head. Added PostgreSQL tests for empty initialization, revision `20261217_01` upgrade/data preservation, head idempotence, unknown revisions/schemas, missing runtime roles, unsupported branches and effective grants. The actual `cyberlab` upgrade and a repeated no-op run both passed.
- Separated test migration and runtime connections with `TEST_MIGRATION_DATABASE_URL`; integration requests run as the application role against their disposable PostgreSQL schema. Latest backend suite: 27 passed, 13 subtests passed, zero failures/skips. Full-repository Ruff still reports seven baseline lint findings in unchanged bootstrap/legacy files; the M03-scoped checks pass.

### Milestone 02 — Project Bootstrap

- Tách hướng dẫn setup Windows và environment samples backend/frontend; thêm settings validation, runner backend và kiểm tra cấu hình trước khi listen.
- Thêm health route tối giản `/api/v1/health`, giới hạn backend/Vite ở loopback, cố định Vite proxy vào backend local.
- Sửa thiếu import `useState` trong trang alerts; thêm automated tests cho settings và health.
- Ghi nhận compileall mặc định bị Windows chặn và workaround bytecode cache đã kiểm chứng; thêm kết quả nghiên cứu tương thích Wazuh chính thức.
- Không cài dependency, sửa schema/database hoặc thay đổi VM/mạng/firewall.

### Milestone 01 — Infrastructure

- Rà soát báo cáo hạ tầng chỉ đọc hiện có và ghi giới hạn xác minh cùng xung đột topology chưa giải quyết vào tiến độ.
- Thêm ignore rule cho inventory host/VM chi tiết để dữ liệu local không bị stage mặc định.
- Không thay đổi VM, mạng, firewall hoặc cấu hình guest.

### Milestone 00 — Architecture Standardization

- Added the canonical v2.0 project tree and layer responsibilities.
- Synchronized agent instructions, prompts, README, system architecture, UI architecture, roadmap, and legacy integration/network references.
- Added Git ignore, line-ending, editor, branch, review, and Conventional Commit guidance.
- Added automatic per-milestone identity, authentication, staged-file review, commit, and feature-branch push steps; merges to `main` still require user acceptance.
- Sanitized host-specific executable/VM paths from shared samples and ignored local hypervisor configuration, disks, and VM state files.
- Normalized Markdown metadata and trailing blank lines in the existing JSX snapshot so `git diff --cached --check` passes; no runtime behavior changed.
- Published M00 on `feature/m00-architecture` as commit `5a58d48`, preserving the `origin/main` parent and leaving M01 assessment local.
- Added `docs/development/technical-debt.md` with TD-001–TD-004, verification states, and follow-up milestones M02/M04.
- Preserved the existing product requirements, API contract, database schema, and observed infrastructure values.
- No application behavior, dependency, database schema, VM, or network configuration was changed.

## Wazuh Collector SFTP hardening — 2026-12-22 03:05 UTC

- Added a fail-closed SFTP reader setup to the dedicated Manager bootstrap: separate local Ed25519 key, verified SSH host-key pin, host-only source restriction, SFTP-only chroot, read-only alerts bind mount and guest write probe. The Collector's existing `/var/ossec/logs/alerts/alerts.json` contract is retained.
- Fixed the regression-test assertion to match the executable invocation used by the PowerShell host provisioner. Local Wazuh bootstrap suite: **20/20 PASS**; PowerShell parse, Bash syntax, and no-apply local preflight **PASS**.
- Tightened the local CyberLab management SSH key DACL to the current Windows account and SYSTEM. The setup helper now uses file-scoped `icacls` and verifies there are no other allow entries; this avoids a `Set-Acl` owner-privilege error.
- Live Manager/API/SFTP/Collector and genuine alert flow are still **NOT RUN/BLOCKED**. Host-only SSH is reachable but public-key-only authentication failed. No guest credentials were replayed, no package/service/firewall/database/VM changes were run, and no Git write was made.

## Wazuh preflight recovery — 2026-12-22 03:19 UTC

- Fixed Windows PowerShell 5.1 argument handling for local private-key verification with a bounded `ProcessStartInfo` call that preserves `ssh-keygen -P ""` and fails without prompting.
- Re-ran the no-apply preflight and the Wazuh bootstrap tests (**20/20 PASS**), plus PowerShell, Bash and Python syntax checks.
- The host-key-pinned SSH key-only probe is still denied by the guest. No live install, service, firewall, DB, VM or Git operation was performed.
## Wazuh live smoke and regression update — 2026-12-22 04:42 UTC

- Fixed live SFTP source-generation identification to work with OpenSSH SFTP v3, which does not expose inode/device values. Generation now uses a bounded digest of the first complete alert line and stays stable on append; rotation changes the generation. Added regression coverage.
- Wazuh API TLS now uses a CA-backed TLS context with TLS 1.2 minimum. Added deterministic test isolation from local live Wazuh environment settings.
- Collector API provisioning now enforces the exact two read-only roles and preserves existing passwords on reruns. Corrected the collector enable flag name and hardened gateway error logging to avoid response-body leakage.
- Live, read-only smoke passed against Manager 4.14.11 and built-in agent `000:active`; SFTP returned metadata only, skipped existing alert history, and emitted no payload. The collector worker remains disabled; no production rows or FIM event were created.
- Targeted tests: backend **58 passed**; Wazuh helper suite **28 passed**; Ruff and helper Python compile **PASS**. One existing Starlette/httpx deprecation warning remains.
- Production DB remains `20261221_03`, verified read-only. No Git stage/commit/push, M15, external Agent install, firewall change, or VM lifecycle action.

## Guest resource and listener verification — 2026-12-22 04:49 UTC

- Strict pinned key-only SSH succeeded. Guest Ubuntu Server 24.04.5 x86_64: 3.20 GB RAM available and 46.48 GB free on root/`/var/ossec`.
- Manager and `cyberlab-wazuh-api-gateway` systemd units are active. Only Manager 4.14.11-1 is installed among central Wazuh components; no separate Agent, Indexer, Dashboard or Filebeat.
- Listeners: 1514 VMnet1, 55000 VMnet1, 55001 loopback, 1515 absent. UFW policy was not re-read because noninteractive sudo needs authentication; no firewall changes made.

## Wazuh timestamp recovery and genuine isolated UAT — 2026-12-22 05:44 UTC

- Fixed the Manager API year-9999 `lastKeepAlive` sentinel for built-in agent `000`; the parser now treats it as an unknown timestamp and handles conversion overflow. Added a regression test.
- **PASS:** Wazuh parser and PostgreSQL regression tests, 59 passed; Ruff and Python compilation passed.
- **PASS — isolated live UAT:** genuine FIM alert 562/rule 554 traversed Wazuh Manager 4.14.11, Collector, the explicitly isolated `cyberlab_test` schema, and the alert detail, incident, notification, audit and CSV APIs.
- Restored and hash-verified the original Manager configuration, removed only the known test marker, disabled the UAT policy and stopped temporary current-source services on 8012/5175.
- Production database remains at `20261221_03` and was not written. Production Collector ingestion, separately enrolled Windows Agent, live VM lifecycle and spoken screen-reader UAT remain blocked/not run as recorded in the acceptance reports. No M15 or Git operation was performed.

## CyberLab controlled runtime source sync — 2026-12-22 05:58 UTC

- Used the previously approved project stop/start scripts to reload the current backend and frontend source. Startup's production database and runtime privilege guard passed; the database remained at Alembic head `20261221_03`.
- Production and existing UAT UI/API endpoints returned 200 and all listeners remained on loopback. Verified the production Collector flag is false, so no production Wazuh ingestion started.
- No migration, database write, network change, VM action, commit or push. Runtime now reflects the local working tree; changes remain unstaged and uncommitted pending the applicable Git checkpoint review.

## Existing UAT process cleanup gate — 2026-12-22 06:01 UTC

- Verified old UAT listeners `5174/8011` map to repository-managed frontend/backend PIDs and a recorded backend parent. Attempted to stop only that verified process set; host process-control policy rejected the command before execution.
- No process was stopped. Production `5173/8000` and `cyberlab_test` were not changed. Current-source temporary ports `5175/8012` remain closed.
- The older UAT processes remain **BLOCKED for cleanup** pending an owner-run authorized stop or a host execution path that permits these exact process IDs.

## Wazuh upstream release review — 2026-12-22 06:06 UTC

- Reviewed current official Wazuh release, package, and Manager requirement pages. A 4.14.12 release page and package listing are available, while the main 4.x index still ends at 4.14.11; 5.0.0 is the current major. The live 4.14.11-1 build remains the user-selected, signed and tested candidate. Public release documentation does not provide a community EOL date, and paid support is contract-based.
- No upgrade or migration was run. Wazuh 5.0 changes architecture, needs an Indexer-backed new deployment, and documents an 8 GB/4-core Manager minimum; it cannot replace the current 4 GB/2-core Manager-only candidate without a new topology decision.
- The exact evidence and sources are recorded in `docs/reports/m07-m10/M07-PROVISIONING-GATE.md`.

## Wazuh live evidence refresh — 2026-12-22 06:18 UTC

- Recorded a fresh pinned-SSH guest inventory and verified active UFW policy plus host-only/NAT reachability in the M07–M14 reports and M08-002 ticket.
- Clarified that Manager TCP/1514 remains filtered and enrollment TCP/1515 is absent; Windows Agent install still needs elevated PowerShell. No firewall, guest service, database, VM, host-network or Git change was made.

## Browser target availability note — 2026-12-22 06:31 UTC

- Recorded that no browser window is available through Computer Use, so no fresh current-source Browser UAT or screen-reader run occurred. Preserved the previously recorded current-source assertions and clarified the remaining M12-012 scope.
# Cập nhật 2026-12-22

- Sửa enrollment validator: Wazuh 4.14.11 không hỗ trợ `wazuh-control verify`; operator dùng `wazuh-authd -t` theo tài liệu chính thức, lưu diagnostic trong file root-only và xác thực trước thay đổi firewall/restart. **40/40** script tests PASS.
- Xác minh lại guest và host ở chế độ chỉ đọc: Manager/API gateway active, port bindings giữ nguyên, enrollment 1515 vắng; host còn 2.96 GiB RAM. Operator đã staging và hash-match, nhưng chưa được chạy thành công; không ghi production DB hoặc đổi VM/firewall.
- Sửa luồng đăng nhập current-source: `/login` không còn được chọn làm đích sau khi xác thực thành công; tiếp tục giữ deep link hợp lệ. Thêm regression test.
- Ngăn phản hồi 401 cũ từ session probe làm hết hạn phiên đăng nhập mới; thêm tùy chọn tắt unauthorized notification cho probe và regression test.
- Siết lỗi provisioner để không đưa response body do API điều khiển vào lỗi hiển thị; thêm hai regression tests chống lộ response text.
- Xác minh bằng frontend tests (62/62), lint, typecheck, production build, backend Wazuh parser tests (30 pass) và provisioning/security helper suite (30 pass). Cập nhật trạng thái Wazuh/Browser UAT và các cổng live còn chờ.
## Wazuh endpoint installer preparation — 2026-12-22 16:29 UTC

- Recorded the successful, owner-approved host-only Manager enrollment configuration and verified TCP/1514 and TCP/1515 connectivity only through VMnet1; NAT-side probes remain blocked.
- Added a reviewed MSI install/configure workflow plus PowerShell regression coverage. It checks package provenance and endpoint route, configures before service start, and limits collection to one dedicated FIM test folder. The script creates that folder only if absent and refuses to proceed if it is nonempty.
- No MSI install, Agent service, FIM event or production database write has occurred because the current PowerShell token is not elevated.

## CA-pinned Windows Agent gate — 2026-12-22 16:45 UTC

- Manager enrollment now passes on host-only TCP/1514 and TCP/1515; NAT-side probes fail. The Agent flow now pins the self-issued Manager certificate SHA-256 and requires `server_ca_path`/CA constraints before MSI can run.
- Added a PowerShell staging wrapper that transfers only the public Manager certificate over pinned SSH, then invokes the signed MSI installer from an elevated session. Targeted tests and parser checks pass; the actual Manager certificate CA constraint and Windows Agent heartbeat remain pending owner execution.

## Windows Agent route fix — 2026-12-22 16:54 UTC

- Fixed the elevated installer preflight for Windows `Test-NetConnection -DiagnoseRouting`, whose `SelectedSourceAddress` is returned as a CIM object on this host. It now validates the selected IPv4 on the outgoing VMnet1 interface.
- Added regression cases for CIM-shaped route values and rejection of another interface. Targeted tests, PowerShell parsing and live read-only route checks pass. The failed first invocation stopped before MSI; no Agent service or heartbeat exists yet.

## Windows Agent install order hardening — 2026-12-22 17:12 UTC

- MSI now runs without Wazuh deployment variables; the installer applies and validates the CA-pinned, single-directory FIM configuration before starting the service.
- Added regression coverage for the exact MSI argument shape and quoted-path rejection. Targeted route/config tests and four PowerShell parser checks pass; host-only route and port probes pass. Actual MSI/service/enrollment still requires owner execution in elevated PowerShell.

## Wazuh Windows Agent partial-install recovery — 2026-12-22 17:30 UTC

- The owner-approved MSI completed successfully as Wazuh Agent 4.14.11, but the installer then expected Linux per-daemon executables absent from the Windows package. The service remained stopped; no Agent heartbeat or FIM event is claimed.
- Updated the installer and wrapper to recognize only this exact stopped, un-enrolled 4.14.11 installation when its service image path matches and its current config hash matches the installer-created baseline. It reuses the install without rerunning MSI and rejects running services, other versions/paths, existing client keys, or config drift.
- Removed the unsupported per-daemon validator assumptions; the workflow validates the exact XML/settings before starting the Windows service and then checks the Agent state/connection.
- Added recovery-safety regression cases. PowerShell tests and parser pass.


## Unreleased — Wazuh live integration recovery

- Fixed Windows Agent partial-install recovery: removed Linux-only per-daemon validator expectations and guarded recovery on exact service path, version, stopped state, enrollment key and installer baseline config.
- PowerShell recovery regression passed; backend Wazuh parser tests passed (30). Read-only Collector API passed; guest alert directory is currently empty. Collector remains disabled and production was not written.

## Wazuh Agent retry diagnostics — 2026-12-23 04:54 UTC

- Recovery now accepts an already-written Agent config only after the exact approved Manager/enrollment/FIM settings validate; unknown config drift still fails closed. Retry never invokes MSI for the guarded installed package.
- A stopped-service failure now reports a bounded, redacted Wazuh log summary and exits the wait early when the service is confirmed stopped.
- Targeted PowerShell regression and parser checks PASS. Live `WazuhSvc` remains Stopped; the current non-elevated process cannot read `ossec.log` or `ossec.conf`. No enrollment key, Agent state file, FIM event or production write exists yet.

### Agent XML-load diagnosis — 2026-12-23 05:03 UTC

- Recorded owner-provided Wazuh error 1226 and confirmed the expected Agent configuration values are visible to elevated PowerShell.
- Re-ran the targeted Agent configuration/recovery test successfully. Elevated ACL verification confirms SYSTEM Full Control; the native parser rejection remains unresolved. No live event or production write was performed.

### Isolated UAT recheck — 2026-12-23 05:22 UTC

- Current-source UAT Admin login, dashboard render, sign-out and 390px no-overflow check passed against the guarded `cyberlab_test` schema; Collector and worker remained disabled. Historical UAT rows are not live Wazuh evidence.
- Windows Agent configuration regression passed. SYSTEM Full Control is confirmed, but the native parser error remains unresolved; no Agent restart or reinstall was attempted.

### Expected Agent config fingerprint — 2026-12-23 05:23 UTC

- Generated the reviewed Agent transformation in memory from the MSI baseline and validated its structure/settings: 4,518 bytes, one root, ten top-level sections, UTF-8 without BOM, SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB`. The live protected file has not been read or changed by this process.

### Windows Agent read-only diagnostics — 2026-12-23 05:30 UTC

- Added an Administrator-only diagnostic that summarizes protected config metadata and redacted log messages without mutation. Its static safety test passed; non-elevated execution fails closed with exit 2.

### Wazuh Manager guest start preflight — 2026-12-23 05:37 UTC

- Added an ignored local preflight/start helper for only the registered `dedicated Wazuh VM` VM. Preflight verified 2 vCPU, 4 GiB, NAT+VMnet1, signed VMware binaries and RAM above 6 GiB; no VM/service action occurred.
- Direct `vmrun` from the medium token failed; `VMAuthdService` is Automatic but stopped. Starting the VM now requires an Administrator PowerShell execution.

### Live integration follow-up — 2026-12-23 05:43 UTC

- Revalidated the no-action VM start gate (6.43/6.43/6.45 GiB available; helper made no change), current UAT health, and targeted backend/frontend regressions (30 and 13 passed).
- Recorded that owner-provided ACLs grant SYSTEM and BUILTIN\Administrators Full Control; Wazuh Agent error `(1226)` remains unresolved pending the elevated diagnostic. No agent/VM/service, database, Git or production event changed.
- Updated acceptance evidence: Chrome activation failed twice without browser input; owner Browser UAT evidence was not altered. Final M07–M14 recommendation remains NOT READY.

### PostgreSQL regression — 2026-12-23 05:49 UTC

- Ran the M07 PostgreSQL integration suite against its guarded disposable schema in loopback `cyberlab_test`: **29 passed**, one existing Starlette/httpx deprecation warning. No production database was targeted.

### Wazuh parser contract review — 2026-12-23 05:52 UTC

- Checked the tagged 4.14.11 Windows Agent default configuration and versioned client docs. The planned root/client structure and enrollment CA-path field are documented; actual installed-file/native-parser verification remains open. No live config or service was changed.

### M07–M14 focused regression refresh — 2026-12-23 06:54 UTC

- Re-ran local Wazuh deployment/helper suites (40 Python and 2 PowerShell tests), backend parser tests (30), guarded PostgreSQL M07 integration tests (29), and frontend tests (62); all passed. Frontend ESLint and TypeScript checks also passed. PostgreSQL tests used only disposable schemas in `cyberlab_test`.
- Secret-pattern scan of 57 changed/added paths and `git diff --check` passed. No Agent service recovery, live configuration edit, production event, VM power action, Git staging, or commit was performed. Live Agent error `(1226)` still needs elevated read-only diagnostics.

### Wazuh live gate update — 2026-12-23 07:42 UTC

- Owner-run Windows diagnostic confirmed the installed Agent config is readable, well-formed XML to .NET, and hash-matches the reviewed config. The native Wazuh `(1226)` log timestamp is close to the diagnostic cycle and is treated as potentially current; Agent remains stopped.
- Exact dedicated-VM preflight passed with 6.89 GiB RAM samples and made no changes. VMware authd remains stopped/1067. No live service/VM, database, firewall, or Git state was changed.

### Wazuh service recheck — 2026-12-23 07:47 UTC

- Confirmed the Windows Agent service uses the expected executable under LocalSystem and the Agent directory ACL is adequate. Host RAM is 6.82 GiB; UAT remains healthy. VMware authd/Manager guest remain stopped and unreachable, so no Agent start or live event was attempted.

### Post-resume state check — 2026-12-23 07:48 UTC

- Rechecked current RAM, UAT ports, Agent/VMware service states, VM inventory and guest port reachability. Host has 7.03 GiB free and UAT is online; the Wazuh guest and Agent remain stopped. No start, retry, database write or Git operation occurred.
# 2026-12-23 — Live integration checkpoint

- Recorded the Windows Agent recovery wrapper’s safe refusal while `WazuhSvc` is Running. No configuration or package change was made. The read-only diagnostic requires the owner’s elevated PowerShell because the Codex token failed closed before reading protected files; external Manager enrollment remains unverified.

## 2026-12-23 — Sửa lỗi danh tính TLS của Wazuh Agent

- Chẩn đoán lỗi enrollment là sai danh tính chứng thư Manager: CA pin khớp nhưng CN=Wazuh không SAN không khớp IP Manager cấu hình.
- Thêm script xoay cert/key Manager có guard, validation, backup chỉ root đọc và rollback; thêm runner SSH đã pin, hỏi sudo guest.
- Sửa Windows recovery để chỉ chấp nhận Agent chưa enrollment có trạng thái đã kiểm và luôn lấy/pin public cert mới trước atomic replacement.
- OpenSSL self-test local, Windows Agent recovery/config regression và syntax checks PASS. Live rotation, Agent heartbeat và genuine event còn chờ chủ dự án thực thi/xác minh.

## 2026-12-23 — Xác minh Manager cert live

- Xác minh chỉ đọc cert TLS hiện tại của Manager đã có CN/SAN khớp IP và handshake hostname/IP PASS. Rotation helper fail-closed vì baseline cũ; không có mutation. Windows cert stage cũ, Agent heartbeat vẫn chờ wrapper nâng quyền.

### Regression certificate pin — 2026-12-23 09:27 UTC

- Bổ sung unit regression cho DER pin validation và từ chối chứng thư non-CA; test PowerShell PASS, không ghi cert tạm vào Windows certificate store.

## 2026-12-23 — Windows Wazuh Agent connected

- Owner-run wrapper reused the verified partial MSI installation and validated the new Manager certificate pin. Agent 4.14.11-1 is Running/connected with only the approved FIM directory enabled.
- Read-only Manager API independently reports `<registered-windows-agent>` active on Wazuh 4.14.11. Strict pinned SFTP authentication also passes; the alerts file does not exist yet because no test FIM event has been created.
- Production Collector remains disabled and no production event/DB write was made. A separate explicit approval is still required for one genuine benign FIM event and verification of its complete production chain.

## 2026-12-23 — Collector first-alert checkpoint fix

- Updated the SFTP source adapter to represent a not-yet-created Wazuh `alerts.json` as an empty initial checkpoint candidate. When the first genuine file appears, it starts at offset zero without a false gap; an alert source that disappears after checkpointing still fails closed.
- Added isolated missing-source and empty-file regressions; `tests/test_wazuh_parser.py` passed 32/32. Production Collector stayed disabled; no cursor, alert, database row or event was written.
- Verified production runtime role grants read-only: Agent sync has only column-level UPDATE, no broad table UPDATE/DELETE; audit is INSERT-only. Related PostgreSQL agent/RBAC workflow passed 1/1 in an isolated test schema.

## 2026-12-23 — Current-source UAT and Wazuh heartbeat refresh

- Read-only Manager API now independently confirms `<registered-windows-agent>=active` on Manager 4.14.11; owner wrapper confirms the 4.14.11-1 Windows Agent connected with the approved FIM-only scope. No FIM event was generated.
- Current-source Admin login/dashboard/logout smoke passed in the guarded isolated `cyberlab_test` schema; UAT data was not treated as genuine Wazuh evidence. Temporary smoke processes were stopped.
- Recorded current host/guest resource and topology facts. NAT egress remains, exact guest UFW rules are unverified, and production Collector/event, Narrator, VM lifecycle and owner acceptance remain open. No production DB write, VM power action, migration, upgrade or Git operation occurred.

## Live integration — 2026-12-23

- Verified the Windows Wazuh Agent 4.14.11-1 is connected to Manager 4.14.11 with a CA-verified API check; its only enabled collection scope remains the approved FIM test directory.
- Rechecked production database target read-only: no Wazuh policy or Collector checkpoint exists and the production Collector remains disabled. No genuine event or production record was created.
- Recorded remaining approval gates for the global level-5 policy, production event chain, Narrator listening, VM lifecycle and Git checkpoint.

## Production loopback availability — 2026-12-23

- Restored current-source production UI/API on loopback with all background workers disabled for this session. Health, Swagger, OpenAPI and frontend API proxy passed; no migration or production data write occurred.

## Host-only Wazuh firewall and isolated UAT — 2026-12-23

- Recorded owner-provided UFW output: host-only inbound rules are limited to SSH, Wazuh API, agent and enrollment ports from <WINDOWS_HOST_ONLY_IP>; routed traffic is disabled. Guest NAT outbound remains available.
- Rechecked production and guarded isolated UAT health endpoints (HTTP 200). UAT uses only cyberlab_test schema m12_test_164f760d21a644baa506437ee4b6ab8a at revision 20261221_03; no session or write was performed.
- Recorded an additional unverified listener pair (5175/8012) without using or stopping it. Narrator, genuine production event ingestion, VM lifecycle and owner acceptance remain incomplete; no Collector or production database change occurred.

## Wazuh live verification and credential remediation — 2026-12-23

- Verified the installed-source Wazuh Manager 4.14.11-1 package SHA-256 and its embedded GPG signature/member hashes against the official Wazuh key. No reinstall or upgrade occurred.
- Rechecked the active Ubuntu Manager guest and current host/guest resources. UFW host-only inbound restrictions are verified; NAT egress remains enabled. No VM operation occurred.
- Rotated the approved exposed local migration-role credential and verified new read-only migration connections to production and test databases plus runtime-role connectivity. Production revision/data remain unchanged.
- Production Collector remains disabled pending exact owner approval for the global level-5 policy and one genuine FIM event. Narrator, VM lifecycle and owner acceptance remain open.

## Wazuh live integration verification — 2026-12-23

- Added read-only evidence for the active Manager API agent inventory and pinned SFTP metadata check; no alert content was read because the source file is not present.
- Recorded production/UAT endpoint availability, local Git hygiene and the outstanding production-event, Narrator and VM lifecycle acceptance gates. No production ingestion, database mutation, VM power action or Git publication occurred.

## Wazuh approval checkpoint — 2026-12-23

- Owner approved the production Collector and one benign FIM event. The approved backend restart was blocked by execution policy; no config, process, or production data changed. Production Admin sign-in is awaiting manual owner takeover.

## Production Admin UAT access — 2026-12-23

- Verified Admin can open production policy management; no policy change was submitted. Collector restart remains blocked by execution policy, so the production event chain is still pending.

## Guarded Collector restart helper — 2026-12-23

- Added and dry-ran a PowerShell 5.1 helper for the owner to enable the approved production Collector scope after agent-managed process control was rejected. It targets only the verified backend and checks the production DB target before changes.
- Live restart remains NOT RUN; current state is unchanged. The helper command is recorded in the final integration report.

## Wazuh production event attempt — 2026-12-23

- Activated the production read-only Collector through the guarded helper after owner approval; verified the loopback production DB target, healthy checkpoint, backend health, and two active Manager agents.
- Created and disabled the approved temporary global level-5 auto-incident policy, with both actions recorded in audit. Created one benign FIM marker in the approved folder and retained it to avoid a delete event.
- The Manager's `alerts.json` remained absent after about eight minutes; no alert, incident or notification was written. Recorded genuine event acceptance as FAIL/not observed and downstream UI/CSV checks as NOT RUN.
- Owner diagnostics confirm Windows Agent/FIM configuration and required Manager daemons are active. The remaining read-only Manager alert-file/config output, Narrator test and live VM lifecycle remain open. No Git publication or migration occurred.
- A 17:40 UTC read-only recheck confirms the absent alert source and unchanged zero alert/incident/notification counts while the healthy Collector checkpoint continues advancing.
- Recorded owner-provided Agent/Manager diagnostics: Windows Agent and FIM scope are ready, required standalone Manager daemons are running, but the one genuine FIM event still produced no `alerts.json`. The noninteractive read-only Manager config check requires owner sudo; downstream event acceptance remains NOT RUN.
- Re-ran focused Wazuh/Agent and frontend regressions before Git checkpoint: 40 helper, 32 parser/SFTP, 29 guarded PostgreSQL security/RBAC, 62 frontend tests, lint, typecheck, build, PowerShell regressions and isolated certificate self-test passed. Live genuine FIM event remains unobserved; no production data or VM operation occurred.

### 2026-12-23 18:20 UTC — Wazuh live-source diagnostic

- Recorded owner-provided Manager output: JSON alerts enabled at rule level 3 and both alert files exist in the guest-root view.
- Kept the live event result **FAIL/not verified**: the pinned Collector SFTP path remains empty and production contains zero Wazuh alerts. Added the exact read-only source/chroot/mount/permission check to the owner UAT handoff. No live configuration or data was changed.

### 2026-12-23 18:32 UTC — full read-only integration refresh

- Verified current host, running Wazuh VM, pinned SSH, guest resources/routes/listeners, host-only/NAT probes, Wazuh API agents, production revision/head and app health.
- Found the production Collector cursor at the missing-source sentinel while the guest-root view reports a 2.64 MB alert file. Documented the possible historical catch-up before any mount repair. No migration, production write, service change, VM operation or second FIM event occurred.

### 2026-12-23 18:41 UTC — access and health refresh

- Reverified clean pushed branch and production/UAT health at the documented API route. Tried the guest diagnostic over pinned SSH with noninteractive sudo; sudo required interactive authentication, so the diagnostic did not run. Browser UAT stopped at the locked Windows desktop. No live infrastructure or application data changed.

### 2026-12-23 18:46 UTC — Collector backfill safety review

- Traced the missing-source checkpoint through the SFTP reader and worker. Confirmed by source and isolated regression test that a first visible alert file is read from byte zero. Kept SFTP visibility gated because the existing Manager file has historical records; no live state or source code was changed.

### 2026-12-23 19:00 UTC — Wazuh SFTP mount recovery prepared

- Corrected the read-only SFTP bind-mount unit ordering that caused a boot-time cycle with `local-fs.target`; added a guarded guest repair wrapper that backs up and validates the exact unit, disables automatic activation and does not start the mount.
- Local focused regression (19), Bash syntax, PowerShell parse and `git diff --check` pass. Owner sudo is still required to apply the unit correction. Historical source catch-up remains gated; no production data or mount state was changed.

### 2026-12-24 15:26 UTC — production Wazuh source and cursor

- Verified the owner-activated alert bind mount is read-only, then applied the guarded production EOF baseline after the approved history-skip decision. Existing source history was skipped; no alert file was modified or deleted.
- The already-approved benign FIM marker produced real alerts 145 and 146 in production. The read-only snapshot shows 305 alert rows, no incidents or notifications, one disabled policy, and a no-gap cursor at its latest observed EOF.
- Production API/UI remain HTTP 200. The Manager VM is now stopped and one host sample was below the 4 GiB guest-start gate; the Collector is degraded on unavailable source. Downstream authenticated browser, incident/notification, Narrator and VM lifecycle acceptance remain open. No migration, M15, merge or owner acceptance occurred.

### 2026-12-24 15:45 UTC — Collector paused for safe source verification

- Started the dedicated Wazuh VM and confirmed the TLS-verified Manager API sees two active agents. The Manager remains on the installed 4.14.11 release.
- Used the guarded production helper to pause the Wazuh Collector and restart only the tracked backend. The database guard and backend health passed; the frontend was not restarted.
- Read-only production verification still shows 305 alerts, zero incidents/notifications, and the already-applied no-gap EOF cursor at 19,178,701 bytes. No cursor, alert, migration, network, or VM data was changed.
- The post-reboot SFTP bind mount is inactive and needs an interactive sudo start before source/cursor verification can continue. No scoped auto-incident policy exists; downstream policy effects remain untested.

### 2026-12-24 15:55 UTC — Wazuh guest recovery

- Restarted only the exact `CyberLab-Wazuh` guest after a read-only inventory showed it had stopped. Pinned SSH, Manager service, API and both active agent states now pass.
- Confirmed the SFTP bind mount remains inactive after boot. Production Collector remains paused; production alerts/cursor were rechecked read-only and unchanged. Owner sudo is still required to start the previously approved read-only mount.

### 2026-12-24 16:05 UTC — guarded Wazuh Collector resume

- Owner started the existing SFTP bind mount; the unit is active with a read-only filesystem. Read-only source identity and cursor offset match, so the previously applied baseline was reused without `--apply`.
- Re-enabled the production Collector through the DB-guarded restart helper. It processed 39,992 bytes after the baseline and added 42 alerts; checkpoint is healthy/no-gap, with 305 earlier alerts preserved and 347 total. No incident or notification was created; policy remains disabled.
- The 3,835-byte source tail after the last complete record has no newline and is not a complete JSON object. It remains untouched; the cursor is held at the last complete record while Browser UAT proceeds using previously verified genuine FIM alert records.

## 2026-12-24 — Live integration evidence refresh

- Recorded production browser verification of existing genuine Wazuh FIM alert records, Dashboard counts, filtered CSV response/audit, empty incident/notification states, and Admin sign-out.
- Recorded current Windows Agent disconnection and the incomplete Wazuh source tail as blockers. No alert, incident, notification, policy, source, cursor, network or VM data was changed; expected login/export audit entries were written.
- Owner-run read-only diagnostics recorded the Agent's TCP/1514 timeouts and duplicate host-only IP enrollment rejections. An unattended Manager check could not pass interactive sudo; the read-only conflict inventory remains pending.

### 2026-12-25 04:31 UTC — Wazuh Manager/Agent diagnostics

- Owner supplied interactive-sudo, read-only Manager status and logs: required Manager daemons are active, the systemd warning/error journal is empty, and authd rejects repeated enrollment for existing Agent 001 as duplicate IP while keeping the registration because forced replacement is disabled.
- Elevated Windows diagnostics show WazuhSvc Running but Agent disconnected; XML/FIM scope and earlier HMAC identity checks pass. Agent logs show repeated duplicate-IP enrollment and TCP/1514 timeouts. Manager TCP/1514 accept backlog remains full (`129/128`).
- Diagnosis remains incomplete because the output does not show why `wazuh-remoted` is not draining the TCP backlog. No service restart, Agent removal/re-enrollment, key change, force setting, firewall/network change, production DB/source/cursor write, or new FIM event occurred. M07–M14 remains NOT READY.

### 2026-12-24 16:43 UTC — Manager Agent conflict and diagnostic output

- Owner's pinned-SSH read-only inventory resolved the duplicate-IP diagnosis: only the local Manager and one disconnected Windows Agent are listed; the Manager explicitly retains the existing Windows registration because forced replacement is disabled. No force change, key operation or registration removal occurred.
- Fixed the elevated Agent diagnostic's nested PowerShell output serialization and added a focused regression. The existing ignored diagnostic capture predates the fix; a fresh read-only capture is required for current protected service/config metadata.
- Production alert/cursor state, source bytes, policy, database, network and VM states were not changed. M07–M14 remains **NOT READY**.

### 2026-12-24 17:00 UTC — read-only production cursor recheck

- Rechecked the guarded production target and Wazuh cursor without writes: 347 alerts, zero incidents/notifications, no enabled policies; cursor healthy/no-gap at 19,218,693 with source size 19,222,528.
- The 3,835-byte source tail is still incomplete and contains no complete JSON record. It remains untouched; no cursor skip or new marker was performed.
- Reviewed the Windows Agent install recovery guard: it refuses non-empty `client.keys`, so the partial-install installer is not a reconnect path for the registered endpoint. No retry or identity change occurred.
- Thêm helper HMAC chỉ đọc để xác minh key Windows hiện tại có khớp registration trên Manager hay không mà không lộ nội dung key. Kiểm thử PowerShell và cú pháp Python lồng đều PASS; chưa chạy live do cần quyền nâng cao.
- Artifact diagnostic do chủ dự án gửi vẫn chứa bản ghi định dạng PowerShell cũ; các dòng timeout TCP/1514 và IP trùng không xác nhận trạng thái key/config hiện tại. Helper mới chỉ đọc và chưa chạy trên production.
- Sửa lỗi quote của helper HMAC sau lần chạy thử: thay đoạn Python lồng bằng one-liner, parse lại thành công và xác minh lệnh SSH bằng dữ liệu công khai/dummy; chưa truy cập key thật.
- Khởi động lại UAT cô lập sau khi guard xác nhận `cyberlab_test` target; UI/API loopback đều HTTP 200. Chẩn đoán live Agent và cursor production đều chỉ đọc; chưa tạo event mới hoặc đổi trạng thái production.
- Xác minh lại guest và transport chỉ đọc: Ubuntu 24.04.5, storage đủ yêu cầu Manager, Manager active, host-only ports reachable; Agent TCP socket có nhưng API heartbeat vẫn disconnected. Không đổi VM/network/database.
- Đối chiếu bảng socket chỉ đọc host/guest: session TCP/1514 thuộc process Wazuh Agent nhưng Manager API vẫn disconnected; chưa có heartbeat PASS.

### 2026-12-24 17:37 UTC — HMAC verifier quoting fix

- Chuyển Python verifier read-only sang base64 transport qua SSH để loại bỏ lỗi quoting/parse ở lệnh owner vừa chạy.
- Regression helper và Windows Agent diagnostic PASS; thử nghiệm cùng shell envelope trên SSH pin host key với payload vô hại PASS. Chưa đọc live Manager key và chưa thay đổi Agent/Manager.
- Kết quả Agent key-match và heartbeat vẫn pending; production alert chain, source tail và acceptance không được nâng trạng thái.

### 2026-12-24 17:45 UTC — UAT responsive check và Agent state summary

- UAT `cyberlab_test` target/revision/role guard PASS trong transaction chỉ đọc. Runtime role không đọc được `alembic_version`; migration role tách biệt xác nhận revision.
- Browser login subset PASS: labels, keyboard focus, empty required validation, responsive 390px và console. Authenticated workflows chưa chạy.
- Diagnostic Agent thêm trường state status allowlisted; functional parser regression PASS. Wazuh Agent vẫn disconnected; không sửa live key/service/registration, source tail, policy, DB hoặc VM.

### 2026-12-24 17:55–18:10 UTC — NUL tail handling and anonymous UAT check

- Parser now quarantines an unterminated tail containing raw NUL bytes using only reason, range and SHA-256 metadata; the Wazuh source file remains read-only. Ordinary partial JSON remains pending.
- Parser and PostgreSQL integration regression: 71 passed; Ruff and Mypy passed. The guarded production backend restart passed the `cyberlab/public` target/process checks.
- A single metadata-only quarantine row now records the 3,835-byte NUL tail, and the healthy/no-gap cursor is at EOF. The source range, digest and file size were read back unchanged. Alerts remain 347; incidents, notifications and enabled policies remain 0.
- UAT and production health/UI checks returned HTTP 200; the unauthenticated UAT Users endpoint returned HTTP 401. Prior dated isolated role/interaction UAT remains PASS and was not repeated. The new event-specific production UI/CSV flow remains outstanding.
- The stable production NUL tail and disconnected Windows Agent remain blockers for a new genuine live event. No incident or notification was fabricated.

### 2026-12-24 18:19 UTC — Read-only continuation evidence

- Rechecked production/UAT loopback health, the already-running Wazuh guest, pinned SSH guest facts, production cursor/source alignment and Manager agent inventory without writes.
- Production cursor is healthy at EOF with zero new SFTP bytes; current snapshot remains 347 alerts, 0 incidents, 0 notifications, and 0 enabled policies. Agent 001 remains disconnected.
- Focused PowerShell HMAC-verifier and elevated diagnostic tests pass. No live key comparison or enrollment change occurred; current process is not elevated.
- Chrome activation failed after a refreshed-window retry; no browser action was performed. M07–M14 remains NOT READY; no M15, migration, VM operation, or owner acceptance was performed.

### 2026-12-24 18:31 UTC — xác nhận thời điểm policy

- Đối chiếu audit production chỉ đọc cho thấy policy ngưỡng 5 số 1 đã bị tắt lúc 2026-12-23 17:28:15 UTC, trước khi alert thật số 145 (rule 554, level 5) được tiếp nhận lúc 2026-12-24 09:23:37 UTC.
- Đã đính chính ghi chú nghiệm thu: policy đang tắt thì không dự kiến tự tạo incident/notification; kết quả này không chứng minh dịch vụ bị lỗi. Không ghi production và không bật lại policy.

### 2026-12-24 — chẩn đoán kết nối Wazuh Agent

- Kiểm tra chỉ đọc trên host: `WazuhSvc` đang chạy, cấu hình Agent parse XML và đúng phạm vi FIM; TCP/1515 kết nối được nhưng TCP/1514 thất bại. Log Agent gần nhất ghi nhận enrollment bị từ chối do IP trùng và không kết nối được Manager.
- SSH guest bằng identity đã pin xác nhận service Manager active, process `wazuh-remoted` tồn tại và có listener 1514; probe loopback TCP thất bại. `sudo -n` không có quyền, nên chưa xác minh được trạng thái daemon bằng `wazuh-control` hoặc đọc log có quyền root. Không restart service hay sửa cấu hình.

### 2026-12-24 — rà soát runner Browser UAT

- Xác nhận frontend chỉ có Node built-in tests, không có browser E2E runner hoặc dependency Playwright/Cypress/Selenium. Không cài package; Browser UAT hiện tại chưa chạy lại do CUA Chrome activation lỗi ở lần trước.

### 2026-12-24 23:34 UTC — sửa helper HMAC Agent

- Kết quả owner `KEY_MATCH=BLOCKED reason=manager_key_read` bắt nguồn từ lỗi argv của helper: script Python được truyền base64 nhưng verifier dùng nhầm base64 làm nonce, thất bại trước khi đọc `client.keys`; thông báo cũ phân loại quá rộng.
- Đã sửa wrapper loại payload base64 khỏi `sys.argv`, tách lỗi challenge khỏi lỗi đọc key, và thêm regression test kiểm tra vị trí đối số. Targeted test PASS; chưa có kết quả live HMAC mới sau sửa.

### 2026-12-24 23:38 UTC — xác minh live HMAC

- Owner chạy lại helper đã sửa; `KEY_MATCH=PASS` xác nhận Windows Agent 001/name/key khớp với Manager record. Không cần đổi key hoặc enrollment.
- Wazuh API vẫn báo Agent disconnected; host TCP/1514 thất bại, TCP/1515 kết nối được. Tiếp tục chẩn đoán chỉ đọc trạng thái `wazuh-remoted`, socket, UFW và log bằng sudo; chưa restart hoặc sửa cấu hình.
### 2026-12-25 09:13 UTC — Collector generation-gap fail-closed fix

- Corrected Collector rotation handling so a source-generation gap cannot ingest new-file history or advance the prior cursor; persisted gaps short-circuit before source reads, and batch persistence rejects gap input.
- Added isolated PostgreSQL regressions for changed generation, existing gap, and direct persistence bypass. Targeted run: 18 passed, 22 deselected; Ruff and git diff --check passed.
- Documented the unintended prior import of 7,989 authentic records (8,336 total production alerts at snapshot); preserved production rows and the Wazuh source. The guarded cursor apply remains blocked on its non-empty-data sentinel. No event, policy, migration, VM, Wazuh service, or network action occurred.
- Isolated UAT remains at /login during this browser check; no new authenticated assertion. M07–M14 is NOT READY; no M15 or merge.
### 2026-12-25 09:25 UTC — guarded Collector pause and recovery preflight

- Paused the production Collector through the target-guarded helper; API health remained 200.
- Added a distinct, read-only source-gap rebaseline preflight with exact production, checkpoint, no-pending-line and stable-EOF checks. A separate apply path changes checkpoint metadata only and preserves alerts/quarantine rows.
- Dry-run preserved 8,336 alert and 2 quarantine rows; latest EOF was 7,512,427. No apply, database row cleanup, event, policy, migration, VM or network change occurred. Fresh verified backup and owner approval remain required.
- Final verification: all 43 M07 PostgreSQL integration tests passed (one pre-existing Starlette/httpx deprecation warning); Ruff, Mypy and diff check passed.


### 2026-12-25 09:37 UTC — live state revalidation

- Verified the isolated UAT database target/revision with separate runtime and migration roles and observed the authenticated UAT Dashboard render.
- CA-verified Wazuh Manager API reports the Windows Agent active. No Manager/Agent configuration or service was changed.
- Re-ran the read-only gap-rebaseline preflight: 8,336 alerts and 2 quarantine rows preserved; READY at EOF 7,540,972 with `apply=false`. Production Collector remains disabled.
- Created a Git-ignored production backup and verified its custom-format archive list (387 entries) and SHA-256. Cursor apply, new event, incident policy, VM action and Git publish remain pending their respective owner gates.

## 2026-12-25 09:49 UTC — UAT notification check and Narrator boundary

- Xác minh bằng browser UAT rằng Notification Center mở/đóng được, live updates connected và một notification thử nghiệm còn unread; không ghi thay đổi notification.
- Ghi chính xác Narrator speech là NOT RUN: không có cửa sổ targetable và automation dừng trước khi gửi phím tới Chrome ngoài UAT.
- Collector production vẫn tắt; cursor checkpoint chưa apply; chưa tạo event mới hoặc đổi VM state. M07–M14 vẫn NOT READY, không merge và không mở M15.

## 2026-12-25 09:49 UTC — xác minh yêu cầu Wazuh 4.14

- Đối chiếu hướng dẫn chính thức Wazuh 4.14: Ubuntu 24.04 được hỗ trợ; Manager tối thiểu 2 GB RAM/2 core và cần 20 GB trống trên volume `/var/ossec` trước first start. Guest 2 vCPU/3.8 GiB và root LV 55 GiB đáp ứng baseline đã xác minh.
- Ghi nhận 4.14.12 được phát hành 21/12/2026, sau Manager/Agent 4.14.11-1 đang chạy. Không nâng cấp; release notes công khai không cung cấp ngày hết hỗ trợ cho từng patch.
- Không thay đổi Wazuh, database, VM, Collector hay network.

## 2026-12-25 11:14 UTC — xác minh cuối phiên Wazuh/UAT

- Ghi nhận production revision `20261221_03`, trạng thái dữ liệu tổng hợp, Agent 001 active và Collector cursor healthy tại EOF; production và UAT UI/API trả HTTP 200.
- Ghi nhận guest Ubuntu/Wazuh và topology: host-only inbound có bằng chứng UFW; NAT outbound vẫn là khoảng trống isolation. Không đổi network/firewall.
- Bổ sung UAT responsive 390px và keyboard Escape/focus restoration cho Notifications; không đổi unread state.
- Narrator speech và app-mediated live VM lifecycle vẫn chưa nghiệm thu; giữ trạng thái M07–M14 NOT READY.
- Không chạy migration, không thay đổi package/Wazuh/DB/cursor/policy, không bật/tắt hoặc đổi trạng thái VM.

## 2026-12-25 11:23 UTC — xác minh Agent và cursor chỉ đọc

- Preflight read-only xác nhận production `cyberlab/public`, cursor healthy/no-gap ở EOF `8,161,940`, 8.979 alerts, 1 incident, 1 notification; không có bytes sau cursor.
- CA-verified Manager API trả Agent 001 active; pinned SSH xác nhận Manager 4.14.11-1 và alert SFTP mount read-only.
- Không tạo marker/policy, không migrate hoặc thay đổi database, Wazuh, network hay VM. Alert tăng thêm chưa được phân loại là FIM.
- Ghi lại headroom của host: 15,19 GiB RAM nhìn thấy, 2,71 GiB trống, CPU load 43%, D: còn 111,04 GiB. Không khởi động thêm VM Wazuh 5.0 vì thiếu RAM trống theo mức tối thiểu 8 GB.
- Read-only follow-up xác nhận Collector production tự bắt kịp hai source records và cursor về EOF; 12 alert mới nhất là PAM/SSH authentication/session events, không phải service status hoặc FIM. Không tạo FIM event/policy mới.
## 2026-12-25 17:34 UTC — cập nhật bằng chứng Manager và UAT

- Ghi nhận ảnh owner gửi: Manager active sau restart; 1514 nghe trên host-only; UFW deny inbound mặc định và giới hạn 22/55000/1514/1515 theo host-only trên ens193. Không sửa firewall/listener.
- Ghi nhận Dashboard UAT hiện thấy 5 VM và 5 asset đã link trong `cyberlab_test`; không coi là inventory production.
- Narrator, lifecycle qua ứng dụng theo VM/action cụ thể và owner acceptance vẫn mở; M07–M14 chưa READY, M15 chưa mở.
## 2026-12-25 17:38 UTC — xác minh guest và Agent

- SSH pin, Ubuntu 24.04.5, volume 54 GiB với 43 GiB trống, Manager active/zero restarts và Agent 001 active đã được kiểm tra chỉ đọc; alerts mount là `ro`.
- 1514/55000 bind host-only; 1515/22 bind wildcard nhưng UFW screenshot xác nhận ingress giới hạn host-only. Route mặc định vẫn NAT và outbound allow, nên chưa xác nhận cô lập egress.
- Không thay đổi DB, service, mạng hoặc VM. Narrator, lifecycle action cụ thể và owner acceptance còn mở.
- Điều kiện goal hiện hành cho guest start là 3 mẫu host liên tiếp ≥4 GiB trống; Dashboard chỉ cho một reading khoảng 2.6 GB nên chưa đạt, không khởi động guest.
## 2026-12-25 17:43 UTC — rà soát version Wazuh

- Official docs list 4.14.12 after installed 4.14.11; 5.0.0 requires Indexer-backed new deployment and Manager minimum 8 GB/4 cores. Không nâng cấp/cài thêm.
- Wazuh 4.14.12 changes authd default cipher, but existing configuration persists. Current `<ciphers>` requires sudo read and remains NOT VERIFIED; no config change.

## 2026-12-25 17:49 UTC — Browser UAT attempt interrupted

- UAT UI/API listeners are bound to loopback (`5177`/`8014`); UI root and health returned HTTP 200. A separate read-only guard verified the configured test target `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback server and non-superuser migration role. No UAT page was loaded.
- Computer Use was stopped by physical Escape while preparing an isolated UAT tab, before the UAT URL loaded. No login, form submission, application action, or new UAT assertion occurred. Existing dated PASS evidence remains unchanged.
- Narrator speech, owner-selected app-mediated VM lifecycle, and owner acceptance remain open; M15 remains unopened.

## 2026-12-25 17:56 UTC — host lifecycle gate

- Read-only samples show 1.26/1.21/1.18 GiB RAM available, 42/50/68% CPU and 110.9 GiB free on D:. VMware has only the already-running Wazuh guest; VirtualBox has no running guests.
- The 4 GiB × 3 guest-start gate is not met. No VM action was issued; lifecycle UAT remains open.

## 2026-12-25 18:00 UTC — production Wazuh refresh

- Read-only checks confirm DB revision `20261221_03`, production health 200, Agent 001 active, and cursor healthy/no-gap at EOF with no new source bytes. No production write/event or VM action.

## 2026-12-25 18:04 UTC — app/resource gate recheck

- Production and isolated UAT UI/API endpoints returned HTTP 200 on loopback. Three host samples showed 0.88/1.02/1.02 GiB available; the ≥4 GiB VM-start gate remains unmet. VMware lists only the already-running Wazuh guest; VirtualBox has no running VM. No VM action was issued.

## 2026-12-25 18:10 UTC — owner Narrator observation

- Owner reports Narrator spoke a label and Escape returned focus to Notifications on UAT. Exact spoken strings remain unverified; no application or production state changed.

## 2026-12-25 18:12 UTC — Wazuh cipher access check

- Pinned non-sudo guest read of the Manager `<ciphers>` setting was denied by file ACL; no Wazuh file or permission was changed. Interactive sudo remains necessary to verify the value.
## 2026-12-27 — Simulation evidence chronology

- Correlated Simulation results now use the earliest confirmed Wazuh event, regardless of confirmation order.
- Simulation API responses expose each linked alert's first persisted notification timestamp. The UI renders the stored session/alert/notification/link timeline and polls suggestions for running sessions every 30 seconds while keeping explicit confirmation; polling is cancelled on unmount/terminal state.
- Added regressions for reverse link order, per-alert notification timing, timeline ordering, and manual evidence without a source timestamp.
- Verification: isolated PostgreSQL Simulation integration 1/1 and full backend suite 192 passed + 13 subtests; frontend suite 64/64; ESLint, strict full frontend typecheck, production build (1,621 modules), Ruff across backend `app`/`tests`, and MyPy across 95 source files all PASS. One upstream Starlette/httpx deprecation warning remains. Final staged review covered 15 intended paths; whitespace, credential, generated-artifact and secret scans passed.

## 2026-12-27 — VMware graceful restart reliability

- Increased the bounded hypervisor lifecycle command timeout to 90 seconds (runner ceiling 120 seconds) after an owner-approved real VMware graceful shutdown needed longer than the previous 30-second bound. Increased the VM job lease to 300 seconds to cover the two-command graceful restart envelope and state verification.
- Added regression guards for timeout and lease bounds. M04 44/44, focused PostgreSQL M05 4/4, full backend 194 + 13 subtests, Ruff and MyPy passed. Controlled backend/frontend restart passed health/UI readiness. Live Admin UI verification then passed Start (`aac74526`, 13.9s), graceful Restart (`31f2dc49`, 47.6s), and graceful Shut down (`677a451f`, 41.8s), with provider state and audit records verified. Only the selected Ubuntu VM was affected. The prior uncertain job was not replayed.
- At 18:20 UTC, Wazuh ingest was blocked because the Manager VM was off and its SFTP source timed out. This was resolved by starting only the previously approved VM; details and fresh evidence follow below.

## 2026-12-27 18:26 UTC — production Wazuh ingest restored

- Started only the previously approved `CyberLab-Wazuh` guest with the verified VMware CLI/VMX. Manager 4.14.11 and Windows Agent 001 are active; the host-initiated read-only Collector is healthy at EOF with no gap.
- One benign, genuine FIM marker produced production Alert `9053` (rule 554, level 5), confirmed in PostgreSQL and the production Alerts page. The marker remains in the approved test directory to avoid a delete alert.
- Policies remain disabled; no automatic incident or notification was created for this new event. Existing event `8521` retains its prior end-to-end incident/notification/audit/CSV PASS evidence. No migration, network change, Wazuh upgrade, or other VM operation occurred.

## 2026-12-27 18:31 UTC — provider and alert views aligned

- Production Admin `Refresh providers` now persists the exact VMware running-list observation for `CyberLab-Wazuh`; its UI state is `Running` and lifecycle actions are available. `inventory.sync` audit is successful.
- Confirmed all five production VM records remain linked to assets. No additional VM power operation was performed.
- Alert `9053` remains a genuine medium FIM alert with no incident/notification while policies are disabled. Two unread notification items predate it and were left unread; the earlier Alert `8521` downstream chain remains the full incident/notification/CSV example.

## 2026-12-27 18:43 UTC — VirtualBox saved-state resume fixed and verified

- VirtualBox distinguishes paused VMs from VMs restored from a saved state. The adapter now uses `controlvm <uuid> resume` only for `paused`, and `startvm <uuid> --type gui` for a `saved` VM; the existing transition guard still prevents resume from other states.
- Added regressions for both command paths. The M04 hypervisor suite passed 46/46 and Ruff passed. Restarted only project-tracked production Backend/Frontend processes; `scripts/start.ps1` passed the guarded production database check and loopback UI/API readiness.
- In the Admin UI, the previously failed incomplete-inventory attempt remained recorded and was not replayed. After a fresh provider refresh, one new Resume job `ef40994a` succeeded `suspended → running` in 25.9 seconds. The provider observation and `vm.job.complete` audit both confirm Running. Kali remains running for the owner’s manual lab work; no other VM was changed.
- Read-only VM configuration shows Kali has VirtualBox host-only plus NAT, while Metasploitable2 has VMware NAT plus a private LAN Segment. These VMs do not share a confirmed isolated segment, and NAT egress is enabled. No target VM, attack, route, firewall, or network setting was changed.
- Final backend regression after this correction: 196 tests and 13 subtests passed; MyPy passed across 95 source files. One existing Starlette/httpx deprecation warning remains.
## 2026-12-28 — đồng bộ trạng thái P0 M00–M14

- Cập nhật lại bằng chứng live hiện hành: 5 VM/5 asset links, lifecycle VM qua UI đã được xác minh trên VMware và VirtualBox; Wazuh Windows Agent/FIM pipeline đã có alert thật với downstream evidence đã phân loại theo từng alert.
- Ghi rõ blocker lab còn lại: Ubuntu target chưa có Agent, Kali và target nằm trên hai host-only segment khác nhau; không có thử nghiệm Kali→target hoặc claim simulation live. Không thay source, production DB, firewall, Wazuh config hay VM power state trong lần cập nhật này.
- Chốt contract notification incident theo role hiện hữu: chỉ Admin/Analyst đang active, tôn trọng ngưỡng severity từng người; không phát tán cho Operator/Viewer. Test PostgreSQL recipient hiện có chứng minh tập nhận này.
## 2026-12-28 — nối điều hướng audit với Alert và Incident

- Audit API hỗ trợ exact entity ID; UI lọc entity bảo mật từ URL, liên kết audit rows trở lại Alert/Incident và cho phép mở lịch sử audit từ hai trang khi user có permission.
- Kiểm thử PostgreSQL cô lập và frontend mục tiêu PASS; runtime loopback đã đồng bộ. Không cần migration.
## 2027-01-02 — tạo incident trực tiếp từ alert

- Alert detail cho phép user có `incidents:manage` mở form incident đã điền Alert ID; API create lưu alert association và audit trong cùng giao dịch. Form kiểm tra ID trước khi gửi.
- Regression: PostgreSQL cô lập 1/1, frontend 67/67, lint/typecheck/build PASS. Admin Browser UAT trên `cyberlab_test` tạo Incident #2 từ Alert #2408 và xác minh audit. Không migration hoặc ghi production DB.

## 2027-01-02 — kiểm tra khả dụng Wazuh guest

- Kiểm tra chỉ đọc cho thấy `CyberLab-Wazuh` chưa có trong `vmrun list`, TCP/22 và TCP/1514 không reachable. Script start đã chặn tại yêu cầu Administrator trước khi tác động; không có VM, mạng, dịch vụ hoặc database nào được thay đổi.

## 2027-01-02 — khôi phục Wazuh và khoanh vùng SFTP

- Khởi động đúng guest Wazuh đã được duyệt; Agent 001 active và các cổng host-only reachable. Tạm dừng Collector bằng helper có target guard; xác minh DB production loopback và health `ok`.
- Cursor/SFTP vẫn **BLOCKED** vì read-only bind mount inactive và `alerts.json` chưa thấy. Giữ nguyên cursor, không bật Collector lại và không ghi alert/incident.

## 2027-01-02 03:25 UTC — khôi phục source Wazuh và alert FIM thật

- Owner đã bật one-time read-only bind mount tới `alerts.json`; giữ `UnitFileState=disabled`. Cursor gap preflight và apply PASS trên production target, bảo toàn 9.067 alert/2 quarantine, không nhập lịch sử; apply dưới advisory lock.
- Bật lại Collector có DB target guard. Health `ok`; cursor healthy/no-gap ở EOF. Production alert count đạt 9.087 sau khi nhập dữ liệu thật mới.
- Marker lành tính duy nhất tạo alert FIM thật `9081` từ Windows Agent `001`, rule `554`, level 5. Policy level-5 tự động tạo incident đã được owner phê duyệt trước nhưng chưa bật vì production browser chưa có session Admin; do vậy chưa có incident/notification mới cho `9081`. Dashboard/CSV production click-through chưa xác minh; evidence cũ của alert `8521` vẫn riêng.
- Không migrate DB, không xóa/sửa `alerts.json`, không thay Wazuh/network/VM, không tạo fixture. M07–M14 vẫn chờ nghiệm thu; M15 chưa mở.

## 2027-01-02 05:26 UTC — final regression evidence

- Backend full PostgreSQL suite: 212 passed and 13 subtests passed; Ruff and MyPy (96 source files) passed.
- Frontend: 70/70 tests, ESLint, whole-project TypeScript check and production build (1,622 modules) passed.
- No source/runtime changes were made by the regression. Wazuh source visibility remains blocked because the approved SFTP bind mount needs interactive Ubuntu sudo; no cursor or production event mutation was attempted.

## 2027-01-02 21:36 +07 — complete one genuine production FIM chain

- Owner enabled the approved read-only Wazuh alerts mount. Guarded cursor recovery preserved existing alert/quarantine rows, skipped old source history, and allowed the production Collector to resume healthy.
- One benign Windows FIM marker produced live Alert 9095. The approved temporary level-5 policy generated linked Incident #3 and its Admin notification; the policy was disabled immediately afterward.
- Verified production Dashboard, incident link, auto-create audit and filtered CSV exports. Alerts CSV contains Alert 9095 in 43 rows and omits raw JSON; the incidents CSV contains Incident #3. Collector remains enabled. No database migration, historical import, alert-source edit/delete, network change or extra VM action.
- M07–M14 remains NOT READY for owner acceptance because Kali-to-target isolation/real Simulation evidence and exact Narrator speech evidence are still open.

## 2027-01-03 01:09 +07 — fix alert triage and notification refresh

- PostgreSQL alert triage now locks only the alert row, avoiding `FOR UPDATE` against the nullable eager-loaded Agent join. Added a PostgreSQL regression for successful triage, duplicate conflict and audit.
- Notification refresh now queues a follow-up reconciliation when a WebSocket event arrives during an in-flight REST load. The panel explains that standalone alerts do not create notifications without an incident.
- Verification: backend PostgreSQL integration 50/50, frontend 71/71, Ruff, MyPy, ESLint, typecheck and production build PASS.
- Production backend restart remains pending because automatic command review blocked the restart command before execution. No production alert, policy, incident or notification was changed.
