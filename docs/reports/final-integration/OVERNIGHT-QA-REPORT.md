# Báo cáo QA cuối — CyberLab M00–M14

**Cập nhật:** 2026-12-20 01:23 ICT (UTC+7)
**Kết luận:** Phần mềm trong release candidate r14 vượt qua các kiểm tra sạch đã chạy. Hệ thống **chưa sẵn sàng nghiệm thu tích hợp cuối** vì còn các cổng UAT trình duyệt, screen reader và Wazuh/guest thật chưa có bằng chứng.

## 1. Phạm vi và ranh giới dữ liệu

Đã đối chiếu source hiện tại, tiến độ/roadmap, M07–M10 handover/test results, M11–M14 handover/tickets, Browser UAT và checkpoint Git. M00 và M03–M06 giữ trạng thái owner-accepted. Không mở lại các acceptance đó. M07–M10 và M11–M14 chưa được owner nghiệm thu; phần mềm đã triển khai không thay thế live acceptance. M12A vẫn chỉ là đề xuất tài liệu. Không bắt đầu M15.

Production database `cyberlab` chỉ được kết nối trong transaction `READ ONLY`: revision `20261219_02`; runtime role là non-superuser, không có quyền tạo database/role, và grants của `audit_logs` là SELECT/INSERT, không có UPDATE/DELETE. Snapshot số lượng đọc được: `users=3`, `audit_logs=28`, `assets=0`, `vm_jobs=2`. Không chạy migration, không import SQLite, không ghi production data.

Toàn bộ PostgreSQL integration suite chạy trên loopback `cyberlab_test`; harness xác minh tên database, loopback address, hai role khác nhau và cả hai non-superuser trước pytest. Test suite dùng schema tạm và sau đó không còn schema scratch; schema UAT `m12_test_…` được giữ nguyên. Snapshot UAT chỉ đọc sau suite: 4 users, 43 audit rows, 1 simulation session, 0 alerts, 0 incidents, 0 notifications. Không tạo tài khoản mới trong lượt này.

Không cài Wazuh, không đổi firewall/network, không start/stop/modify VM, không thực hiện Git stage/commit/push/merge/rebase/tag.

## 2. Trạng thái milestone M00–M14

| Phạm vi | Trạng thái xác minh |
|---|---|
| M00 | ACCEPTED; giữ nguyên baseline. |
| M01 | Khảo sát hạ tầng đã ghi nhận; guest routes/isolation vẫn chưa được xác minh đầy đủ theo `PROGRESS.md`. |
| M02 | Bootstrap đã hoàn thành theo ticket/progress; lần QA này chỉ chạy trên release candidate, không lặp lại milestone. |
| M03 | ACCEPTED; production PostgreSQL/auth baseline được đọc lại, không sửa. |
| M04–M06 | ACCEPTED; không mở lại. Các test adapter và regression liên quan tiếp tục chạy ở bộ suite hiện tại. Thao tác power state thật không được thực hiện. |
| M07–M10 | Software regression PASS; chưa owner-accepted. Thiếu guest/source Wazuh thật, event thật và live UAT. Không tạo alert/evidence giả. |
| M11–M14 | 29 ticket VERIFIED, 4 IMPLEMENTED, 4 BLOCKED; 112 assertion trước đó gồm 97 PASS, 15 BLOCKED, 0 FAIL, 0 NOT RUN. Browser UAT vẫn PARTIAL; owner acceptance PENDING. |
| M12A | Chỉ có roadmap/architecture proposal Prometheus/Grafana; không cài dịch vụ/exporter. |
| M15 | Chưa bắt đầu. |

Các tổng ticket/assertion là số đã đối chiếu trong `docs/reports/m11-m14/PROGRESS.md`; chúng không phải kết quả test mới của lượt này.

## 3. Kiểm thử release candidate r14

Artifact sạch được giải nén tại thư mục QA bị Git ignore. Cài đặt dependency, backend/frontend checks và build được chạy tuần tự trên máy 16 GB.

| Kiểm tra | Kết quả thực thi |
|---|---|
| Archive SHA-256 và manifest | PASS — sidecar khớp; 386/386 file trong `MANIFEST.sha256` khớp hash từng file; 0 đường dẫn traversal. |
| Exclusions archive | PASS — không có `.env`, database, dump hoặc backup. Archive được tạo trước khi tạo báo cáo này; báo cáo không nằm trong chính archive để tránh vòng lặp hash. |
| Python clean install | PASS — Python 3.14.3; cài từ `backend/requirements-dev.txt`; `pip check` không có dependency conflict. Paramiko được resolve là 5.1.0. |
| PostgreSQL backend suite | PASS — `python -m pytest -q`: **153 passed, 13 subtests passed, 0 failed/skipped**, 52.51 giây; một warning deprecation của Starlette TestClient/httpx. Target guard đã xác minh cả runtime và migration roles trên `cyberlab_test`. |
| Ruff | PASS — `python -m ruff check app migrations tests`; “All checks passed!”. |
| Mypy | PASS — `python -m mypy`; không có lỗi trong 63 source files. |
| Bytecode compilation | PASS — `python -m compileall -q app migrations tests`, cache đặt ngoài source. |
| Alembic graph | PASS — một head `20261219_02`, lịch sử nối về `20261219_01` và `20261218_03`; không có nhánh rẽ. Chỉ đọc graph, không migrate database. |
| Python vulnerability audit | PASS — `pip-audit -r resolved-requirements.txt --strict`: không tìm thấy vulnerability đã biết. |
| Frontend clean install | PASS — `npm ci --no-audit --no-fund --maxsockets=4`, 180 packages; lockfile không đổi. |
| Frontend automated tests | PASS — `npm test`: 51/51, 0 failed/skipped. Bao gồm API/session/CSRF/timeout/cancellation, dialog cancel/focus, single-flight duplicate suppression, VMware state/action gating, polling cleanup và notification reconnection. |
| Frontend full source typecheck | PASS — `npm run typecheck`; kiểm tra JavaScript/JSX và TypeScript theo cấu hình hiện có. |
| Frontend lint | PASS — `npm run lint`. |
| Production build | PASS — `npm run build`, Vite xử lý 1,618 modules. |
| npm production audit | PASS — `npm audit --omit=dev --audit-level=high`: 0 vulnerabilities. |
| Secret scan | PASS — high-confidence signatures không tìm thấy match trong 13 working-tree paths và 9,626 file của source/extract/dependency tree. Đây là pattern scan; không phải chứng nhận của Gitleaks/Trufflehog (hai executable không có sẵn). |
| Git diff checks | PASS — `git diff --check`, `git diff --cached --check`; 0 staged paths. |

### Recovery trong quá trình QA

- Initial DB target guard ở harness QA dừng trước khi chạy test vì `inet_server_addr()` trả `127.0.0.1/32`; harness chỉ chấp nhận chuỗi IP chưa chuẩn hóa. Đã sửa harness tạm để bỏ CIDR suffix, xác minh lại database/role/address, rồi mới chạy pytest. Không có thao tác database trước guard PASS; đây không phải lỗi ứng dụng.
- Một truy vấn kiểm tra UAT ban đầu dùng tên cột `is_active`; schema thực tế đặt tên `active`. Truy vấn READ ONLY được sửa và chạy lại; không có ghi dữ liệu.
- Browser launcher của môi trường từ chối tạo process (“CreateProcess … Rejected by policy”) trước khi headless Chrome chạy. Không thử né policy; không đụng 22 process Chrome sẵn có.

## 4. Database, host và dịch vụ

| Hạng mục | Kết quả |
|---|---|
| PostgreSQL Windows service | PASS theo lần kiểm tra host gần nhất: `postgresql-x64-18` Running/Automatic, PostgreSQL 18.7. |
| Binding / HBA | PASS theo kiểm tra file cấu hình chỉ đọc: listener `127.0.0.1` và `::1`; `pg_hba.conf` có 0 rule `trust`, 0 host rule ngoài loopback, không có include. |
| Runtime privilege production | PASS theo kết nối chỉ đọc: `cyberlab_app` non-superuser, không role membership/ownership, không CREATE DB/role/schema, audit append-only grants đúng. |
| Alembic production | PASS xác minh read-only: `cyberlab` ở `20261219_02`; không áp dụng revision mới. |
| Hypervisor VMware | PASS cho discovery chỉ đọc: 3 inventory entries có quan sát `stopped` dựa trên dấu hiệu cấu hình/lock/suspend; `vmrun -T ws list` cho 0 VM đang chạy. Không phát lệnh lifecycle. |
| Hypervisor VirtualBox | PASS cho discovery chỉ đọc: VBoxManage 7.2.20; 1 VM registered, 0 running. Kali được provider quan sát là `suspended`/raw state `saved`; không resume hoặc đổi power state. |
| Wazuh | BLOCKED cho live integration: không có Windows Wazuh service và cấu hình collector đang `not_configured`; version cấu hình 4.14 không có nghĩa là phần mềm đã cài. Không install hoặc tạo alert giả. |
| Local services | PASS theo lần health sample gần nhất: UI/API trên `5173`/`8000` và UAT UI/API trên `5174`/`8011` phản hồi. Health/API/UI đều trả HTTP 200 trong các lần kiểm tra đã ghi. |

Production database snapshot từ lượt đọc này không thay đổi bởi QA; không so sánh với backup để suy ra thêm tính toàn vẹn ngoài các row count đã nêu.

## 5. Security và stability review

### Dependency defect đã sửa

Python dependency audit trên candidate trước đó phát hiện Paramiko đến hết 4.0.0 bị ảnh hưởng bởi CVE-2026-44405/PYSEC-2026-2858 liên quan SHA-1 trong `rsakey.py`; advisory ghi bản bị ảnh hưởng tới 4.0.0 và bản sửa bắt đầu ở 5.0.0. Constraint trong `backend/requirements.txt` được đổi từ `paramiko>=3.5,<5.0` thành `paramiko>=5.0,<6.0`. Clean install chọn 5.1.0, full backend suite pass và audit r14 sạch. [OSV advisory](https://osv.dev/vulnerability/PYSEC-2026-2858), [Paramiko changelog](https://www.paramiko.org/changelog.html).

### Các kiểm soát được kiểm tra

- Automated/security regression bao phủ password hashing Argon2id, opaque session, cookie flags, CSRF/origin, login throttling, server-side RBAC, negative authorization, audit paths, WebSocket origin/session revalidation, notification reconnect, transaction/migration guards và adapter/job failure paths. Evidence gồm `backend/tests/test_m03_security.py`, `backend/tests/test_m07_security_postgres.py`, các M03/M04/M05/M11/M12 tests và frontend test suite.
- Source review tìm không thấy `shell=True`, `os.system`, `eval`, `pickle.loads` hoặc `dangerouslySetInnerHTML`. Subprocess hypervisor/Wazuh path dùng runner cố định, argument list, timeout và bounded output; các kiểm tra VM lifecycle dùng fake adapters. Đây không phải penetration test độc lập.
- `cyberlab` runtime grants vẫn append-only cho audit: SELECT/INSERT có, UPDATE/DELETE không.

### Findings còn mở

1. **Least privilege của test database public schema — BLOCKED.** `cyberlab_test.public` có 19 object do `cyberlab_app` sở hữu; read-only privilege query xác nhận app role có SELECT/INSERT/UPDATE/DELETE trên `public.audit_logs`. Đây là test database tồn tại sẵn, không phải schema scratch của suite. Không đổi ownership/grants trong QA chỉ đọc; việc sửa cần người có quyền sở hữu DB/table và đánh giá dữ liệu hiện hữu. Finding này không phản ánh grants của production `cyberlab`, đã kiểm tra riêng và PASS.
2. **Auth session retention — RISK.** Expired/revoked session rows không được dọn bởi application worker hiện tại; chúng không còn hợp lệ để xác thực nhưng sẽ tích lũy. Chưa thêm job hay migration vì cần retention policy, quyền xóa có kiểm soát và test trên PostgreSQL.
3. **Deprecation warning — MAINTENANCE.** Starlette TestClient cảnh báo cách tích hợp `httpx` hiện tại sẽ bị deprecated; toàn bộ tests vẫn pass. Chưa đổi test transport vì thay đổi dependency/API test harness ngoài việc cần để sửa advisory.
4. **Screen-reader conformance — NOT RUN.** Không có công cụ nghe/thu âm screen reader được điều khiển trong phiên QA này. Automated accessible-name/dialog tests không thay thế nghe Narrator thực tế.
5. **Browser visual end-to-end mới — BLOCKED.** Browser process cô lập bị execution policy từ chối tạo; không kiểm tra UI mới trong lượt QA này. Kết quả browser đã có trước đó được giữ ở `docs/reports/m11-m14/BROWSER-UAT.md` và vẫn được ghi là PARTIAL.

## 6. Browser UAT và live acceptance

UAT browser trước đó đã có bằng chứng cho login/logout/session, Admin/Analyst/Operator/Viewer, sampled UI/API RBAC, role matrix, CSV header-only khi inventory trống, notification empty state, metadata-only simulation và một số safeguard. Xem `docs/reports/m11-m14/BROWSER-UAT.md`; không nâng các phần PARTIAL/NOT RUN thành PASS.

Headless browser độc lập trong lượt này bị chặn trước khi tạo process. Không thể báo cáo một browser run mới. Các bước còn lại cho owner:

1. Dùng UAT loopback `http://127.0.0.1:5174/login` khi backend/frontend test (`8011`/`5174`) còn chạy; đăng nhập lần lượt bằng các tài khoản UAT đã có, không tạo account mới nếu không cần.
2. Trong Chrome DevTools Device Emulation đặt viewport chính xác **390 × 844 CSS px**; kiểm tra Dashboard, Users/Roles theo quyền, Reports/CSV, Notifications, Simulations, bảng, form và dialog không tràn ngang.
3. Dùng keyboard-only đi qua navigation/form/dialog; thử Escape/Cancel, focus return, protected routes, session persistence, double-submit guard và disable/enable confirm. Những thao tác ghi chỉ trên schema UAT.
4. Mở Windows Narrator hoặc screen reader phù hợp, xác nhận nav names, dialog title/description, status/empty/loading/error announcements và focus order. Ghi kết quả nghe thực tế.
5. M07–M10 live gate: chỉ sau khi có Wazuh Manager/Agent thật, guest được phép kiểm tra và event benign được xác nhận; theo luồng host-initiated read-only collector. Không hand-insert alert hoặc notification.
6. Không chạy VM lifecycle thực trong bước trên. Nếu cần kiểm chứng thao tác CyberLab → hypervisor trên VM thật, thực hiện riêng trong owner acceptance sau khi chọn đúng VM và đồng ý rõ thao tác/power transition.

## 7. Hiệu năng và tài nguyên

- Máy: 16 GB RAM vật lý; CIM báo 15.19 GiB visible. Mức RAM trống ghi nhận cuối: **4.45 → 4.40 GiB**; không xuống dưới ngưỡng 2 GiB. D: còn **127.6 GiB**.
- CPU trung bình **3.3%** qua 3 mẫu cách nhau 1 giây. Bốn process giữ listener CyberLab dùng tổng working set khoảng **208.2 MiB**. Không dừng process nào, không can thiệp Windows Defender.
- Sample loopback trước đó (20 request cho mỗi endpoint, liveness/static response, không phải load test): API `8000` p50 3.16 ms / p95 3.42 ms / max 28.68 ms; API `8011` p50 3.19 / p95 3.78 / max 34.65 ms; UI `5173` p50 2.78 / p95 3.76 / max 16.29 ms; UI `5174` p50 2.77 / p95 3.75 / max 33.60 ms. Tất cả HTTP 200.
- `npm ci`, backend suite, typecheck/lint/build chạy tuần tự. Không khởi động VM hoặc Wazuh workload để đo RAM.

## 8. Release candidate và Git checkpoint

- **Artifact:** `logs/releases/cyberlab-m11-m14-rc-20261219-r14.zip` (local, Git ignored).
- **SHA-256:** `4f8655955c3cf9b2cfa0ed870adebd1807f088dca92b7bd7682baeaefd79259d`.
- Manifest nội bộ: 386 entries; toàn bộ hash khớp; không có `.env`, DB/dump/backup hoặc path traversal. Candidate được tạo sau Paramiko fix và trước report này. Report không nằm trong archive.
- **Branch:** `feature/m07-wazuh`; HEAD `2b0de0152915dfd28a9f9b8ce2286cf71a2812d9` (`feat: implement CyberLab M07-M14 software milestones`). Ancestry hiện có: `origin/main` ahead 4, local branch ahead 1 từ merge-base. Không fetch/reconcile để tránh thay đổi trạng thái ngoài phạm vi.
- Không có staged files. `git diff --check` và cached check PASS. Có thay đổi source/docs chưa commit từ UAT và hardening; không commit/push vì chưa có phê duyệt cho Git publication sau các thay đổi này và branch đang lệch so với `origin/main`. Không merge, reset, rebase, force-push hoặc tag.

## 9. Khuyến nghị cuối

**Software release candidate r14: PASS cho các suite cô lập đã thực thi.** **Final system acceptance: NOT READY.** Trước khi owner chấp nhận M07–M14, ưu tiên: (P0) Browser UAT 390 px/keyboard/dialog/screen reader; (P0) xác lập nguồn Wazuh thật và guest/source acceptance, không tạo evidence giả; (P1) xử lý ownership/grants của `cyberlab_test.public.audit_logs` trong cửa sổ bảo trì test DB; (P1) quyết định retention policy cho auth sessions; (P2) cập nhật test harness khỏi `httpx` deprecation; (P2) review/reconcile Git branch trước khi publish. M03–M06 vẫn accepted; không triển khai M15.
