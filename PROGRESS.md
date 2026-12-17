# Tiến độ CyberLab Manager

## Trạng thái hiện tại

- **Milestone hiện tại:** M03 PostgreSQL, Authentication and Access Management — vertical slice end-to-end đang triển khai theo yêu cầu người dùng ngày 2026-12-17.
- **Trạng thái triển khai:** M00 được nghiệm thu; M01/M02 hoàn tất. M03 acceptance review đang chạy; automated checks trên `cyberlab_test` PASS. Database chính hiện vẫn do `cyberlab_app` sở hữu nên quyền audit/DDL chưa đạt least privilege; hardening bằng role `cyberlab_migrator` đang chờ xác thực PostgreSQL Administrator. Browser final retest, acceptance report và Git push chờ bước đó.
- **Branch:** `feature/m03-authentication`; code M03 commit `3779396026e4a8a57dd0f730c82c2d81eb4be3ad`, parent M02 `cec21c3` (parent `ba438e6`). `origin/main` ở merge M01 `88253817c43c8d53de1d2b9e03e702e8e5190f13`; merge-base `ba438e6`. Không merge/rebase main. [Nhánh M03 trên GitHub](https://github.com/HHyter/CyberLab/tree/feature/m03-authentication).
- **Commit/push:** `5a58d48f3bde408415f419e4fd6252b54e5aa5b7` đã push lên `origin/feature/m00-architecture`; parent là `d3ad9c0d0c19147dfcd4dcfc27551387c8fb0a8b`. Không force-push/merge.
- **M01:** commit `ba438e6` đã push trên branch `feature/m01-infrastructure`; khảo sát chi tiết có tại local `infrastructure/assessment.md`, được ignore vì chứa inventory host/VM. Báo cáo không bị sửa hoặc đưa vào commit.
- **Source ứng dụng:** source MVP hiện có được giữ nguyên hành vi và đưa vào snapshot baseline; chỉ bỏ dòng trống dư ở cuối 8 file JSX để `git diff --check` đạt. Các phát hiện TD-001/TD-002 được ghi trong `docs/development/technical-debt.md`; không sửa chức năng ngoài phạm vi M00.
- **Hạ tầng:** không cài dependency/phần mềm; không thao tác VM, mạng, firewall hoặc Wazuh.

## M03 — PostgreSQL, Authentication and Access Management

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
- **Wazuh compatibility (read-only, 2026-12-17):** tài liệu Wazuh 5.0.0 hiện liệt kê Ubuntu 24.04/26.04; yêu cầu manager tối thiểu 8 GB RAM, 4 CPU, 20 GB disk. Quickstart all-in-one 1–25 agents nêu 8 GB RAM, 4 vCPU, 120 GB storage. Manager cần indexer credentials/certificates, mâu thuẫn với MVP Manager-only. Tài nguyên guest hiện ghi nhận trong local inventory thấp hơn mức manager; guest OS và free disk chưa xác minh bên trong. Cần user decision trước M07; không cài hoặc đổi cấu hình.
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
