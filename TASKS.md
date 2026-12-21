# CyberLab Manager — Milestone Task Plan

Kế hoạch này bám theo CyberLab Specification v2.0 trong `docs/architecture/project-structure.md` và `docs/09-roadmap.md`. Mỗi milestone chạy trên branch riêng. Chỉ thực hiện milestone vừa được người dùng phê duyệt; sau nghiệm thu phải dừng.

**Checkpoint hiện tại 2026-12-21 08:05 UTC:** production `cyberlab` remains at `20261219_02`; source head `20261221_03`. Backup production định dạng custom đã được xác minh trong the ACL-restricted `%LOCALAPPDATA%\CyberLab\backups` directory (SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`, 320 TOC entries, data stream-to-NUL PASS). Backup dùng snapshot repeatable-read, read-only gồm 32 bảng/125 dòng; không migration hoặc restore database. Working tree có 93 candidate paths, 0 staged. RAM host 4.31 GiB; ngưỡng khởi động guest chưa đạt. Migration/restart và Git publication vẫn cần phê duyệt riêng.

**Historical gap-closure snapshot 2026-12-20 20:27 UTC (superseded by checkpoint below):** M03 và M04–M06 vẫn `ACCEPTED`. GAP-06 đã có slice PostgreSQL network/interface/IP CRUD, migration `20261221_02`, `networks:manage` Admin/Operator, validation CIDR/subnet, RBAC/audit và UI gọi API. Isolated Admin Browser UAT trên `cyberlab_test` tạo network/interface/IP, sửa network, hủy delete và xác minh audit; schema tạm đã xóa. Current-source Analyst UAT xác minh Users/Roles bị ẩn, direct `/users` bị từ chối, Reports/Profile được mở. Operator/Viewer current-source checks chưa chạy. Audit UI nay lọc được network/interface/IP. Backend 163 passed + 13 subtests; frontend 57/57; lint, strict typecheck, build, Ruff, MyPy 74 files, compileall và Alembic graph PASS. Production migration chưa chạy. Asset groups/tags và composite VM restart còn là gaps riêng tại thời điểm đó; M07–M14 live/owner gates còn mở. Không đổi host/guest network, production `cyberlab`, VM state hoặc Git history.

**Final integration checkpoint 2026-12-20 21:51 UTC:** M03 và M04–M06 vẫn `ACCEPTED`; M07–M10/M11–M14 chưa owner-accepted. GAP-04/05 asset groups/tags và composite VM restart đã triển khai, kiểm thử trong PostgreSQL schema cô lập, không migrate production. Working tree: 91 candidates (68 tracked modifications, 23 untracked), 0 staged; branch `feature/final-live-integration`, HEAD `2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`. Backend 167 passed + 13 subtests; frontend 60/60; strict typecheck, lint, build 1,619 modules, Ruff, MyPy 94 files, compileall, Alembic drift check, diff/secret scan PASS; một deprecation warning. Local Alembic head `20261221_03`; production `cyberlab` vẫn `20261219_02`; runtime ports trả 200 nhưng backend process chưa expose current routes. Host RAM trống 5.50/15.19 GiB, dưới guest gate 6 GiB; không có VM running/Wazuh service. Không migration, VM/network operation, fabricated alert hoặc Git write.

**Wazuh/host recheck 2026-12-20 22:11 UTC:** tài liệu chính thức xác nhận Wazuh 4.14.11 là candidate thuộc contract 4.x hiện tại; topology Manager + Agent không có Filebeat/Indexer chưa được xác nhận hỗ trợ. Wazuh 5.0 cần Indexer credentials/certificates, không phải drop-in với collector hiện tại. Host có 5.62 GiB RAM trống, CPU trung bình 5.8%, D: còn 127.62 GiB; VMware/VirtualBox 0 VM running, không có Wazuh service. Không bật guest vì dưới 6 GiB. Chưa xác minh chữ ký package hay cài phần mềm.

**Read-only integration recheck 2026-12-20 22:30 UTC:** `cyberlab` vẫn revision `20261219_02`; bảy relation mới và `assets.group_id` chưa có; `db_migrate --verify-head` từ chối vì production thấp hơn `20261221_03`. OpenAPI runtime 8000/8011 vẫn 66 routes và thiếu reset-password/networks/history. Host free RAM 5.43 GiB, dưới guest-start gate. Chrome window activation thất bại hai lần sau refresh; chưa chạy current-source browser assertions. Không có production writes, migration, VM, network hay service changes.

**Regression/migration recheck 2026-12-20 22:39 UTC:** backend 167 passed + 13 subtests; frontend 60/60; strict typecheck, lint, Vite build (1,619 modules), Ruff, MyPy 94 files và test-only Alembic migration tới `20261221_03` PASS. Compileall mặc định bị WinError 5, external `pycache_prefix` workaround PASS. `cyberlab` không bị migrate. Git approval 17 paths chưa khớp 91 current paths; chưa stage/commit/push.

**Git ancestry review cập nhật 2026-12-21 07:48 UTC (supersedes the earlier paragraph):** approval 17-file đã được thực hiện trên `origin/feature/m07-wazuh`; không áp dụng cho diff mới. HEAD bằng `origin/main` nhưng ahead 5 commits so với M07 do merge history đã có trên main. Diff hiện tại gồm 93 paths, chưa stage/commit/push và cần review/approval riêng. Nếu duyệt, dùng branch `feature/final-live-integration`; không push HEAD vào M07, merge main, force-push hoặc rewrite history.

**Runtime/host recheck 2026-12-20 22:56 UTC:** UI and health GET returned 200; UAT origin preflight for `127.0.0.1:5174` passed without login POST. Backend OpenAPI remains at 66 old paths, so current source is not deployed. PostgreSQL Running, both hypervisor running lists empty, no Wazuh service, RAM 5.91 GiB free (guest gate unmet). No VM, service, network or production data changed.

## Tổng trạng thái

**Historical host-only snapshot 2026-12-20 21:15:41 UTC:** RAM trống 5.68/15.19 GiB; CPU trung bình 14%; D: còn 127.63 GiB; VMware/VirtualBox không có VM running, không có Wazuh service. Guest-start threshold 6 GiB chưa đạt. Git ở `feature/final-live-integration`/`2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`, 71 candidate paths tại snapshot đó. Wazuh signature chưa verify; không cài Gpg4win. Snapshot mới nhất ở trên.

**Supplemental review 2026-12-20 20:47 UTC:** M03 and M04–M06 remain ACCEPTED; M07–M10 and M11–M14 remain pending owner acceptance. HEAD equals `origin/main` at `2829c97818fe24d0a44c0862bfce3942f659fa77`; branch `feature/final-live-integration`; 69 candidate paths (49 tracked, 20 untracked), 0 staged. `cyberlab` remains `20261219_02`, local Alembic head `20261221_02`; production lacks four new relations. Current-source Admin network and Analyst Browser UAT slices PASS; Operator/Viewer current-source checks remain NOT RUN because the desktop was locked before browser navigation. The exact disposable schema and task-owned 5175/8012 services were cleaned; old UAT listeners were preserved. Backend 163 tests + 13 subtests; frontend 57/57 after Audit UI fix; lint/typecheck/build/Ruff/Mypy/compileall/Alembic graph PASS with one deprecation warning. PostgreSQL loopback/HBA/runtime least privilege PASS. Wazuh/guest/live event pipeline BLOCKED. Latest RAM sample: 5.25 GiB free, CPU 34%, below guest preflight 6 GiB. RC r6 is local, integrity PASS, not deployed. Secret/path scan: 408 files, 0 credential/token/private-key and 0 user/workspace-specific path matches. No production migration, real VM power/network operation, Git write or M15.

Snapshot r14 bên dưới được giữ làm lịch sử và không mô tả working tree hiện tại.

**Snapshot r14 lịch sử — 2026-12-21 local (superseded):** M00 và M03–M06 vẫn ACCEPTED. M07–M10 và M11–M14 chưa được owner nghiệm thu; guest/Wazuh thật và spoken screen-reader UAT còn BLOCKED/PENDING. Database `cyberlab` được giữ nguyên; không import SQLite hoặc tạo alert/incident/notification/simulation giả. Snapshot lúc đó đối chiếu 112 assertion rows là 97 PASS, 15 BLOCKED, 0 FAIL/NOT RUN; 29 VERIFIED, 4 IMPLEMENTED, 4 BLOCKED. Release candidate r14 và process state được mô tả tại `docs/reports/final-integration/ENVIRONMENT-SYNC-2026-12-21.md`, nhưng báo cáo đó đã được supersede như ghi ở đầu file. Trạng thái hiện tại ở supplemental review phía trên.

**Rà soát chéo 2026-12-18 23:27 UTC:** M00 và M03–M06 vẫn được nghiệm thu. M02 clean environment/tooling từng NOT RUN đã được xác minh bổ sung bằng venv Python tạm và frontend copy cô lập. Ubuntu đã được start/soft-stop theo phạm vi read-only đã duyệt; Kali VirtualBox direct start thành công, ACPI không dừng guest nên đã dùng savestate. Kali hiện `saved` (không chạy, không poweroff) và sẽ resume lần tới. Guest login không được mở; M01/M07/M08 OS facts và network isolation vẫn BLOCKED. M07–M10 live gates, migration thật, owner UAT và Git publish còn chặn; M11 chưa bắt đầu. Rà soát test evidence chuyển M09-010 và M10-003 sang VERIFIED.

- [x] **M00 — Architecture Standardization & Documentation Synchronization:** tài liệu đã được nghiệm thu và commit `5a58d48` đã push lên `feature/m00-architecture` ngày 2026-12-17; nhánh dựa trên `origin/main`, không force-push/merge.
- [x] **M01 — Infrastructure:** hoàn tất khảo sát chỉ đọc ngày 2026-12-17; báo cáo inventory chi tiết được giữ local/ignored theo quy tắc bảo vệ dữ liệu VM.
- [x] **M02 — Project Bootstrap:** hoàn tất bootstrap trên `feature/m02-bootstrap`; commit và push đã hoàn thành.
- [x] **M03 — PostgreSQL, Authentication and Access Management:** **ACCEPTED** bởi project owner ngày 2026-12-17; giữ M03 làm baseline đã duyệt cho M04–M06. Xem `docs/acceptance/M03-acceptance-report.md`.
- [x] **M04 — Hypervisor Integration — ACCEPTED 2026-12-18:** software gate VERIFIED; latest read-only smoke found 3 VMware VMs and 1 VirtualBox VM with stopped evidence; provider inventory complete. CyberLab lifecycle acceptance remains unverified. Later diagnostics started Ubuntu once for read-only inspection and directly started Kali successfully; ACPI did not stop Kali, so it is now saved and will resume next time. The app/API lifecycle path was not invoked.
- [x] **M05 — VM and Asset Management — ACCEPTED 2026-12-18:** migrations `20261217_03` and owner-approved `20261218_01` are applied to `cyberlab`; post-migration schema, all 16 table row counts and runtime least-privilege grants were verified.
- [x] **M06 — Product UI Integration and Accessibility — ACCEPTED 2026-12-18:** full-source frontend typecheck/ESLint, 26 tests, production build (1607 modules), and isolated browser asset/dashboard workflows passed. Spoken screen-reader output and real VM lifecycle remain NOT RUN for the documented tool/safety boundaries.
- [ ] **M07–M10:** software regression remains PASS; live/owner gates remain open for guest authentication/OS/isolation, Wazuh source evidence, authenticated owner UAT and actual screen-reader speech. `cyberlab` is now at `20261219_02` after the separately recorded M11/M12 additive migration; the M07–M10 security/incident tables still contain no imported or fabricated live evidence. M07–M10 are not owner-accepted. See `docs/reports/m07-m10/OVERNIGHT-HANDOVER.md` and `TEST-RESULTS.md`.
- **M07 Wazuh/package follow-up — 2026-12-20 21:07:24 UTC:** Manager is separately installable and its connector can be disabled, but Wazuh Server guidance groups Manager + Filebeat and does not explicitly confirm a supported Filebeat-free topology. APT metadata lists amd64 4.14.11-1 as 642,427,378 bytes; signed metadata/package hash verification is NOT RUN because GPG/GPGV are unavailable. Host RAM free is 5.79 GiB, below the 6 GiB guest-start preflight. Guest facts, topology, signature and workload capacity remain BLOCKED/UNKNOWN. Evidence: `docs/reports/m07-m10/M07-PROVISIONING-GATE.md`.
- **M07–M10 resource gate update:** resumed read-only sample at 15:52:33 UTC had 2.18 GiB free and 88.1% CPU mean; it did not refresh provider/service/disk state. The margin is unstable after the 15:43 reading fell below 2 GiB, so builds and full suites remain deferred.
- **M07–M10 sequential regression update:** after a fresh 4.90 GiB preflight, backend pytest passed 144 tests + 13 subtests, 1 warning, exit 0 (74.99 s). Post-run RAM was 5.42 GiB, but three brief CPU samples were 100%; no further CPU-heavy validation started.
- **CPU resource note:** at 22:23:58 UTC free RAM was 6.29 GiB; at 22:24:39 UTC total CPU remained 100% and read-only process counters identified `MsMpEng` as the highest process. No Python/pytest process remained and nothing was stopped. Defer builds/CPU-heavy checks while this continues.
- **M07–M10 final software regression rerun:** after CPU eased (Processor(_Total) 10.9–11.4% at 22:35:58–22:36:00 UTC), isolated frontend `npm ci`, full application JS/JSX typecheck, lint, 38 tests, production build (1,612 modules), and backend full pytest all passed sequentially. Backend: 144 passed + 13 subtests, 1 deprecation warning, exit 0 in 34.97 s. Post-suite RAM 6.96 GiB, CPU 2.0%; latest provider check remains read-only with no VMs running and no Wazuh Windows service. See the M07–M10 handover.

## M00 — Architecture Standardization & Documentation Synchronization

**Branch:** `feature/m00-architecture`

**Phạm vi:** Chuẩn hóa Markdown, quy tắc Git và cấu hình editor; không đổi logic/hành vi ứng dụng, API contract, database schema hay hạ tầng thật. Chỉ chuẩn hóa whitespace trong snapshot source hiện có để kiểm tra Git sạch.

### Tasks

- [x] Đọc AGENTS, README, PROMPT, PROGRESS, TASKS hiện có và toàn bộ Markdown trong docs/ cùng tài liệu topology.
- [x] Khảo sát source tree, dependency, cấu hình, Git hiện tại và môi trường.
- [x] So khớp business requirements, API contract, database schema, security, UI, operations và roadmap; ghi rõ điểm mâu thuẫn.
- [x] Định nghĩa Backend Layered Architecture và Frontend Hybrid Feature-based Architecture trong tài liệu chuẩn.
- [x] Tạo cây thư mục đích và mô tả trách nhiệm, dependency direction, domain mapping, naming convention.
- [x] Cập nhật AGENTS.md, PROMPT.md, README.md, docs/02-architecture.md, docs/05-ui.md, docs/09-roadmap.md và tài liệu legacy liên quan.
- [x] Đánh dấu hướng dẫn Wazuh push/firewall cũ là legacy; không thay đổi endpoint code hoặc cấu hình mạng.
- [x] Tạo/cập nhật `.gitignore`, `.gitattributes`, `.editorconfig` để loại secrets, DB, log và file lab cục bộ khỏi staging mặc định.
- [x] Cập nhật quy tắc milestone branches, Conventional Commits, review/staging và không rewrite/merge trước nghiệm thu.
- [x] Hoàn tất kiểm tra liên kết, milestone IDs, đường dẫn và tham chiếu kiến trúc trên toàn bộ tài liệu.
- [x] Trước publication, xác nhận `origin/main` là commit khởi tạo `d3ad9c0`; sau đó GitHub tạo merge commit PR #1 `b380e58` với M00 làm parent. Lịch sử được giữ nguyên.
- [x] Cài GitHub CLI 2.106.1 theo user scope và hoàn tất GitHub device login; không ghi credential vào tài liệu.
- [x] Rà soát 67 file M00 không bị ignore (loại báo cáo M01 khỏi commit dự kiến); không tìm thấy private-key marker hoặc token prefix phổ biến. Xác nhận database và file cấu hình VM local được ignore.
- [x] Loại bỏ absolute path/VM UUID khỏi tài liệu chia sẻ và mẫu môi trường; bổ sung ignore cho VM config/disk/state files.
- [x] Cập nhật AGENTS.md, PROMPT.md và tài liệu dự án để áp dụng Git Workflow tự động cho các milestone tiếp theo.
- [x] Tạo `docs/development/technical-debt.md`, ghi TD-001–TD-004 và gán milestone xử lý; phân loại riêng PASS, FAIL, BLOCKED và NOT RUN.
- [x] Ghi Git identity cục bộ, đặt `feature/m00-architecture` trực tiếp trên `origin/main`, stage và rà soát 67 file M00; giữ `infrastructure/assessment.md` ở trạng thái local.
- [x] Commit và push `feature/m00-architecture` không force; xác minh M00 commits `5a58d48`/`b89de8e` trên remote.
- [x] Cập nhật CHANGELOG.md và ghi kết quả thật vào PROGRESS.md.

### Tiêu chí nghiệm thu

- [x] Cây cấu trúc Backend/Frontend khớp master prompt; không tạo hàng loạt thư mục/file source rỗng.
- [x] Tài liệu chỉ có một target architecture; source MVP cũ được ghi là trạng thái hiện tại, không phải phương án đích.
- [x] API contract `docs/04-api.md`, database schema `docs/03-database.md` và toàn bộ business scope `docs/01-product.md` được giữ nguyên.
- [x] Roadmap có M00–M14, mỗi milestone có tasks/exit criteria/dependency phù hợp và trạng thái chưa hoàn thành cho tới khi có bằng chứng.
- [x] Các xung đột topology Metasploitable2 và Wazuh push/pull được ghi rõ, không tự ý đổi địa chỉ hay cấu hình.
- [x] Markdown links và tham chiếu tài liệu kiểm tra được; Git hygiene files loại đúng local secrets/data.
- [x] Không đổi logic/hành vi ứng dụng, DB, API hoặc hạ tầng từ M00; source hiện có chỉ được chuẩn hóa whitespace cuối file.
- [x] Test/lint/type/build liên quan được ghi PASS/FAIL/BLOCKED/NOT RUN trung thực; docs validation có kết quả thực tế.
- [x] Remote history được kiểm tra; agent không force-push, rewrite hoặc merge vào `main`. PR #1 merge commit do GitHub ghi nhận có chứa feature M00.
- [x] Rà soát lại ancestry sau khi GitHub tạo merge commit PR #1 `b380e58`; feature M00 là parent branch trong lịch sử đó. Fast-forward local branch không tạo merge commit hoặc viết lại lịch sử.
- [x] Có commit M00 trên `feature/m00-architecture` dựa trên remote main và push thành công để nghiệm thu trên GitHub.

## M01 — Infrastructure

**Branch:** `feature/m01-infrastructure`
**Trạng thái:** hoàn tất khảo sát chỉ đọc ngày 2026-12-17. Báo cáo chi tiết `infrastructure/assessment.md` là local/ignored vì chứa inventory host/VM; không đưa inventory cục bộ lên Git.

- [x] Lập inventory host/hypervisor/VM và ghi nguồn, thời điểm, trạng thái xác minh trong báo cáo local.
- [x] Đối chiếu IP, virtual switch, adapter và tài nguyên theo quan sát read-only.
- [x] Tách thông tin user-provided/configured khỏi thông tin guest đã xác minh; giữ guest facts là `unverified` nếu chưa đọc trực tiếp.
- [x] Ghi hiện trạng connectivity/isolation và giới hạn; không thay đổi mạng hay VM.

**Tiêu chí nghiệm thu:** có bảng inventory/evidence trong báo cáo local; guest facts chưa xác minh được gắn `unverified`; topology conflict được giữ mở để người dùng quyết định trước M08; không có thay đổi hạ tầng.

## M02 — Project Bootstrap

**Branch:** `feature/m02-bootstrap`

- [x] Tạo quy trình chạy backend/frontend riêng, environment samples riêng và tài liệu setup Windows.
- [x] Xác minh Python 3.14.3/FastAPI/Pydantic/Uvicorn và Node/npm hiện có; không cài hoặc cập nhật dependency.
- [x] Thêm Health API công khai `GET /api/v1/health`, response chỉ `{ "status": "ok" }`.
- [x] Khóa backend/Vite vào loopback; validate host/port trước listen; proxy chỉ tới backend local.
- [x] Thêm và chạy test cho config/health.
- [ ] Kiểm tra setup từ môi trường sạch: **NOT RUN** vì không cài dependency trong M02.
- [x] Xử lý TD-001; thêm automated backend tests cho TD-003; kiểm tra compileall và ghi workaround cho TD-004.
- [x] Thực hiện read-only Wazuh OS/version compatibility research từ tài liệu chính thức và ghi conflict cần quyết định trước M07.

**Tiêu chí nghiệm thu:** hướng dẫn tái lập môi trường riêng đã có; test health trả 200 trên loopback; host sai bị từ chối; backend tests/frontend build PASS; compileall PASS khi cache được chuyển tới `.cache` (lệnh mặc định bị BLOCKED bởi WinError 5); không cài dependency hoặc thao tác VM/mạng. Kiểm tra cài đặt clean-room chưa chạy.

## M03 — Database and Authentication

**Branch:** `feature/m03-authentication`

- [x] Kiểm kê source hiện tại và phân biệt bootstrap M02, code legacy, code M03 mới, runtime hoạt động và phần chưa triển khai.
- [x] Thêm PostgreSQL schema/migration, SQLAlchemy 2.0, Psycopg 3, repositories/services, Pydantic schemas; runtime DB URL bị giới hạn loopback.
- [x] Chuyển runtime persistence khỏi SQLite; tạo importer SQLite read-only, dry-run mặc định, chỉ ghi vào database tên `_test`; không migrate database local thật.
- [x] Thêm bootstrap admin tương tác, Argon2id, session hash/expiry/revocation, CSRF/Origin, rate limit và audit authentication.
- [x] Thêm login/logout/protected routes, dashboard API, user CRUD, role-permission management, profile/password change và audit API.
- [x] Tích hợp Login, app shell, protected navigation, Overview, Users, Roles, Profile và Audit Logs với API thật; không seed dữ liệu demo.
- [x] Tắt VM lifecycle action giả; dashboard ghi rõ trạng thái VM là snapshot lưu trong DB, có thể stale.
- [x] Thêm backend unit tests, frontend API client tests và PostgreSQL integration suite chạy trên schema PostgreSQL cô lập.
- [x] Xác minh PostgreSQL 18.7 service, `listen_addresses`, `pg_hba.conf`, cổng và listener runtime; chỉ `127.0.0.1:5432`/`[::1]:5432`, không cần restart.
- [x] Tạo script provisioning local có prompt mật khẩu ẩn, chỉ tạo DB thiếu, giữ nguyên DB hiện hữu, tạo role non-superuser và ghi `.env` ignored; người dùng đã chạy thành công.
- [x] Tạo `cyberlab`, `cyberlab_test` và role `cyberlab_app` non-superuser; cả hai URL được xác minh kết nối bằng role không phải superuser.
- [x] Thêm migration `20261217_02` cấp quyền runtime theo bảng và script chuyển database hiện hữu sang owner `cyberlab_migrator` mà không drop/recreate hay đổi row data.
- [x] Sửa **BUG-M03-001**: bỏ revision hardcode, xác minh one-head linear upgrade path bằng Alembic graph; thêm test empty schema, v01→head, head idempotence, unknown/incompatible states, missing runtime role, data preservation, role grants/ownership và unsupported branches.
- [x] Tách `TEST_MIGRATION_DATABASE_URL` khỏi runtime URL; regression và integration tests chạy migrations bằng role riêng, gọi API test bằng runtime role trong schema cô lập.
- [x] Chạy migration lifecycle upgrade/downgrade/upgrade và PostgreSQL integration tests trong schema riêng trên `cyberlab_test`; 27 tests + 13 subtests PASS.
- [x] Nâng `cyberlab` từ `20261217_01` lên `20261217_02` sau khi regression suite PASS; lần chạy lại đạt no-op. Row counts trước/sau: 2 users, 11 audit rows, 0 legacy rows.
- [x] Xác minh app runtime không có quyền DDL/ownership/membership và chỉ SELECT/INSERT audit; startup guard PASS.
- [x] Kiểm thử SQLite importer trên bản sao trong `cyberlab_test`; counts và toàn bộ giá trị khớp, hash SQLite nguồn không đổi; không import vào `cyberlab`.
- [x] Khởi động API/UI; Health API trả HTTP 200 và trang Login đã mở trên browser.
- [x] Tạo first Admin qua prompt ẩn; người dùng đăng nhập thành công trên browser.
- [x] Browser: login, session persistence sau reload, Dashboard, Users listing, Roles matrix, Profile và Audit Logs tải dữ liệu PostgreSQL thật.
- [x] Browser: tạo, cập nhật và vô hiệu hóa tài khoản UI test; tài khoản được để disabled trong `cyberlab`, audit trail được giữ lại.
- [x] Browser: đổi quyền `viewer alerts:triage`, lưu và khôi phục quyền ban đầu; Audit Logs ghi nhận cả hai lần lưu.
- [x] Browser: logout quay về Login; mở trực tiếp `/profile` khi đã logout được chuyển về Login.
- [x] Browser Audit Logs trước acceptance review xác nhận bootstrap/login, user create/update/disable và role permission update; không ghi password/session token.
- [x] M03 bổ sung ESLint cho frontend và Ruff/Mypy cho backend; tại M03 chưa có TypeScript type-check vì frontend là JavaScript/JSX. M06 bổ sung strict TypeScript checkJs cho toàn bộ production JS/JSX source.
- [x] Thêm integration cases cho rate limiting, cookie flags, invalid credentials, Origin/CSRF, validation, self/last-admin protections, duplicate usernames, RBAC và session revocation.
- [ ] Browser automation final check sau hardening — **BLOCKED** do Chrome window activation thất bại hai lần; đây là trạng thái bài kiểm thử lịch sử, không phải trạng thái nghiệm thu milestone. Project owner sau đó đã nghiệm thu M03 ngày 2026-12-17; không lặp lại full M03 review.
- [x] Final staged/diff/secret review PASS; commit `5c10f7a4871d7d4e9c7d060142cd8b6e287e875a` đã push fast-forward lên `feature/m03-authentication`, remote hash đã xác minh.
- [x] Lịch sử branch M03 trước acceptance work đã commit/push; không force-push/merge main.

**Trạng thái nghiệm thu:** Project owner đã xác nhận M03 **ACCEPTED** ngày 2026-12-17. Việc áp dụng migration `20261217_03` được phê duyệt riêng sau đó; không thay đổi hay mở lại tiêu chí nghiệm thu M03.

## M04 — Hypervisor Integration

**Branch:** `feature/m04-hypervisors`

- [x] Typed adapter interfaces; fake VMware/VirtualBox contracts and state normalization.
- [x] Fixed argv, shell disabled, allowlisted executable, bounded timeout/output and per-VM action locking.
- [x] VMware state is evidence-based: listed VMs are running; a validated `.vmss` marker indicates suspended; clean validated VMX directories without lock/suspend markers support stopped; ambiguous cases remain unknown.
- [x] Authenticated read-only discovery API and protected/audited lifecycle service; provider status is displayed in the M06 VM page.
- [x] Full automated M03 regression, lint/type-check and read-only host detection; configured executable paths are local/ignored.
- [x] Latest real-provider read-only smoke after BUG-M04-002: VMware detected with three complete VMX observations, all three `stopped` with validated clean-directory evidence; VirtualBox detected with one `stopped` VM. Direct absolute-path CLI checks found zero running VMs for both providers. No names, IDs or paths were emitted; no lifecycle command ran.
- [x] Historical pre-migration checkpoint: isolated authenticated browser refresh against a temporary schema in `cyberlab_test` displayed both available providers and four host-discovered VMs, all stopped. At that checkpoint `cyberlab` was still at `20261217_03`; the later separately approved `20261218_01` migration is applied and verified below. No application-database write occurred during that earlier checkpoint.
- [ ] Real VM lifecycle acceptance — **NOT RUN**; no VM action was run. Operator review against a disposable VM remains a separate gate.
- [x] **BUG-M04-002:** corrected evidence-based VMware state detection, Start/Resume GUI mode, UI explanations, and asset-independent action availability. Regression tests and isolated browser refresh pass; latest read-only smoke found all 3 VMware records stopped from validated evidence. No real VM state changed. M04 was accepted by the project owner on 2026-12-18.
- [x] Final Git workflow: M04–M06 implementation committed as `9f5748601d6a1ca98c9ce15de5bffd21316d55a8` and pushed to `feature/m04-hypervisors`; `git ls-remote` confirmed the same remote hash. No merge, force-push, tag or history rewrite.

**Tiêu chí nghiệm thu:** fake tests cho kết quả/lỗi/timeout pass; input path/identifier nguy hiểm bị chặn; không có live VM action; trạng thái không biết được giữ unknown.

## M05 — VM and Asset Management

**Branch:** `feature/m05-vm-management`

- [x] PostgreSQL VM/provider observations, metadata, assets CRUD/archive, explicit one-to-one mapping and audit.
- [x] Durable lifecycle jobs with idempotency, per-VM serialization, authorization/freshness rechecked at CLI dispatch after provider discovery, bounded worker leases and uncertain/no-replay recovery.
- [x] Isolated migration, data preservation, runtime grants, API validation/pagination, audit and RBAC tested with a distinct non-superuser runtime role.
- [x] Latest full backend regression after local migration-credential rotation: 100 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Regression covers dispatch-time permission revocation, migration safety, asset linking, data integrity and audit.
- [x] Apply migrations to existing `cyberlab` — separate owner approvals and verified local backups; upgraded `20261217_02 -> 20261217_03 -> 20261218_01`, re-ran at head idempotently, and verified runtime least-privilege grants and existing row counts.

**Tiêu chí nghiệm thu:** contract `docs/04-api.md` được tuân thủ; action không trả thành công giả; conflict/404/422 đúng; audit đầy đủ.

## M06 — Product UI Integration and Accessibility

**Branch:** feature/m06-frontend

- [x] Reuse the existing React/Vite app; API-backed VM/provider, asset, jobs and audit pages are connected to the real API client and existing auth/RBAC shell.
- [x] Same-origin client covers session cookies, CSRF, safe errors, timeout and cancellation without mutation retries.
- [x] Frontend automated tests: 26 passed; isolated `npm ci` from the unchanged lockfile; full-source ESLint, strict JS/JSX TypeScript check (all production source, tests run separately), and 1607-module production build PASS.
- [x] Isolated browser acceptance exercised login, dashboard counts, provider refresh, create-from-VM, Asset details, unlink cancellation (association retained), Asset list and audit. Prior isolated runs cover CRUD/archive/duplicate rejection, fake-job outcomes, route normalization and 390 px keyboard behavior. No real VM action ran.
- [x] Fixed stale raw provider state after successful job completion; targeted PostgreSQL regression and browser recheck PASS.
- [x] Automated confirmation dispatch/cancel, duplicate-write suppression, polling overlap/abort/timer cleanup, session-expiry notification, JobsPage effect-cleanup contract and browser AX/keyboard assertions — PASS. Actual spoken screen-reader/native-dialog announcements are NOT RUN because no suitable audio-input tool is available; this check is conditional under the current user instruction. Details are in `docs/reports/overnight/M06-ACCEPTANCE.md`.
- [x] `npm ci` — isolated lockfile install passed (180 packages, 181 audited, 0 vulnerabilities); after correcting the local generated-dependency ACL, repo-local `npm ci --prefix frontend --no-audit --no-fund` also passed with 180 packages and no lockfile changes. Recovery and live startup evidence are in `docs/reports/overnight/RECOVERY-LOG.md` and `TEST-RESULTS.md`.
- [ ] Actual screen-reader speech/native-dialog announcement — NOT RUN (conditional); Narrator is installed, but audio capture is unsupported in this model session. No human intervention is required for the software gate. Optional manual review procedure is documented in the acceptance report.
- [x] Apply M05 migrations to existing cyberlab — PASS after separate owner approvals and verified local backups; final revision `20261218_01`; no SQLite import.
- [ ] CyberLab real VM lifecycle acceptance — NOT RUN. Direct VBoxManage Kali start succeeded, but ACPI did not stop it and a saved state was used for safe cleanup. The app/API job workflow was not invoked; the guest resumes from saved state on its next start.

**Tiêu chí nghiệm thu:** end-to-end UI/API workflows, automated checks and accessibility/manual review; project owner accepted M04–M06 on 2026-12-18. Migrations `20261217_03` and `20261218_01` are deployed to `cyberlab`. Spoken screen-reader output and real VM lifecycle remain NOT RUN; real SQLite import also remains NOT RUN and requires separate approval. These limitations do not revoke the recorded milestone acceptance.

## Supplemental M04–M06 enhancements

- [x] **ENH-M05-M06-001:** explicit VM–Asset create/link/unlink/details flows, nullable guest/resource data, atomic linking, one-to-one/RBAC/audit enforcement and migration `20261218_01` verified in isolated PostgreSQL schemas and applied to `cyberlab` after approval. All 16 table counts were preserved. Write-flow browser verification used a disposable test schema; the subsequent live authenticated Dashboard and Host Resources pages were checked read-only. Four VMs lack configured capacity metadata and are shown as Unknown. Bulk registration is deferred.
- [x] **ENH-M04-M06-002:** dashboard, VM inventory and Host Resources use canonical PostgreSQL inventory; missing resource metadata stays unknown; uncertain jobs get read-only reconciliation without replay; alerts/network/audit UX and responsive/keyboard safeguards reviewed. Latest safe backend/frontend suites and host smoke pass.
- [x] **Owner acceptance:** project owner accepted M04–M06 on 2026-12-18. Real VM power changes and real SQLite import remain NOT RUN under their separate approval boundaries. M07 had not started at the time of this acceptance; the owner later authorized the combined M07–M10 goal tracked below.

## M07 — Wazuh Deployment

**Branch:** `feature/m07-wazuh`

- [x] Nghiên cứu release/OS/dependency từ tài liệu chính thức; ghi rõ Wazuh 5.0 yêu cầu Indexer credential/cert và tối thiểu 8 GB RAM/4 CPU cho Manager.
- [x] Đo host Windows 16 GB và ghi dung lượng trống thực tế; phương án Wazuh Manager trên host/guest hiện có không đạt headroom an toàn.
- [x] Thêm cấu hình read-only Wazuh, TLS CA, SSH pinned host key, timeout/bounds; collector tắt mặc định, không có credential mẫu.
- [x] Tạo runbook/approval bundle; không cài Manager/Indexer, không thay đổi VM hoặc firewall.
- [ ] Live Manager/health gate: **BLOCKED** — chưa chọn guest OS được hỗ trợ, chưa có đủ headroom và các thao tác cài đặt/VM đang chờ phê duyệt.

**Trạng thái M07:** software integration VERIFIED; live deployment và owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M07-ACCEPTANCE.md`.

## M08 — Security Agent and Lab

**Branch:** `feature/m08-security-lab`

- [ ] Topology Metasploitable2 và isolation end-to-end: **BLOCKED** — sơ đồ/topology có mâu thuẫn; không đổi network hoặc VM.
- [x] Có kế hoạch enrollment và hướng dẫn an toàn; không tự cài agent.
- [x] PostgreSQL agent inventory, manager namespace, upsert/status, asset mapping, RBAC và UI đã triển khai, kiểm thử trong schema cô lập.
- [ ] Agent thật và benign event có timestamp/source evidence: **BLOCKED** — target/approval/source chưa sẵn sàng; không tạo alert giả.

**Trạng thái M08:** software slice VERIFIED; live proof và owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M08-ACCEPTANCE.md`.

## M09 — Security Alert Management

**Branch:** `feature/m09-security-alerts`

- [x] Collector host-initiated read-only với CA/pinned host key, least privilege, bounded polling/backoff.
- [x] PostgreSQL checkpoint, partial-line/rotation handling, quarantine metadata, size caps, stable dedup và atomic transaction.
- [x] Normalized alert API, pagination/filter/triage/RBAC; raw source evidence immutable và không lộ viewer.
- [x] Fake/test records chạy riêng trong `cyberlab_test`; không ghi fixture vào `cyberlab`.
- [x] Idempotency, rollback, recovery, parser/permission regression đã chạy.
- [ ] Real alert ingestion/manager restart evidence: **BLOCKED** — source/DB write approval còn PENDING.

**Trạng thái M09:** software slice VERIFIED; live ingestion và owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M09-ACCEPTANCE.md`.

## M10 — Incident and Policy Management

**Branch:** `feature/m10-incidents-policies`

- [x] Incident CRUD/metadata, alert link, assignment, comments, history và state transitions.
- [x] Policy threshold, idempotent auto-incident and durable notification intent (không có M11 delivery).
- [x] Analyst/admin writes, viewer safe summary, operator triage denial; audit/transaction controls.
- [x] PostgreSQL transition/duplicate/concurrency/rollback/RBAC regression tests.
- [ ] Genuine alert-to-incident owner UAT: **BLOCKED** — requires approved live source and data-writing scope.

**Trạng thái M10:** software slice VERIFIED; live end-to-end and owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M10-ACCEPTANCE.md`.

## M11 — Real-time Notifications

**Branch:** `feature/m11-notifications`

- [x] Persist notification theo user/read state/preferences; runtime chỉ có quyền cột cần thiết.
- [x] Authenticated same-origin WebSocket; Origin validation; broadcast sau commit.
- [x] Reconnect/backoff và REST reconciliation; shared frontend connection manager.
- [x] Isolated PostgreSQL tests quyền sở hữu, duplicate events, reconnect và commit ordering.
- [ ] Live alert-to-toast và owner recipient decision: **BLOCKED** — không có Wazuh service/source hoặc event thật.

**Trạng thái:** software 8 VERIFIED / 1 IMPLEMENTED; M11-010 live BLOCKED. Fixture delivery được đo riêng; không được coi là Wazuh SLA. Owner PENDING.

## M12 — System Integration

**Branch:** `feature/m12-system-integration`

- [x] Tích hợp các trang Dashboard, security/incident/policy, notifications, simulations và reports với API thật.
- [x] Filters, loading/error/empty/authorization states theo API contracts; server-side RBAC.
- [x] CSV allowlist, permission checks, 5,000-row cap, formula escaping và audit.
- [x] Simulation chỉ lưu metadata; correlation thủ công/được xác nhận, không điều khiển VM hay chạy lệnh.
- [ ] Browser visual/accessibility, keyboard/dialog và tải file thực tế: **PARTIAL** — Incognito UAT xác minh đủ bốn role, role matrix, sampled UI/API RBAC, CSV, notification empty state, session persistence, metadata-only simulation, Admin last-admin guard, form validation, duplicate-submit, disable/enable và viewport 390 CSS px trên 16 routes trong schema test. Keyboard traversal khớp 282 điểm focus trên 16 routes, menu/notification focus PASS; spoken screen-reader output còn NOT RUN. Frontend rerun 51/51 tests, lint và typecheck PASS; build PASS trước đó. Xem `docs/reports/m11-m14/BROWSER-UAT.md`.

**Trạng thái:** software 6 VERIFIED / 5 IMPLEMENTED / 1 BLOCKED. API PostgreSQL integration, frontend regression và một phần browser UAT PASS; full owner/browser acceptance còn pending. Xem `docs/reports/m11-m14/OWNER-UAT.md`. Owner PENDING.

## M13 — Testing and Optimization

**Branch:** `feature/m13-testing`

- [x] Chạy full backend/frontend suites, typecheck, lint, build; sửa lỗi type errors và npm workspace lock.
- [x] Review database role grants, API authorization, secret scan, CSV safety và limits; không phát hiện P0 software defect còn mở.
- [x] Đo 30 mẫu alert API trong test DB và 10 mẫu notification fixture commit-to-WebSocket; CPU/RAM pre/post được ghi riêng.
- [ ] Live evidence L01–L04: **BLOCKED** do chưa có guest/source/Wazuh hoặc owner-approved event.

**Trạng thái:** 7 ticket VERIFIED; M13-007 live-only BLOCKED. Owner PENDING.

## M14 — Final Delivery

**Branch:** `feature/m14-final-delivery`

- [x] Cập nhật setup/troubleshooting, kiến trúc, security, demo/report và hướng dẫn tiếng Việt.
- [x] Backup `cyberlab` được xác minh; isolated restore round-trip và API read trên schema tạm PASS.
- [x] Quét thay đổi source/docs; không staged files, không potential secret hits; release package chỉ gồm repo files được allowlist.
- [x] Chuẩn bị kế hoạch đồng bộ/rollback; chưa stage/commit/push vì chưa có phê duyệt Git cho chính xác diff hiện tại.
- [ ] Owner sign-off và live delivery M14-007: **BLOCKED/PENDING**; không merge main hoặc tạo tag.

**Trạng thái:** software 6 VERIFIED / 1 IMPLEMENTED / 0 BLOCKED theo ticket backlog; M14-007 live BLOCKED, owner PENDING. Candidate archive/manifest, isolated install/build/preview và URL runtime lịch sử tại `docs/reports/m11-m14/HANDOVER.md`; current source/runtime gap tại `docs/reports/final-integration/FINAL-ACCEPTANCE-REPORT.md`.

## Quy tắc cập nhật trạng thái

- Chỉ milestone hiện tại được chuyển sang `in progress`.
- Check task/exit criterion chỉ khi có bằng chứng; ghi PASS/FAIL/NOT RUN thực tế.
- Kết thúc milestone: cập nhật PROGRESS.md và CHANGELOG.md, báo blocker/manual steps, rồi dừng chờ nghiệm thu.
- Không stage secrets/local inventory; không push/merge milestone chưa được duyệt.
