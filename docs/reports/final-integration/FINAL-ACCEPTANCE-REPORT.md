# Báo cáo nghiệm thu cuối M00–M14

**Ngày:** 2026-12-21 08:05 UTC
**Khuyến nghị:** **NOT READY**
**Owner acceptance:** M03 và M04–M06 giữ `ACCEPTED`; M07–M10 và M11–M14 vẫn `PENDING`. Báo cáo này không tự nghiệm thu milestone.

## Tóm tắt

Working tree đã khép GAP-04 VM restart và GAP-05 asset groups/tags ở software layer trong schema PostgreSQL test cô lập. Lần regression gần nhất: backend **167 passed + 13 subtests**, frontend **60/60**, strict full-source typecheck, lint, production build (1,619 modules), Ruff, MyPy 94 source files và migration `--target test` lên head `20261221_03` đều PASS; còn một Starlette/httpx deprecation warning. Compileall mặc định bị Windows WinError 5 khi replace bytecode hiện có, nhưng compileall với cache ngoài source PASS. Production `cyberlab` vẫn `20261219_02`, chưa có bảy relation mới, cột `assets.group_id` hoặc constraint restart. RC r14/r6 và r15-final cũ. RC r17 local đã được đóng gói với 411 source files, manifest 411 hash và 0 custom high-confidence secret matches; tất cả hash trong archive khớp. Sau khi đóng gói có chỉnh sửa docs-only trong báo cáo tích hợp, nên r17 chưa chứa bản cuối các báo cáo đó; source code/configuration không đổi. GET/OPTIONS live probes trên 5173/5174/8000/8011 trả 200; API runtime vẫn thiếu current-source routes. RAM host ở lần đo mới nhất còn 4.31/15.19 GiB, dưới ngưỡng khởi động guest 6 GiB. Wazuh 5.0 yêu cầu tối thiểu 8 GiB/4 CPU cho riêng Manager; 4.14.11 chỉ là candidate chưa có sizing Manager-only công bố. Guest OS/resources/isolation chưa xác minh và chưa có genuine event chain. Browser UAT current-source còn thiếu một số role/accessibility assertions. Các cổng production migration, service deployment, guest/Wazuh, real VM lifecycle và owner acceptance vẫn mở. Hệ thống chưa đủ điều kiện live-ready hoặc final acceptance.
## Recheck chỉ đọc hiện tại — 2026-12-21 08:05 UTC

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

Phần mềm được kiểm tra đạt nhưng dự án **NOT READY FOR FINAL ACCEPTANCE** vì source chưa đồng bộ vào runtime, migration sản xuất đang chờ phê duyệt, live Wazuh/alert pipeline chưa có bằng chứng và owner acceptance M07–M14 còn pending. Danh sách từng gap ở [MVP-GAP-REGISTER.md](MVP-GAP-REGISTER.md); kiểm tra host ở [LIVE-INTEGRATION-RESULTS.md](LIVE-INTEGRATION-RESULTS.md); điểm tiếp tục ở [RESUME.md](RESUME.md).
