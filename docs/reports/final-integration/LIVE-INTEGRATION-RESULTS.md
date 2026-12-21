# Kết quả tích hợp hạ tầng live

**Cập nhật cuối:** 2026-12-21 08:05 UTC
**Kết luận:** Các kiểm tra read-only của host và PostgreSQL đạt; isolated current-source Admin network UAT và Analyst authorization sample đã PASS. Production source/schema chưa đồng bộ. Wazuh và genuine alert pipeline chưa chạy. Current-source Operator/Viewer retest dừng trước login vì Windows desktop khóa. Không có production migration, alert, incident, notification, simulation, VM power-state hoặc host/guest network mutation. Schema tạm dùng trong lượt retest mới đã được guard-drop trong `cyberlab_test`.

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
