# Điểm tiếp tục — M00–M14 MVP Gap Closure

**Cập nhật:** 2026-12-21 08:05 UTC. Không tạo M15.

**Tiếp tục:** 2026-12-20 20:47 UTC. Current-source role retest trên `5175/8012` dừng trước login vì Windows desktop đang khóa. Health API trả 200; schema tạm `cyberlab_test` ở revision `20261221_02` và hai process được dọn đúng target guard. Không có Operator/Viewer UI assertions mới; cần unlock desktop để tiếp tục.

## Trạng thái mới nhất

- Latest preflight 08:05 UTC: production `cyberlab` vẫn `20261219_02`; local head `20261221_03`; bảy relation mới và `assets.group_id` chưa có. Snapshot exact row counts/privileges được lưu local ignored, không đọc payload.
- Host RAM 4.31/15.19 GiB, dưới guest gate 6 GiB. Production backup đã verified tại private `%LOCALAPPDATA%\CyberLab\backups`, SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`, 320 TOC entries, data stream-to-NUL PASS. `logs\backups` không dùng.
- Production source vẫn cũ trên 5173/8000; test services 5174/8011 được giữ. PID tracker khớp process production; không restart/migrate.
- Working tree 93 candidate paths, 0 staged. HEAD `2829c978` = `origin/main`; remote `feature/final-live-integration` chưa tồn tại. Approval 17-file push đã hoàn thành trên M07, nhưng diff hiện tại cần exact review/approval riêng. Không commit/push.

- M03 và M04–M06 vẫn `ACCEPTED`; M07–M10 và M11–M14 chưa owner-accepted. Không mở lại các baseline đã được nghiệm thu.
- Software gaps GAP-01–09 hiện có implementation và automated evidence; GAP-09 chỉ bao phủ metadata/software, không phải genuine Wazuh event chain. GAP-12 chỉ partial cho browser/accessibility.
- Working-tree Alembic có một head `20261221_03`; production `cyberlab` vẫn `20261219_02`. Bảy relation mới cùng `assets.group_id` và restart constraint chưa được production migrate. Không có production write.
- Backend 167 passed + 13 subtests; frontend 60/60; strict typecheck, lint, build (1,619 modules), Ruff, MyPy (94 files) PASS. Compileall mặc định bị WinError 5 khi thay `.pyc` trong `__pycache__`; cache-prefix workaround PASS. `db_migrate --target test` nâng schema tạm trong `cyberlab_test` tới head `20261221_03` rồi cleanup PASS. Còn một Starlette/httpx deprecation warning.
- Read-only host sample 21:51:25 UTC: RAM trống 5.50/15.19 GiB, CPU 10.5/5.9/0.9% (mean 5.8%), D: 127.63 GiB. VMware và VirtualBox running lists rỗng; Wazuh service 0. Guest chưa start vì dưới 6 GiB.
- UI/API hiện tại trên 5173/8000 và 5174/8011 trả HTTP 200, nhưng backend routes chưa khớp source mới; không restart process đang sử dụng.
- Tài liệu Wazuh được rà lại: 4.14.11 là bản vá 4.x mới nhất được liệt kê, khớp nhánh collector hiện tại; 5.0 cần Indexer credentials/certificates và không phải bản thay thế trực tiếp. Topology 4.14 không Filebeat/Indexer chưa được xác nhận.
- Host snapshot 22:11 UTC: RAM trống 5.62/15.19 GiB; CPU mẫu 2.2%, 10.5%, 4.7% (mean 5.8%); D: còn 127.62 GiB; hai hypervisor không có VM running, Wazuh service 0. Guest-start threshold 6 GiB chưa đạt; không bật guest.
- Recheck chỉ đọc 23:01 UTC: RAM trống 5.90/15.19 GiB, PostgreSQL Running, UI 5173/5174 và API 8000/8011 trả 200 qua loopback, không có Wazuh Windows service, VMware/VirtualBox running lists rỗng. Guest vẫn dưới ngưỡng 6 GiB.
- Recheck tài nguyên/liveness 23:12 UTC: 5.87/15.19 GiB RAM trống, CPU mean 2.6% qua ba mẫu một giây, C: 22.50 GiB/D: 127.62 GiB; PostgreSQL Running; UI/API checks vẫn 200. Chưa đủ guest-start headroom.
- Recheck 2026-12-21 07:37 UTC: RAM 5.70/15.19 GiB, C: 22.71 GiB/D: 127.62 GiB; PostgreSQL Running, no Wazuh service, no running VMs; all local UI/API checks 200. Both OpenAPI docs remain 66 paths and miss current-source routes. Read-only production revision query confirms `cyberlab=20261219_02`, local head `20261221_03`; `--verify-head` FAIL, no migration.
- Wazuh version gate: tài liệu 5.0 hiện hành yêu cầu tối thiểu 8 GB RAM/4 CPU cho riêng Manager; không phù hợp guest 4 GiB. Giữ 4.14.11 là ứng viên chưa được xác nhận sizing/support topology; không tải, cài hoặc đổi kết nối.
- Recheck 22:28 UTC: guarded query xác nhận `cyberlab` ở `20261219_02`, bảy relation mới và `assets.group_id` absent; local head `20261221_03`. UI 5173/5174 và API 8000/8011 trả 200; OpenAPI thiếu reset-password/networks/history. Chrome activation lỗi hai lần; không có browser input. Host RAM trống 5.43 GiB, không đủ bật guest.
- Custom secret scan 93 candidate paths: không có high-confidence secret/token/private key/machine path. Diff checks PASS; lockfile không đổi.
- Regression/migration recheck 22:39 UTC: `pytest -q --maxfail=1` 167 passed + 13 subtests, exit 0; frontend 60/60, typecheck, lint, build PASS; Ruff PASS; `mypy app` PASS trên 94 files; compileall external cache PASS; `db_migrate --target test` PASS tới `20261221_03` trong disposable schema. Không chạy migration production.
- Runtime/origin recheck 22:56 UTC: loopback listeners 5173/5174/8000/8011 active; login/health GET all 200; OpenAPI remains old (66 paths on both backends). OPTIONS from UAT origin `http://127.0.0.1:5174` to 8011 passes, but no login POST or browser input was sent. VMware/VirtualBox running lists empty; PostgreSQL 18 service Running; no Wazuh Windows service. RAM 5.91 GiB free at 22:52, below guest-start gate.

## Trạng thái được giữ nguyên

- M03 và M04–M06 vẫn `ACCEPTED` theo project owner; gap closure không mở lại các biên bản đã chốt.
- M07–M10 và M11–M14 có software evidence nhưng live/owner acceptance chưa hoàn tất.
- Git baseline: branch `feature/final-live-integration`, HEAD `2829c97818fe24d0a44c0862bfce3942f659fa77`, bằng `origin/main`; `origin/main...HEAD` là `0 0`. `origin/feature/m07-wazuh` là ancestor của HEAD.
- Working tree hiện có 93 candidate paths (70 tracked modifications, 23 untracked), 0 staged. Không có commit, push hay thay đổi Git history mới.

## Đã triển khai trong working tree

1. Dashboard/security aggregation dùng nguồn PostgreSQL `security_alerts`/`incidents`, giữ server-side permission filtering.
2. Admin password reset với Argon2id, session revocation, CSRF/Origin checks và audit redaction.
3. VM unregister chỉ archive CyberLab record, chặn active/uncertain jobs và không gọi hypervisor.
4. Historical host resource metrics với migration append-only `20261221_01`, bounded API, runtime SELECT/INSERT và opt-in sampler mặc định disabled.
5. Network/interface/IP inventory với migration `20261221_02`, PostgreSQL CIDR/INET, strict validation, `networks:manage` Admin/Operator, audit và React API integration.
6. Asset groups/tags CRUD, assign/unassign, validation, Admin-only RBAC, audit và UI; additive migration `20261221_03`.
7. Durable VM restart: graceful shutdown → fresh full provider confirmation of stopped → start → verify running. Timeout/unknown does not start or auto-replay; asset link is not required.
8. Audit UI bổ sung filters/action labels cho `network`, `network_interface`, `ip_address` sau khi Browser UAT phát hiện thiếu lựa chọn entity.

## Verification

- Backend full suite: **167 passed, 13 subtests, 0 failed**, 1 Starlette/httpx deprecation warning.
- M05 asset taxonomy/restart and M06 network PostgreSQL suites PASS on isolated schemas in `cyberlab_test`; full run above includes all.
- Frontend: **60/60 passed**, ESLint PASS, full-source strict typecheck PASS, Vite production build PASS (1,619 modules).
- Backend Ruff PASS; MyPy PASS trên 94 configured source files; latest compileall PASS với cache ngoài source.
- Alembic graph PASS: một head `20261221_03`, chain `20261219_02 → 20261221_01 → 20261221_02 → 20261221_03`.
- Historical Browser UAT before head `20261221_03`: Admin network/interface/IP create, network update, delete cancellation and audit query PASS; Analyst navigation hides Users/Roles, direct `/users` is denied, Reports/Profile are allowed. Operator/Viewer current-source routes remain NOT RUN. A later retest attempt verified health, but the Windows desktop was locked before browser navigation; the exact temporary schema and only task-created 5175/8012 services were cleaned up. Current-source UAT must be repeated after deployment; existing 5174/8011 processes were retained.
- RC r14/r6 đều stale với current source. RC r17 local đạt integrity: 411 source files + manifest, 412 archive entries, toàn bộ 411 SHA-256 khớp, 0 high-confidence secret matches. Archive được tạo trước các sửa docs-only gần nhất; source code/configuration không đổi sau khi đóng gói. Chưa clean-extract/deploy/publish; package integrity không phải live acceptance. Repackage nếu cần archive chứa đúng phiên bản reports hiện tại.
- Không import test data, chạy migration hoặc ghi application row lên production `cyberlab`; không đổi VM power state/network và không tạo alert/incident giả.

## Runtime và database

- Windows service `postgresql-x64-18` Running; listener chỉ `127.0.0.1,::1:5432`.
- Đọc trực tiếp `pg_hba.conf`: 4 active host rules; không `trust`, non-loopback rule hoặc include.
- Production `cyberlab`: PostgreSQL 18.7, revision `20261219_02`. Bảy relation mới (`resource_metrics`, `networks`, `network_interfaces`, `ip_addresses`, `asset_groups`, `asset_tags`, `asset_tag_links`), `assets.group_id` và `vm_jobs` restart constraint chưa tồn tại production.
- Runtime `cyberlab_app` không superuser/CREATEDB/CREATEROLE, không CREATE trên `public`, không UPDATE/DELETE `audit_logs`.
- Backend/frontend cũ trên 8000/5173 và UAT 8011/5174 còn hoạt động. Current-source test ports 8012/5175 không còn listener.
- Latest host/provider refresh is 2026-12-20 21:51:25 UTC: 5.50/15.19 GiB free, CPU 10.5%, 5.9%, 0.9% (mean 5.8%), D: 127.63 GiB free, VMware/VirtualBox 0 running VMs and no Wazuh Windows service. Guest remains off because RAM is below 6 GiB. GPG signature verification remains NOT RUN.

## Việc còn lại và gates

- Production migration/source deployment remain gated; live UAT must be rerun against the current source after that gate.
- Guest facts, SSH host-key, route/listener/isolation và Wazuh Manager/Agent/Collector chưa được xác minh/triển khai. Chỉ tiến hành sau guest-start headroom gate, exact target, package provenance và scoped approval.
- Genuine benign event chain tới notification/incident/audit/CSV chưa chạy; không dựng evidence giả.
- Source/runtime/database parity chưa xong. `20261221_01`/`02`/`03` chỉ được migrate trong test schema; exact production migration/backup/deployment plan cần review theo yêu cầu mới nhất.
- Browser UAT current-source còn thiếu Operator/Viewer, User CRUD và accessibility assertions. Screen-reader spoken output `NOT RUN`; test thật cần tool phù hợp.
- M07–M14 owner acceptance vẫn pending; không tự đánh dấu accepted.

## Git checkpoint

Owner đã duyệt đúng 17 file, 2 local commits và push `feature/m07-wazuh`. Đối chiếu `2b0de015..HEAD` cho đúng 17 paths; commits `5e837f3` và `406a802` đã có trên remote, tip `origin/feature/m07-wazuh=406a802`, tree bằng HEAD `2829c97`. Vì scope được duyệt đã có trên remote nên lượt hiện tại không tạo commit/push trùng. Working tree có 93 path-diffs chưa commit trên `feature/final-live-integration`, zero staged; nội dung hiện tại không phải exact diff 17-file đã duyệt (một số filenames trùng nhưng có sửa đổi mới), nên chưa stage/commit/push theo approval cũ. Không force-push, reset, rebase, tag hoặc publish secrets.

## Báo cáo

- [MVP gap register](MVP-GAP-REGISTER.md) — trạng thái từng gap và acceptance procedure.
- [Live integration results](LIVE-INTEGRATION-RESULTS.md) — PostgreSQL/runtime/host checks, Wazuh gate và migration packet.
- [Final acceptance report](FINAL-ACCEPTANCE-REPORT.md) — kết luận hiện tại `NOT READY`.
