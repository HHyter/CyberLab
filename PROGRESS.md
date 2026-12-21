# Tiến độ CyberLab Manager

## Checkpoint live hiện tại — 2026-12-21 08:05 UTC

- Production `cyberlab` được kiểm tra trong transaction read-only, vẫn revision `20261219_02`; local Alembic head `20261221_03`, bảy relation mới và `assets.group_id` chưa tồn tại. Exact row counts và privilege facts được lưu cục bộ trong file ignored; không đọc row payload và không ghi DB.
- PostgreSQL 18.7 Running; runtime role non-superuser, không membership/object ownership/schema CREATE hoặc audit UPDATE/DELETE. API ports 8000/8011 còn source cũ. Backend/frontend trên 8000/5173 khớp PID tracker; chưa restart.
- Host RAM còn 4.31/15.19 GiB, dưới ngưỡng guest-start 6 GiB. Không start VM, đổi mạng, cài Wazuh hoặc tạo alert thật.
- Backup production đã tạo trong `%LOCALAPPDATA%\CyberLab\backups` có ACL riêng; hash và 320 TOC entries đã xác minh, data stream-to-NUL PASS. Migration/deploy chưa chạy và vẫn cần approval; `logs\backups` không dùng.
- Git: `feature/final-live-integration` tại `2829c978` bằng `origin/main`, 93 candidate paths/0 staged. Approval 17-file push đã hoàn tất trước đó; diff hiện tại cần review/approval riêng. `git diff --check` và high-confidence secret scan PASS; chưa commit/push.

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
- **PASS — Frontend build:** `npm.cmd run build --prefix frontend -- --configLoader runner --outDir ..\\.cache\\m02-frontend-final-70a2c922697a4126a9bf06c32bbd3ec4 --emptyOutDir=false` — Vite 6.4.6, 1,587 modules, 3.27s. TD-001 được RESOLVED.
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

1. **Metasploitable2:** docs/02-architecture.md ghi 192.168.200.10 trên segment cô lập, còn topology ảnh và infrastructure/network-topology.md ghi 192.168.184.30 trên VMnet1. Cần người dùng quyết định trước M08; không thay đổi mạng/VM trong M00.
2. **Wazuh:** endpoint push hiện có được giữ trong source và ghi rõ là legacy. Kiến trúc đích dùng collector host-initiated/read-only theo docs/02, docs/06 và docs/07; không mở backend ra guest network.
3. **GitHub synchronization:** GitHub đã tạo merge commit PR #1 `b380e58` với feature `b89de8e` làm parent. Nhánh local được fast-forward tới commit đó để các tài liệu bổ sung tiếp tục trên lịch sử hiện hữu; agent không merge vào `main` hoặc rewrite history.

## Nhật ký

| Ngày | Milestone | Kết quả | Trở ngại / bước tiếp |
|---|---|---|---|
| 2026-12-17 | M00 — Architecture Standardization / GitHub setup | 67 file M00 đã rà soát và push; ancestry được xác minh sau merge PR #1. Tạo debt register TD-001–TD-004; mọi kiểm tra ghi đúng PASS/FAIL/BLOCKED/NOT RUN. | Topology Metasploitable2 vẫn cần quyết định trước M08; M01 chưa triển khai. |

## Cổng phê duyệt

M00 đã được nghiệm thu và publish trên `feature/m00-architecture`. Dừng tại đây chờ người dùng nghiệm thu; M01 chưa triển khai và báo cáo M01 vẫn local.
