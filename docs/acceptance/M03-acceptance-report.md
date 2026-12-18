# M03 — Báo cáo nghiệm thu cuối

**Ngày rà soát:** 2026-12-17

**Branch:** `feature/m03-authentication`

**Phạm vi:** Database & Authentication; không triển khai M04.
**Human acceptance:** **ACCEPTED** bởi project owner ngày 2026-12-17. Các trạng thái kiểm thử lịch sử bên dưới vẫn giữ nguyên; trường hợp browser automation từng BLOCKED không được đổi thành PASS. Acceptance M03 tự nó không phê duyệt migration `20261217_03`; project owner đã phê duyệt riêng migration M05 sau đó, và migration được xác minh trong báo cáo M05.

## Tóm tắt triển khai

M03 cung cấp PostgreSQL runtime, Alembic/SQLAlchemy/Psycopg, login/logout/session, protected REST routes, user CRUD, role permission management, user profile, audit, dashboard và React UI kết nối API thật. Legacy SQLite chỉ được mở read-only bởi importer; không có import vào `cyberlab`. Backend không seed/mock dữ liệu để biểu diễn trạng thái live. VM lifecycle action vẫn trả 501 trong M03.

Acceptance review bổ sung Alembic revision `20261217_02`, tách role runtime `cyberlab_app` khỏi migration owner `cyberlab_migrator`, grants theo bảng, startup guard và hardening script giữ nguyên dữ liệu. Regression BUG-M03-001 đã được sửa bằng kiểm tra revision graph; database `cyberlab` nâng từ `20261217_01` lên head sau khi toàn bộ PostgreSQL tests đạt.

## Tổng số kiểm thử

- Backend `pytest`: **27 PASS**, **13 subtests PASS**, 0 FAIL, 0 skipped; có một cảnh báo deprecation của `starlette.testclient`.
- Frontend Node tests: **4 PASS**, 0 FAIL, 0 skipped.
- Tổng automated test items được báo bởi runners: **31 PASS**, cộng **13 subtests PASS**; 0 test FAIL, 0 skip.
- Browser final acceptance tại M03: **BLOCKED** do Chrome window activation thất bại hai lần; full-repository Ruff khi đó có **7 findings** legacy. M04 đã sửa formatting findings và kiểm tra lại full backend lint PASS. Frontend TypeScript check: **NOT RUN** vì frontend dùng JavaScript/JSX.

## Ma trận yêu cầu và bằng chứng

| Requirement ID | Test Case ID | Kết quả mong đợi | Kết quả thực tế và bằng chứng | Status |
|---|---|---|---|---|
| DB-001 | TC-DB-001 | Windows service PostgreSQL 18.7 chạy. | `postgresql-x64-18` đang Running; server báo 18.7, cổng 5432. | PASS |
| DB-002 | TC-DB-002 | PostgreSQL chỉ listen loopback; `pg_hba.conf` không có `trust` tạm thời hoặc host rule ngoài loopback. | Service `postgresql-x64-18`/PostgreSQL 18.7 trả `listen_addresses=127.0.0.1,::1`; hardening preflight chạy tới bước đổi ownership, do đó các kiểm tra HBA (0 trust, 0 host rule ngoài loopback, 0 parse errors) đã qua trước lỗi revision. | PASS |
| DB-003 | TC-DB-003 | `cyberlab` và `cyberlab_test` riêng; app role không superuser/CREATEDB/CREATEROLE. | Hai database kết nối được bằng `cyberlab_app`; PostgreSQL 18.7 xác nhận `rolsuper=false`, `rolcreatedb=false`, `rolcreaterole=false`. | PASS |
| DB-004 | TC-DB-004 | Runtime role không sở hữu database/schema, không có DDL và không thể sửa/xóa audit. | Sau migration: owner database/schema `cyberlab_migrator`; `cyberlab_app` không có superuser/DDL flags, memberships, object ownership, CREATE/TEMP, hay audit UPDATE/DELETE. Audit SELECT/INSERT đều true. | PASS |
| DB-005 | TC-DB-005 | App Alembic ở head; test migration dùng database test riêng. | `cyberlab` nâng `20261217_01 -> 20261217_02`; `--target test` dùng migration role riêng và schema ngẫu nhiên trong `cyberlab_test`. Chạy `--target app` lần hai không tạo migration mới. | PASS |
| DB-006 | TC-DB-006 | PK/FK/unique/check/index, JSONB và timezone timestamps hợp lệ. | `test_m03_migration.py` xác minh 11 tables, constraint/index counts, `details_json=JSONB`, `created_at=TIMESTAMPTZ`; upgrade → downgrade base → upgrade head thành công trong schema cô lập. | PASS |
| DB-007 | TC-DB-007 | Dữ liệu ứng dụng còn nguyên và vẫn đọc được sau migration/hardening. | Row counts trước/sau: users 2, canonical audit 11, legacy VM/alert/audit 0/0/0. Test hồi quy cũng chèn record ở revision 01, nâng head rồi xác nhận giá trị còn nguyên. | PASS |
| DB-010 | TC-MIG-001–009 | Revision graph chấp nhận ancestor hợp lệ và từ chối unknown/incompatible/branched state. | 9 regression tests trong `test_m03_db_migrate_regression.py`: empty schema, v01→head, data preservation, head idempotence, unknown revision, unknown schema, missing runtime role, branch graph, effective grants/ownership/default ACLs. | PASS |
| DB-008 | TC-DB-008 | Runtime dùng PostgreSQL; SQLite chỉ là input legacy; không dùng mock thay dữ liệu thật. | Source review: application engine chỉ nhận `postgresql+psycopg`; SQLite nằm trong importer read-only và test fixture. Routes đọc từ PostgreSQL repositories; không phát hiện seed dữ liệu giả trong `cyberlab`. | PASS |
| DB-009 | TC-DB-009 | Pool giới hạn theo tài nguyên local, UTC timestamps. | `engine.py` cấu hình pool size 5, overflow 5, timeout 5s, recycle 1800s, pre-ping/connect timeout và session timezone UTC. | PASS |
| FUNC-001 | TC-FUNC-001 | Admin login thành công; lỗi login không tiết lộ account existence. | PostgreSQL integration test xác minh login hợp lệ, password/username sai đều cùng HTTP 401/message; Argon2id path chạy trên test DB. | PASS |
| FUNC-002 | TC-FUNC-002 | Logout thu hồi session và xóa cookie. | Integration test POST logout thiếu CSRF bị 403; logout hợp lệ trả 204, cookie xóa với HttpOnly/SameSite; `/auth/me` sau đó 401. | PASS |
| FUNC-003 | TC-FUNC-003 | Session tồn tại qua authenticated requests/reload và bị thu hồi khi cần. | Integration test dùng cùng cookie qua `/auth/me`, profile, CRUD; disable/password change thu hồi session. Browser reload trước acceptance đã PASS; final browser check sau hardening chưa chạy. | PASS |
| FUNC-004 | TC-FUNC-004 | Protected route chặn anonymous và role thiếu quyền. | Tests xác minh 401 cho anonymous, 403 cho viewer ở Users/Audit, viewer vẫn truy cập dashboard được. | PASS |
| FUNC-005 | TC-FUNC-005 | User Management tạo/sửa/disable user; password không trả về API. | PostgreSQL integration test create/update/soft-disable, duplicate 409; disabled user login/session bị từ chối. | PASS |
| FUNC-006 | TC-FUNC-006 | Role Management thay đổi quyền role thường; admin role immutable. | Integration test cập nhật và kiểm tra viewer permissions; admin role update trả 422. | PASS |
| FUNC-007 | TC-FUNC-007 | RBAC server-side ngăn quyền vượt mức và tự khóa admin. | Viewer bị 403; self/last-admin disable bị 409; session user bị thu hồi sau deactivation. | PASS |
| FUNC-008 | TC-FUNC-008 | User Profile đọc đúng user/role; đổi password dùng password hiện tại. | `/auth/me` trả profile/permissions; password change hợp lệ thu hồi session, password cũ 401, password mới login thành công. | PASS |
| FUNC-009 | TC-FUNC-009 | Audit ghi nhận auth/user/role mutations mà không lưu password/token. | Integration test xác minh login/password change/user create/update/disable/role permissions/logout trong `audit_logs`; service chỉ ghi changed fields/reason, không ghi credential. | PASS |
| FUNC-010 | TC-FUNC-010 | Account active/deactivation được áp dụng ngay. | Integration test disable user, login disabled trả 401 và session đang hoạt động của user bị revoke. | PASS |
| FUNC-011 | TC-FUNC-011 | Input/schema/error handling trả status an toàn, không echo input nhạy cảm. | Malformed username/short password 422, duplicate user 409, invalid role 422; error envelope không chứa rejected value/credential. | PASS |
| FUNC-012 | TC-BROWSER-001 | Browser xác minh login/logout, persistence, dashboard, Users, Roles, Profile, Audit trên cấu hình DB cuối. | App đã khởi động tại URL loopback; browser automation hai lần trả `failed to activate captured window` cho Chrome. Chưa xác minh giao diện cuối trên browser; hướng dẫn manual acceptance bên dưới. | BLOCKED |
| SEC-001 | TC-SEC-001 | Password lưu bằng Argon2id; session lưu hash, có expiry/revoke. | Security unit tests xác minh Argon2id, token/hash khác nhau, CSRF HMAC binding; integration test xác minh expiry/revoke qua deactivate/password change/logout. | PASS |
| SEC-002 | TC-SEC-002 | Cookie HttpOnly/SameSite, CSRF/Origin, login throttling hoạt động. | PostgreSQL integration test kiểm tra cookie flags, missing CSRF/foreign Origin bị từ chối, 429 có Retry-After; local cookie Secure tắt theo HTTP loopback. | PASS |
| SEC-003 | TC-SEC-003 | Server-side RBAC và ngăn tự hạ quyền/disable admin cuối. | Integration tests xác minh viewer bị 403, sửa admin role bị 422, self/last-admin protection và disabled-session revoke. Runtime DB privilege DB-004 hiện PASS. | PASS |
| SEC-004 | TC-SEC-004 | SQL injection input không thực thi query ngoài ý muốn. | Username chứa SQL payload bị Pydantic từ chối với 422; repository lookup dùng SQLAlchemy expression/bind parameters. Không có endpoint query string tự do. | PASS |
| SEC-005 | TC-SEC-005 | App runtime không sửa/xóa canonical và legacy audit. | Effective privilege checks trên `cyberlab` xác nhận audit `SELECT=true`, `INSERT=true`, `UPDATE=false`, `DELETE=false`; legacy audit `UPDATE/DELETE=false`. | PASS |
| SEC-007 | TC-SEC-007 | Không có quyền runtime kế thừa hoặc ownership/default ACL ngoài policy. | Role memberships = 0; runtime không sở hữu schema/relation; effective table/sequence grants khớp allowlist; PostgreSQL catalog không có default table/sequence grants cho runtime hoặc PUBLIC từ migration role. | PASS |
| SEC-006 | TC-SEC-006 | Không có credential/database/inventory nhạy cảm trong thay đổi Git. | Custom scan staged diff: 0 private-key markers, 0 GitHub/AWS token patterns, 0 credentialed DB URLs, 0 local database/dump artifacts, 0 user-specific paths. `backend/.env`, SQLite local và `.cache` không được stage. `gitleaks` không cài trên host. | PASS |
| TEST-001 | TC-TEST-001 | Backend unit + PostgreSQL integration suite chạy đầy đủ, không skip. | `.venv\Scripts\python.exe -B -m pytest tests -q -ra`: 27 passed, 13 subtests passed, 0 failed, 0 skipped; một Starlette/httpx deprecation warning. | PASS |
| TEST-002 | TC-TEST-002 | Frontend tests, lint và production build PASS. | `npm.cmd test --prefix frontend`: 4 pass/0 fail/0 skip; `npm.cmd run lint --prefix frontend` PASS; `npm.cmd run build --prefix frontend` PASS (Vite 6.4.6, 1,592 modules). | PASS |
| TEST-003 | TC-TEST-003 | Backend lint/type-check/compile validation không có lỗi thuộc M03. | Ruff trên M03 scope PASS; Mypy 29 source files PASS; compileall với pycache redirect vào `.cache/python-bytecode` PASS; PowerShell parser 4 scripts PASS. | PASS |
| TEST-004 | TC-TEST-004 | Full backend lint không có lỗi. | Tại lần kiểm M03 đầu, Ruff ghi nhận 7 findings legacy. Chúng được xử lý ở commit kế tiếp; full backend lint được chạy lại trong M04 và PASS. | PASS |
| TEST-005 | TC-TEST-005 | Frontend TypeScript type-check được chạy nếu source dùng TypeScript. | Frontend M03 hiện là JavaScript/JSX; không có TypeScript source/config. | NOT RUN |
| GIT-001 | TC-GIT-001 | Giữ feature history; không force push/rebase/merge main. | Local feature ban đầu khớp remote `9f0d2af18e8c4141a97cfabeb224f04ba24c92d1`; main vẫn `88253817c43c8d53de1d2b9e03e702e8e5190f13`. Feature có common ancestor lịch sử và đã được fast-forward; không rewrite, rebase hoặc merge main. | PASS |
| GIT-002 | TC-GIT-002 | Acceptance report/fixes được rà soát, commit/push lên feature branch và remote hash xác minh. | Commit `5c10f7a4871d7d4e9c7d060142cd8b6e287e875a` được push; `git ls-remote` xác nhận cùng hash trên [`feature/m03-authentication`](https://github.com/HHyter/CyberLab/tree/feature/m03-authentication). Working tree sạch. | PASS |

## Known issues

- Browser final retest chưa chạy: computer-use không kích hoạt được Chrome, dù đã làm mới và thử lại một lần; app đang chạy để manual acceptance.
- M03 browser acceptance chưa được xác nhận trên trình duyệt thật; hướng dẫn manual acceptance vẫn áp dụng.
- `starlette.testclient` phát cảnh báo deprecation khi dùng `httpx`; tests vẫn PASS.
- `gitleaks` không có trên host; final staged review phải dùng diff review và secret-marker scan sẵn có, không được ghi nhận gitleaks PASS.

## Đã sửa trong acceptance review

- Tách runtime role khỏi migration owner; `db_migrate --target app` xác minh `DATABASE_URL` nhưng kết nối migration riêng qua `MIGRATION_DATABASE_URL`.
- Thêm revision quyền runtime theo bảng và grant riêng cho Alembic version row; migration test ban đầu phát hiện thiếu quyền cập nhật version và đã được sửa.
- **BUG-M03-001:** thay điều kiện hardcode `20261217_02` bằng validation một-head tuyến tính và đường ancestor qua Alembic `ScriptDirectory.revision_map`; revision `20261217_01` được nâng tới head, unknown revision/schema, missing runtime role và branch graph bị từ chối. Lần nâng thứ hai tại head là no-op.
- Migration role nay phải sở hữu target schema và mọi relation; runtime role không được superuser, DDL-capable, member của role khác hoặc owner-derived. Quyền audit kiểm tra effective SELECT/INSERT và từ chối UPDATE/DELETE.
- Thêm hardening preflight để xác minh service/version/listen addresses, `pg_hba_file_rules` (không trust, host rule ngoài loopback hoặc parse error), database identities, row counts, owner, grants và role flags.
- Thêm startup guard để backend không chạy nếu app role là owner/DDL capable hoặc có quyền sửa/xóa audit.
- Tách `TEST_MIGRATION_DATABASE_URL` khỏi `TEST_DATABASE_URL`; migration/integration tests dùng migration role cho schema tạm, runtime role cho API test, không skip khi thiếu cấu hình.
- Mở rộng PostgreSQL tests cho cookie/CSRF/Origin, invalid login, 429, password change, duplicate user, session revocation, self-lockout, RBAC và migration lifecycle.

## Technical debt

- **TD-001:** Alerts thiếu `useState` đã xử lý tại M02; frontend build PASS.
- **TD-002:** VMware có thể suy diễn `poweredOff` khi không được xác nhận; để M04, ngoài phạm vi review này.
- **TD-003:** Backend test suite được bổ sung từ M02; M03 hiện có 27 tests, 13 subtests và PostgreSQL regression coverage.
- **TD-004:** Windows chặn compileall ghi cache mặc định; compileall PASS khi redirect bytecode sang `.cache` ignored. ACL không bị thay đổi.

## Security findings

1. **F-SEC-001 — RESOLVED:** `cyberlab_migrator` sở hữu `cyberlab`, public schema và relations; `cyberlab_app` không có DDL/ownership/membership, audit grants append-only. Row counts được so sánh trước/sau.
2. **F-SEC-002 — LOW, limitation:** Audit được bảo vệ khỏi runtime app role sau remediation, nhưng vẫn có thể bị sửa bởi PostgreSQL owner/host administrator. Đây không phải tamper-proof storage.
3. **F-SEC-003 — INFO:** `gitleaks` không được cài đặt. Sau khi stage, dùng `git diff --cached --check`, kiểm tra staged diff và quét marker/credential patterns; không đưa local env/SQLite/inventory vào commit.

## Final acceptance recommendation

**ACCEPTED** bởi project owner ngày 2026-12-17. Database migration, privilege verification, app startup và automated regression được ghi theo bằng chứng tại thời điểm kiểm tra; TC-BROWSER-001 vẫn là **BLOCKED** theo lịch sử automation và không được đổi thành PASS. M03 acceptance không cấp quyền chạy migration M05 hoặc thay đổi destructive trên database hiện hữu.

## Manual browser acceptance trên cấu hình cuối

1. Mở `http://127.0.0.1:5173/login`, đăng nhập Admin đã bootstrap.
2. Reload trang; xác nhận session còn hiệu lực và mở Overview/Dashboard.
3. Mở Users: tạo user test (password tối thiểu 12 ký tự), sửa display name/role, disable user; xác nhận user disabled không đăng nhập được.
4. Mở Roles: đổi một permission của viewer rồi khôi phục giá trị ban đầu; admin role phải immutable.
5. Mở My profile, xác nhận thông tin role/permissions; nếu test đổi password, nhập password hiện tại và xác nhận session cũ bị thu hồi.
6. Mở Audit logs: xác nhận login/logout, user/role changes hiện, không có password/session token.
7. Logout; mở trực tiếp `/profile`; phải quay về login.

URLs sau khi launcher xác nhận server sẵn sàng: UI `http://127.0.0.1:5173`, Swagger `http://127.0.0.1:8000/docs`, Health `http://127.0.0.1:8000/api/v1/health`.
