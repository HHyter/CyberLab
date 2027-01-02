# Browser UAT — tiến độ và evidence

**Cập nhật:** 2026-12-27 18:47 UTC

**Trạng thái:** IN PROGRESS; chưa phải nghiệm thu owner. Existing role/dialog/CSV/simulation/keyboard/responsive and isolated login-focus evidence stays dated PASS and was not repeated. Production event-specific browser and CSV assertions for genuine Alert `8521` remain PASS. UAT at `127.0.0.1:5177` remains separate `cyberlab_test` evidence. Production has five VM records, all linked to assets. Ubuntu completed real Start, graceful Restart and graceful Shutdown; Kali saved-state Resume also passed through CyberLab with provider observation and audit confirmation. Wazuh Manager/Agent/Collector are active; fresh genuine Alert `9053` is visible, and the latest provider refresh shows Wazuh `Running`. Alert `9053` has no incident/direct notification because both policies are disabled; the two unread notifications observed are older than this alert. Kali and Metasploitable2 do not have a confirmed shared isolated lab segment, so manual target testing is not run. Owner-reported Narrator speech/focus remains partial evidence; exact spoken strings are NOT VERIFIED. M07–M14 still awaits owner acceptance.

## Isolated Dashboard refresh — 2026-12-25 17:34 UTC

- **PASS — current UAT view:** the authenticated Dashboard at `127.0.0.1:5177` exposes five discovered VMs (one running, three stopped, one suspended, none unknown/unavailable/stale) and five active assets, all linked. These records belong to `cyberlab_test`, not production.
- **READ ONLY:** no card/action was clicked, no form was submitted, and no role, dialog, CSV, simulation, keyboard, focus or responsive assertion was repeated. The Dashboard's single host-memory reading was about 2.6 GB available; it is not three consecutive qualifying samples for the current guest-start gate.
- **NOT RUN / OPEN:** Narrator spoken output, an exact owner-selected VM/action for app-mediated lifecycle, and owner acceptance. No lifecycle job or VM power request was sent; M07–M14 remains **NOT READY** and M15 is unopened.

## Latest production event browser evidence and UAT boundary — 2026-12-25 10:32 UTC

- **PASS — production event details:** authenticated Admin browser at `http://127.0.0.1:5173` showed genuine Alert `8521` (medium, rule `554`, agent `cyberlab-windows-host`, “File added to the system”), Incident `1` linked to Alert `8521`, the matching unread Medium notification, and a successful `security.incident.auto_create` audit with `alert_id=8521`.
- **PASS — production CSV:** Reports filtered to Medium produced a local CSV of 39 data rows / 5,763 bytes with Alert `8521` exactly once. SHA-256: `816513DDAF302D4ABC10BA0D37630037B0EE1C7132129031E15CA48C7C84BCA8`. A successful `report.export` audit was also verified. The notification remained unread.
- Read-only browser inspection confirms the isolated UAT session remains on the Dashboard at `http://127.0.0.1:5177`, with five VM rows and five linked assets. This is `cyberlab_test` evidence, not the production event view; the UAT alert/incident counts are not used as live Wazuh evidence.
- **NOT RUN / OPEN:** actual spoken Narrator output and one explicitly selected app-mediated VM lifecycle action. No VM job/power request was sent. M07–M14 remains **NOT READY** for owner acceptance; M15 stays unopened.

## Production cursor and screen-reader availability — 2026-12-25 08:01 UTC

- **PASS — read-only target/source check:** production connection guard is `cyberlab/public`, `cyberlab_app`, loopback. Cursor remains `gap=true` and history-skipped; bounded read found 3 valid complete records. No event/policy/DB action was taken.
- **NOT RUN — Narrator speech:** app/window inventory did not expose a targetable Narrator window. Actual speech remains unverified; owner listening or a compatible screen-reader/audio tool is required.
- Existing UAT asset links and Escape/Cancel focus checks from 07:57 remain PASS; this checkpoint did not repeat those browser assertions.

## Focus and VM asset recheck — 2026-12-25 07:57 UTC

- **PASS — linked assets:** current UAT `/vms` shows each of five VM rows with its linked asset and an `Unlink asset` control. Existing links are in the guarded `cyberlab_test` schema; no duplicate link was created.
- **PASS — dialog cancellation/focus:** opened the Start confirmation for `Metasploitable2-Linux`; Escape and Cancel each closed it and the accessibility state reported focus on the original Start button. `Queue Start` was not clicked; no VM job or power-state request was sent.
- **PASS — regression:** 62/62 frontend tests, lint, typecheck and production build passed after the focus fix.
- **PASS — liveness only:** production UI/API and isolated UAT UI/API returned HTTP 200 on loopback. This does not establish a production event path.
- **Still open:** production FIM/incident/notification evidence and event-specific CSV, saving a production CSV locally, actual Narrator speech, app-mediated lifecycle for an owner-selected VM/action, and owner acceptance. Previously passed role, CRUD, simulation, responsive, notification and CSV assertions were not repeated.

## Runtime refresh — 2026-12-25 04:25 UTC

- **PASS — isolated UAT target/runtime:** guarded API start confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, and non-superuser runtime. Collector and job workers are disabled. API health, OpenAPI, and UI return HTTP 200 on loopback ports 8014/5177.
- **PASS — production app availability:** guarded `scripts/start.ps1` database least-privilege check passed; production API/UI return HTTP 200 on loopback ports 8000/5173. Collector, VM job worker, inventory sync, and metrics worker were forced off for this process. No migration or event ingestion was run.
- **NOT RUN — browser assertions in this refresh:** no authenticated routes or UI actions were repeated. Existing dated UAT evidence remains in effect; actual Narrator speech and app-mediated lifecycle remain open.

## Current functional UAT recheck — 2026-12-25 02:51 UTC

- **PASS — isolated database target:** a read-only guard verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback database address, distinct runtime/migration roles and both roles non-superuser. Counts in this isolated schema are `users=4`, `security_alerts=2408`, `incidents=1`, `notifications=2`, and `audit_logs=85`. These are UAT records, not production evidence.
- **PASS — current-source availability:** UAT UI `http://127.0.0.1:5177/`, API health `http://127.0.0.1:8014/api/v1/health`, and `/openapi.json` returned HTTP 200; OpenAPI exposes 78 paths. UI and API listeners are bound to `127.0.0.1`.
- **PASS — audit detail rendering:** from the UAT Dashboard, `Open audit logs` reached the Audit page. Opening the latest `report.export` row showed `row_count=2408` and `filter_names=[]`; the expanded sanitized technical JSON contained only those two fields. The detail was collapsed after inspection. This was read-only and only in UAT.
- **PASS — audit action filter:** filtering the Audit page by `report.export` returned 24 matching events; clearing the filter restored the 85-event list. The query did not create audit records or change application data.
- **Verifier correction:** an initial ad hoc read-only count query assumed a table named `alerts` and received PostgreSQL `UndefinedTable`. Catalog inspection identified the actual UAT table `security_alerts`; the corrected target guard and counts passed. No application data or schema was changed.
- **Still open:** production post-reconnect genuine Wazuh event and event-specific downstream checks, actual Narrator speech, and app-mediated VM lifecycle remain unverified. A separate 02:51 UTC read-only host/guest probe found the Manager listener queue full at `129/128` and host TCP/1514 failing; the Manager API heartbeat was not queried in that probe. No production record, policy, cursor, Manager source file, network setting or VM state was changed.

## Focus indicator correction — 2026-12-24 09:02 UTC

- **PASS — visible keyboard focus:** the previous login smoke had left visual contrast unverified. A direct browser check found the old translucent focus color at about 1.99:1 against white; it was replaced by the solid `#244eb7` indicator in `frontend/src/styles/accessibility.css`. The CSS is imported after the workflow styles in `frontend/src/App.jsx`.
- In the isolated UAT login at `http://127.0.0.1:5177/login`, Tab moved focus to Sign in. The live DOM reported `outline-color: rgb(36, 78, 183)`, solid style and a visible 2.4 CSS-pixel computed width. The calculated contrast against white is **7.37:1**. The screenshot showed the ring around the focused button.
- After the CSS correction: `npm.cmd test` **62/62 PASS**, `npm.cmd run lint` **PASS**, and `npm.cmd run build` **PASS**. No credentials were entered, no form submitted, and no UAT or production DB write occurred.
- **NOT RUN:** actual Narrator speech/announcements. This check verified the login button on the current UAT source; it does not claim owner acceptance or spoken screen-reader conformance.

## Production alert and CSV acceptance remains open — 2026-12-24 15:26 UTC

- **PASS — app availability only:** production UI `http://127.0.0.1:5173/` and API `http://127.0.0.1:8000/api/v1/health` return HTTP 200.
- **PASS — database evidence only:** a read-only production query confirms the approved genuine Wazuh marker produced the two existing FIM alerts. This is not a browser acceptance assertion.
- **NOT RUN — authenticated browser:** no current Admin browser session was available for this checkpoint. Do not infer Dashboard, detail, Audit or CSV behavior from the database query.
- **NOT RUN — downstream policy workflow:** there are 0 incidents and 0 notifications, and the only policy is disabled. The current rule-level policy is global, so no policy was enabled and no extra event or record was created.
- Existing isolated UAT PASS assertions remain unchanged. Narrator speech and app-mediated VM lifecycle remain NOT RUN; no owner acceptance is implied.

## Current-source login accessibility smoke — 2026-12-24 08:55 UTC

- Opened `http://127.0.0.1:5177/login` in a temporary isolated in-app browser tab after verifying the UAT UI/API listeners. No production browser tab was touched.
- **PASS — accessible names and form semantics:** the accessibility tree exposes the `Sign in` heading, Username and Password fields, and Sign in button. Read-only DOM inspection confirmed both labels are associated with required inputs and Password uses `type=password`.
- **PASS — keyboard order:** observed focus from Username → Password → Sign in with Tab, then back to Password → Username with Shift+Tab. No credentials were entered and no form was submitted.
- **NOT RUN:** visible focus-ring contrast and actual Narrator speech/announcement. No UAT or production DB write occurred.

**Current runtime recheck — 2026-12-24 08:22 UTC:** the previously closed `5177/8014` pair was started with the guarded UAT scripts. The API guard verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback and non-superuser runtime in a read-only transaction. Collector was explicitly disabled. UI `/login`, API health and the Vite health proxy return HTTP 200; both listeners bind to `127.0.0.1`. This was a service-health check only; no role, CRUD, CSV, simulation, dialog or responsive assertion was repeated and no production data was touched.

**Browser evidence baseline:** `9031407914011fc5c2974cdd8ecc6d4caa5536a1` on `feature/final-live-integration` at 19:22 UTC. The guarded cursor helper was added afterward and was not exercised by this browser smoke. Later Git commits recorded the helper and evidence; they are not browser test runs. Historical browser entries below retain their recorded targets and dates.

## Current-source Admin and keyboard smoke — 2026-12-23 19:22 UTC

- The isolated current-source pair was guarded against `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, on loopback API/UI `8014/5177`. No production database was used.
- Admin sign-in reached `/dashboard`; the existing UAT dashboard rendered. Keyboard focus traversed the navigation controls to Roles, and Return opened `/roles`. The role/permission matrix and accessible labels rendered; no permission was toggled or saved.
- Dashboard numbers were existing UAT data and do not count as genuine Wazuh evidence. Earlier role, CRUD, cancellation, duplicate-submit, CSV, notification, simulation and responsive results were not repeated. Narrator speech remains NOT RUN.

**Runtime refresh — 2026-12-23 15:45 UTC:** production API/UI `8000/5173` and isolated UAT API/UI `8012/5175` return HTTP 200 and bind loopback only. The UAT pair is the currently available manual Browser UAT target. Browser actions were not repeated in this refresh. Owner's Narrator listening and focus-return observation remain the only human-only accessibility evidence; report actual spoken output before marking it PASS.

**Computer Use check — 2026-12-23 15:53 UTC:** app enumeration found Chrome open on a page unrelated to CyberLab. No window activation, navigation, typing, login or app mutation was attempted. The frontend has no Playwright/Cypress E2E dependency or browser-test files; no package was installed. Previously recorded Browser PASS evidence remains in force; actual Narrator speech still needs owner listening.

**Read-only refresh — 2026-12-23 08:37 UTC:** direct test-URL guard confirms current UAT database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, roles `cyberlab_app`/`cyberlab_migrator` (both non-superuser), and four existing users. A temporary in-app tab reached `/login`; no credentials or login form were submitted. Existing PASS browser assertions were not repeated. Narrator speech remains NOT RUN and requires human listening or compatible audio capture. Older UAT table rows below retain their dated historical schema and counts.

## Môi trường cô lập

| Kiểm tra | Kết quả | Evidence |
|---|---|---|
| Test database | PASS | Runtime và migration URL đã được kiểm tra ẩn credentials: loopback `127.0.0.1:5432/cyberlab_test`, hai role riêng; migration role không phải superuser. |
| Schema cô lập | PASS | `m12_test_f051837f33ed4904b8e2492e8e26566a`, owner là migration role; runtime `cyberlab_app` resolve schema bằng `PGOPTIONS` và không resolve bảng từ `public`. |
| Migration | PASS | Schema mới đạt revision `20261219_02`, trùng Alembic head; 54 database objects. Không chạy migration lên `cyberlab`. |
| Quyền runtime | PASS | Runtime role không phải superuser; có DML cần cho `users`; `audit_logs` chỉ SELECT/INSERT, không UPDATE/DELETE. |
| Dữ liệu ban đầu của schema UAT | PASS | `users=0`, `notifications=0`, `simulation_sessions=0`; có 4 role, 20 permission và 1 scenario catalog seed. Không có alert hoặc incident live được tạo. |
| Dữ liệu UAT sau thao tác owner và browser | PASS | Read-only guard xác nhận schema `m12_test_f051837f33ed4904b8e2492e8e26566a` trong `cyberlab_test`: hiện có 5 users và 50 audit logs. `dupe-submit-uat` tồn tại đúng một lần, active, role Viewer; có đúng 1 `users.create` success và 0 duplicate rejection. `operator-uat` hiện active sau 1 `users.disable` success và 1 `users.update` success. Không có alert/incident giả được tạo. |
| UI/API UAT | PASS | Backend `127.0.0.1:8011`, Vite `127.0.0.1:5174`; cả hai bind loopback. UI/login, API health, Vite-proxied health và Swagger trả HTTP 200. Worker VM, inventory sync và Wazuh collector bị tắt. |
| Chưa xác thực | PASS | `GET /login` trả HTTP 200; `GET /api/v1/auth/me` trả HTTP 401 cả qua proxy `5174` lẫn trực tiếp tới API `8011`, như mong đợi. Không có cookie/session được gửi và không có thao tác ghi. |
| API authorization không session | PASS | Không gửi cookie: `/users`, `/roles`, `/audit-logs`, `/simulations`, `/notifications` đều HTTP 401. Đây là server-side guard, không dựa vào ẩn menu frontend. |

`cyberlab_test.public` có schema objects do `cyberlab_app` sở hữu; migration role không có quyền đọc `alembic_version`. Tôi giữ nguyên schema đó và tạo schema UAT riêng bên trong `cyberlab_test`. Không có thao tác ghi nào vào `cyberlab_test.public` hoặc `cyberlab`.

Các launcher và Vite config phụ trợ đang nằm trong đường dẫn Git-ignored `logs/uat/` và `frontend/.cache/`; không có credentials được ghi vào chúng. Chúng bảo đảm các lần khởi chạy UAT tiếp tục dùng đúng database/schema và cache Vite riêng.

## Điều khiển trình duyệt

**Recovery đã thực hiện:** Computer Use ban đầu báo phát hiện user input và cửa sổ Chrome minimized. Tôi làm mới danh sách cửa sổ/trạng thái, chọn đúng tab CyberLab và khôi phục được thao tác. Kernel node_repl sau đó reset khi idle và được khởi tạo lại. Không gửi input vào form đăng nhập hoặc password manager.

Owner đã mở Chrome Incognito riêng tại cổng `5174` và tự đăng nhập. Không dùng cookie từ Chrome thường. Ở lượt tiếp tục UAT này, Admin được đăng nhập trong chính cửa sổ Incognito bằng credential owner đã cung cấp; credential không được đưa vào source, report hoặc log.

**Bootstrap guard regression đã khắc phục:** Lần chạy đầu dừng trước mọi thao tác ghi do PowerShell truyền SQL/Python qua `python -c` làm mất dấu nháy. Đã chuyển mã guard qua stdin. Lần xác minh tiếp theo phát hiện runtime role không có quyền SELECT trên `alembic_version` (đúng least-privilege); guard hiện đọc revision qua migration role trong transaction read-only và kiểm tra số user qua runtime role, không cấp thêm quyền. PowerShell parser và `logs/uat/bootstrap-admin.ps1 -VerifyOnly` đều PASS. Evidence: đúng database `cyberlab_test`, schema `m12_test_f051837f33ed4904b8e2492e8e26566a`, revision `20261219_02`, `existing_users=0`, hai role không phải superuser. VerifyOnly không tạo tài khoản hay thay đổi dữ liệu. Chưa có credentials hoặc session được tạo.

**Admin UAT bootstrap:** Owner đã chạy interactive bootstrap. Chạy `logs/uat/bootstrap-admin.ps1 -VerifyAfterBootstrap` PASS bằng transaction read-only: `users=1`, `active_admins=1`, cùng database/schema/revision đã xác minh; runtime và migration role đều không phải superuser. Không đọc hoặc ghi nhận username/password. Tài khoản nằm riêng trong `cyberlab_test` schema UAT.

**Admin User Management:** Admin tạo Analyst, sửa hồ sơ Analyst, rồi tạo Operator và Viewer trong schema UAT. Role counts read-only xác nhận đúng một user active cho mỗi role; audit có ba `users.create` và một `users.update` success. Bảng Users hiển thị đủ bốn role. Password/hash không được truy vấn hoặc ghi nhận.

**Admin safeguards và validation:** Lần bấm Cancel trong xác nhận tự-disable Admin không gửi thao tác disable; Admin vẫn active và không phát sinh audit disable. Khi xác nhận lần hai, API trả `409` với thông báo không thể disable/demote Admin cuối cùng; DB read-only xác nhận user vẫn active và audit ghi `users.disable` failure với `last_admin_protection`. Bấm Create account khi form rỗng kích hoạt HTML `required`; không tạo user. Double-click Create account cho `dupe-submit-uat` tạo đúng một row, một `users.create` success và không có duplicate rejection. Disable/enable `operator-uat` được audit và xác minh lại Active.

**Admin logout:** Owner đã bấm Sign out. Browser trở về `/login`; backend ghi `POST /api/v1/auth/logout` HTTP 204. Read-only session count đổi thành `total=17`, `revoked=1`, `active=16`. Logout UAT PASS.

**Analyst login:** Owner xác nhận Analyst đã đăng nhập. UAT access log có login POST và `auth/me` HTTP 200; truy vấn read-only xác nhận `admin=1`, `analyst=1`, `operator=0`, `viewer=0`; hiện `sessions=18`, trong đó 17 active và 1 revoked. Computer Use sau đó xác minh header/sidebar và route denial.

**Analyst route authorization:** Accessibility state xác nhận header `Analyst`, pathname `/users`, không có links Users/Roles trong navigation, và nội dung `Access denied`. Client route guard PASS cho route quản trị.

**Analyst server-side authorization:** Owner mở cùng-origin proxy GET `/api/v1/users?page=1&page_size=20` trong Incognito và nhận JSON từ chối quyền. Backend access log xác nhận HTTP 403. Không có request body hoặc database write; server-side RBAC PASS.

**Operator UAT:** Đăng nhập thành công. Sidebar chỉ hiển thị Overview, Virtual machines, Assets, VM jobs, Host resources, Reports, Lab networks và My profile; không có Users/Roles hoặc security administration. Mở trực tiếp `/users` cho kết quả Access denied; cùng-origin `GET /api/v1/users?page=1&page_size=20` trả JSON 403. Không có thao tác ghi.

**Viewer UAT:** Đăng nhập thành công. Sidebar chỉ hiển thị Overview, Virtual machines, Assets, Host resources, Security agents, Incidents, Simulation evidence, Lab networks và My profile; không hiện Users/Roles, Jobs, Reports, Security alerts hoặc Policies. `/users` và `/reports` bị từ chối; cùng-origin requests tới `/api/v1/users` và `/api/v1/security/alerts` trả JSON 403. `/incidents` chỉ hiển thị summary; `/simulations` chỉ hiển thị session của chính Viewer (hiện không có session). Không có thao tác ghi.

**Role Management:** Admin mở `/roles`; trang tải được role/permission matrix cho bốn role và giải thích rằng API thực thi quyền, role Admin được cố định để tránh lockout. Không thay đổi permission nào trong UAT.

**CSV export:** Owner tải `cyberlab-assets.csv` từ trang Reports. Backend access log ghi `GET /api/v1/reports/assets.csv` HTTP 200; file trong Downloads có 86 bytes và đúng một dòng header. Assets trong schema UAT đang rỗng nên export không chứa record; không đọc hoặc xuất dữ liệu từ database `cyberlab`.

**Notification center:** Analyst mở notification center và thấy `Live updates connected`, `0 unread` và empty state `No notifications yet.` Không tạo notification/alert giả. Nhấn Escape đóng dialog; focus hiển thị trở lại nút Notifications. Luồng nhận notification từ sự kiện Wazuh thật chưa thể kiểm tra vì không có nguồn live.

**Simulation inventory-route regression đã sửa:** Lần vào `/simulations`, API scenario trả 200 nhưng trang gọi nhầm `/api/v1/vms?page=1&page_size=100` và nhận 404; `Promise.all` làm form bỏ dữ liệu scenario. Sửa frontend sang contract hiện hữu `/api/v1/inventory/vms?page=1&page_size=100`. Sau HMR, log ghi cả `/api/v1/scenarios`, `/api/v1/inventory/vms` và `/api/v1/simulations` trả 200; test regression xác nhận đúng route và cấm route cũ. Khi xem UI cũng phát hiện nhãn đếm dùng “1 sessions”; đã sửa để hiển thị “1 session” và xác nhận trực tiếp sau HMR. Database read-only guard trước thao tác xác nhận database `cyberlab_test`, schema `m12_test_f051837f33ed4904b8e2492e8e26566a`, revision `20261219_02`, runtime/migration roles tách biệt và không superuser, một scenario bật, bốn VM inventory options, `simulation_sessions=0`.

**Simulation UAT:** Analyst tạo một `Manual evidence review` session cho hai inventory records thật trong schema UAT: CentOS 8 64-bit làm source và Kali VirtualBox làm target. Không có hypervisor/VM command trong code path. Hộp thoại Cancel được mở rồi chọn Cancel; read-only query xác nhận session vẫn `planned` và chưa có audit transition. Sau đó hộp thoại Start recording được xác nhận; dialog nói rõ metadata-only, không khởi động VM/attack command. Finish dialog được xác nhận với kết quả `unknown`. API create/start/finish trả 201/200/200. Read-only DB evidence: session `completed`, `detected=NULL`, hai latency `NULL`, `evidence_source=unknown`; ba audit action `simulation.create/start/finish` success; `security_alerts=0`, `incidents=0`. Tải lại trang giữ Analyst session và session completed. Không link alert.

**Frontend regression sau sửa:** `npm.cmd test` PASS 51/51; `npm.cmd run lint` PASS; `npm.cmd run typecheck` PASS; `npm.cmd run build` PASS (1,618 modules). Targeted `node --test src/features/reports/reportsSimulation.test.js` PASS 3/3.

**Tự kiểm tra sau lượt UAT:** Ngày 2026-12-20 khoảng 16:30 UTC, chạy lại `npm.cmd test` (51/51 PASS), `npm.cmd run lint` (PASS) và `npm.cmd run typecheck` (PASS) tuần tự từ `frontend/`. Không chạy lại production build vì đã có kết quả PASS trước đó và đây chỉ là lượt kiểm tra nhẹ. Không tìm thấy axe-core, Playwright hoặc Cypress trong `frontend/package.json`, lockfile hay cây file liên quan; vì vậy chưa có automated WCAG/axe scan. Các test hiện có bao phủ accessible loading text, dialog focus, cancellation và request/timer cleanup, nhưng không thay thế kiểm tra WCAG toàn trang hoặc nghe screen reader.

**Tài nguyên:** RAM trống 4.45 GiB trước và 4.48 GiB sau lần chạy frontend cuối; tổng RAM nhìn thấy 15.19 GiB. Các lệnh test/build chạy tuần tự; không khởi động hoặc dừng VM/service tạm. CPU không được lấy mẫu.

**Origin UAT đã sửa:** Lần bấm đầu trả `403 Request origin is not allowed`; backend `.env` chỉ cho phép `127.0.0.1:5173`, còn giao diện cô lập chạy ở `127.0.0.1:5174`. `require_origin` được gọi trước login limiter và service, nên lần request bị từ chối trước khi tạo session hoặc ghi auth audit. Chỉ biến môi trường của tiến trình backend UAT được đặt thành `http://127.0.0.1:5174`; `.env`, frontend thường và backend thường không đổi. Restart helper xác minh DB/schema/revision và một Admin bằng read-only queries, khớp PID/start time/venv parent-child, rồi thay riêng backend UAT. PowerShell parse, restart, CORS preflight đều PASS. Sau restart: health trực tiếp/proxy HTTP 200; `auth/me` không có cookie trực tiếp/proxy HTTP 401; listeners chỉ bind `127.0.0.1`. Snapshot tại thời điểm đó ghi nhận 17 login POST HTTP 200, 21 `auth/me` HTTP 200 và 18 auth sessions (17 active, 1 revoked). Số lượng session snapshot không dùng để suy ra duplicate-submit; double-submit hiện có bằng chứng UI và DB riêng.

**Browser control, keyboard và responsive:** Computer Use đọc accessibility tree trong UAT Admin. Browser viewport được đặt chính xác `390 × 844` CSS px. Đã mở tuần tự đủ 16 route (`/dashboard`, `/users`, `/roles`, `/vms`, `/assets`, `/jobs`, `/resources`, `/security/agents`, `/alerts`, `/incidents`, `/policies`, `/simulations`, `/reports`, `/networks`, `/audit`, `/profile`); mỗi route tải đúng pathname và `documentElement.scrollWidth` bằng `clientWidth`, không có tràn ngang. Trên `/users`, form Create user, bảng Accounts và form Edit user đều nằm trong viewport; form Edit user đo được 316 px, từ x=30 đến x=345, không có overflow. Bấm Cancel edit đóng form, không lưu thay đổi. Notification panel nằm trong viewport (x=7..374) và không tràn ngang. Bằng bàn phím, Enter mở navigation và focus chuyển tới Close navigation; Tab chuyển tới Overview; Escape đóng menu và trả focus về Open navigation. Đã tự động quét Tab trên cả 16 route ở viewport `783 × 686` CSS px sau khi từng trang tải xong. Thứ tự focus khớp toàn bộ 282 điểm điều khiển đang hiển thị, được bật và có thể Tab; không có mismatch. Hai `datetime-local` được tính theo bảy segment focus native mỗi trường; summary nằm bên trong `<details>` đang đóng được loại khỏi danh sách focus khả dụng. Route Users, role matrix, virtual machines, alerts, audit và các trang còn lại đều hoàn tất; tab được trả về `/users`. Screen-reader speech vẫn chưa được xác minh.

**Disable/enable UAT account:** Dialog Disable cho `operator-uat` đã đi theo nhánh xác nhận; UI hiển thị `User disabled and sessions revoked` và row đổi sang Disabled. Sau khi owner phê duyệt rõ ràng việc khôi phục, tôi bấm Enable rồi xác nhận; UI hiển thị `User enabled` và row trở lại Active. Read-only query xác nhận một audit success cho `users.disable` và một cho `users.update`. Cả hai thao tác chỉ ở schema UAT của `cyberlab_test`; production `cyberlab` không bị thay đổi. Narrator speech chưa được xác minh.

**Duplicate-submit UAT:** Owner thử double-click **Create account** với username `dupe-submit-uat`. UI hiển thị `User created` và đúng một row. Read-only target guard xác nhận database `cyberlab_test`, schema UAT nêu trên, loopback và non-superuser runtime role. Query xác nhận đúng một user row, active, role Viewer; audit `users.create`: một success, không có duplicate rejection. Tổng schema sau thao tác: 5 users và 50 audit logs. Script verifier tạm đã được xóa sau khi chạy; không ghi vào production.

## Ma trận Browser UAT

| Nhóm | Trạng thái | Bước còn lại |
|---|---|---|
| Admin login và mở Dashboard | PASS | Sau origin fix, backend ghi nhận login và `auth/me` thành công; accessibility tree cho thấy Incognito `/dashboard`, header Admin và nội dung Overview. |
| Admin logout | PASS | Owner thao tác Sign out; trang `/login` hiện lại, logout API HTTP 204, một session được thu hồi. |
| Analyst login | PASS (owner report + backend evidence) | Owner xác nhận đăng nhập; login và `auth/me` trả 200. |
| Analyst route authorization | PASS | Runtime UI xác nhận Analyst, sidebar ẩn Users/Roles và hiện Access denied tại `/users`. |
| Analyst API authorization | PASS | Cùng-origin GET `/api/v1/users?page=1&page_size=20` trả JSON HTTP 403; access log xác nhận. Không có ghi dữ liệu. |
| Operator, Viewer | PASS | Từng role đăng nhập riêng; menu, protected pages và API denial được kiểm tra. Viewer chỉ thấy incident summary và session của chính mình. |
| Admin user CRUD safeguards | PASS | Create/update, Cancel edit, last-admin self-disable guard (HTTP 409), audit failure, empty-form validation, double-submit chống tạo trùng và disable/enable `operator-uat` đã được xác minh trong schema UAT. Audit có đúng một create success, một disable success và một update success khi bật lại. |
| Navigation Admin / route authorization | PASS (sampled routes) | Admin Users/Roles mở được; Analyst/Operator/Viewer bị từ chối các route/API đã nêu ở trên. Không khẳng định đã duyệt mọi route trong toàn bộ ứng dụng. |
| Session persistence | PASS | Analyst vẫn đăng nhập sau Ctrl+R; trang tải lại session #1 ở trạng thái Completed. |
| Dialog cancel / metadata-only simulation | PASS | Cancel confirmation được từ chối và DB vẫn `planned`; xác nhận Start rồi Finish với result `unknown`; không có VM operation/alert/incident. |
| Keyboard / focus | PASS | Tab traversal tự động trên 16 route khớp 282 visible/enabled stops, không mismatch; menu Enter/Tab/Escape và focus return hoạt động. Analyst native selects và notification Escape/focus return cũng đã kiểm tra. Actual screen-reader speech là test riêng và vẫn NOT RUN. |
| Users page keyboard tab order | PASS | Tab đi qua Sign out → Username → Display name → Initial password → Role → Create account → Refresh → Search → Edit/Disable cho năm rows; sau control cuối focus rời trang. Không có trap. |
| All-route keyboard traversal | PASS | 16 route, 282 visible/enabled Tab stops; DOM focus sequence khớp sau khi đợi mỗi route tải xong. Native datetime segments được tính đủ; hidden summaries trong details đóng không tính là focusable. |
| Responsive sanity ở cửa sổ hẹp | PASS | Viewport `390 × 844` CSS px đã được xác minh bằng browser viewport capability; 16 routes và các form/table/notification panel không tràn ngang. |
| Responsive 390 CSS px | PASS | Browser viewport automation đặt `390 × 844` CSS px. Cả 16 route pages tải đúng và không tràn ngang. Users create/edit forms, Accounts table và Notification panel đều nằm trong viewport; Cancel edit đóng form mà không lưu. |
| CSV export | PASS (empty dataset) | Owner xác nhận đã tải; HTTP 200, file header-only 86 bytes, phù hợp `assets=0` trong UAT schema. |
| Notification center | PASS (empty state) | Analyst thấy live connection, 0 unread và empty state; không tạo notification/alert giả. Luồng notification từ Wazuh thật còn BLOCKED vì không có source. |
| Simulations | PASS (metadata-only UAT) | Scenario/API inventory route sửa và trả 200; tạo → start → finish; audit thành công, evidence `unknown`, alert/incident counts vẫn 0. |
| Duplicate-submit | PASS | Owner double-click Create account; UI có một row `dupe-submit-uat`, một thông báo thành công. Read-only query trong database/schema UAT xác nhận đúng một user active, role Viewer, một audit `users.create` success và không duplicate rejection. |
| Screen reader | NOT RUN | Đã mở Narrator và Windows Settings; Settings hiển thị Narrator On. Narrator window không cung cấp accessibility state. `cua.computer.start_audio_recording` bị từ chối trước khi ghi vì model hiện tại không hỗ trợ audio input. Không có âm thanh thu được và không suy ra speech PASS từ accessibility tree. Chưa cài/không có axe-core, Playwright hoặc Cypress cho automated accessibility scan trong frontend. Cần kênh audio-input tương thích hoặc owner nghe trực tiếp để xác nhận speech; các app cửa sổ do agent mở đã đóng lại. |

## Giới hạn an toàn

- Admin, Analyst, Operator và Viewer flows đã được quan sát. Snapshot 23 sessions (16 còn hạn/chưa thu hồi, 7 revoked) là số lịch sử tại thời điểm ghi nhận, không phải count hiện tại. Session count không được dùng thay cho kết luận về duplicate-login.
- Không ghi dữ liệu vào database `cyberlab`, không cài Wazuh, không đổi mạng, không khởi động VM.
- Schema UAT hiện có năm tài khoản: bốn role baseline và `dupe-submit-uat` (Viewer). `operator-uat` đã được bật lại sau owner approval. Browser Admin đang mở trang `/users`; không xóa hoặc đổi trạng thái thêm tài khoản.
- Không có Wazuh source/alert giả được tạo; inventory sync trong UAT chỉ phát hiện provider inventory (VMware 3, VirtualBox 1). Không có power operation nào được agent chạy.

## Thao tác UAT còn cần người dùng

1. **Screen reader (NOT RUN):** Thiếu audio-input tương thích cho automation: lần gọi `cua.computer.start_audio_recording({max_duration_ms:8000})` bị từ chối vì model hiện tại không hỗ trợ audio input; Narrator window cũng không cung cấp accessibility state. Frontend hiện không có axe-core/Playwright/Cypress để tạo automated accessibility scan; không được suy diễn PASS từ unit tests hoặc AX tree. Cần owner nghe trực tiếp hoặc môi trường có audio-input. Procedure: trên UAT `http://127.0.0.1:5176/users`, bật Narrator, mở Notifications, xác nhận lời đọc accessible name, `Live updates connected`, `No notifications yet`; Tab rồi Escape và xác nhận focus về Notifications. Ghi chính xác kết quả; không chia sẻ password/cookie. Không còn bước keyboard-route nào cần người dùng thực hiện.

## Current-source continuation attempt — 2026-12-20 20:47 UTC

- Recreated a disposable schema in `cyberlab_test` for a current-source role retest. A target guard confirmed the test database, loopback address, separate non-superuser migration role, schema ownership and Alembic revision `20261221_02`; only a test Admin was seeded. Current-source backend and Vite listeners were started on loopback ports `8012` and `5175`, with background workers disabled. API health returned HTTP 200.
- Windows Computer Use showed a locked desktop while Chrome exposed its profile picker. Attempting to open Guest mode failed before any browser navigation; no login, form submission or browser-originated application mutation occurred. Current-source Operator/Viewer UI assertions were not run in this attempt. Earlier baseline UAT evidence above remains unchanged; this attempt does not supersede it.
- Stopped only the two task-started processes. The schema cleanup guard first rejected the PostgreSQL `inet` text form because it includes a CIDR suffix; nothing was dropped on that attempt. After validating the address with an interface parser, the guard confirmed `cyberlab_test`, loopback, `cyberlab_migrator`, schema owner and revision `20261221_02`, dropped only the exact temporary schema, and confirmed it absent. The database itself and pre-existing ports `5174/8011` were retained. No `cyberlab` access or write was made.
- Remaining procedure for current-source Operator/Viewer UAT: unlock the Windows desktop, then recreate a disposable `cyberlab_test` schema at the current Alembic head and restart only the isolated loopback UAT processes; sign in as the test Admin, create Operator and Viewer test accounts, and verify their sidebar, protected pages and same-origin API denials. Do not reuse `cyberlab` or send credentials in chat. Actual screen-reader speech remains NOT RUN for the separate audio-input limitation recorded above.

## Current runtime and UAT-origin read-only recheck — 2026-12-20 22:56 UTC

- GET `/login` returned HTTP 200 on UI ports 5173 and 5174. GET `/api/v1/health` returned 200 on backends 8000 and 8011. Both OpenAPI documents still contain 66 paths and omit current-source Admin reset-password, network inventory and resource-history routes; this is not source/runtime parity.
- A read-only CORS preflight to `8011` from `http://127.0.0.1:5174` returned HTTP 200 with the exact requested origin allowed. No login POST, credentials, browser input, or application write was sent. This verifies preflight only; it does not retest CSRF/login or current-source UAT.
- TCP listeners on 5173/5174/8000/8011 were all bound to `127.0.0.1`. PostgreSQL service is Running; read-only `vmrun list` and `VBoxManage list runningvms` report no running guests, and no Windows Wazuh service exists. RAM was 5.91 GiB free at 22:52 UTC, below the 6 GiB guest-start gate.

## Browser helper retry — 2026-12-20 22:30 UTC

- `list_apps()` returned one Chrome window. `sky.activate_window()` returned `failed to activate captured window`; after refreshing app/window selection, the same error repeated.
- Per Computer Use recovery guidance, stopped after the single refresh/retry. No browser navigation, click, typing, login or application request was sent. Current-source Operator/Viewer assertions remain NOT RUN. This evidence does not prove the desktop is locked; activation failed.

## Current-source UAT rerun and authentication regression — 2026-12-21 12:27 UTC

- The active UAT instance used current source at Alembic head `20261221_03`, a dedicated disposable schema in `cyberlab_test`, and loopback API/UI ports `8012/5175`. Worker, provider inventory sync, host metrics sampler, and Wazuh collector were disabled. No request targeted production `cyberlab`.
- Current-source role assertions from this UAT run: Admin user/role navigation and protected views; Analyst/Operator/Viewer menu and protected-route behavior; denied `GET /api/v1/users` for non-admin roles; Reports CSV download; metadata-only simulation; session persistence and logout; notification empty state. Existing 390px responsive and 16-route keyboard evidence remains recorded above. Spoken screen-reader output is still NOT RUN.
- **Regression found:** on the isolated browser, a successful `POST /api/v1/auth/login` and authenticated `GET /api/v1/auth/me` left the UI at `/login`; revisiting `/login` then redirected to Dashboard. No production account/session was used.
- **Fix:** `frontend/src/App.jsx` now uses an auth-generation guard so a stale initial session request, previous login, or expiry cannot overwrite a newer login. `frontend/src/services/api.js` lets the session probe handle its own `401` without dispatching the global session-expired event; this preserves global expiry behavior for ordinary protected requests. Added a regression test for a session-probe `401`.
- **Browser verification after fix:** Admin signed out and signed in again in the isolated UAT browser. The URL moved directly to `/dashboard`, and the Dashboard heading/summary rendered without manually refreshing or revisiting `/login`. Backend access log showed the login and subsequent session profile requests returned 200.
- **Automated checks after fix:** `npm test` 61/61 PASS; `npm run lint` PASS; `npm run typecheck` PASS across the full JSX/JavaScript source; `npm run build` PASS (1,619 modules). No dependency or lockfile changes.
- Stopped only task-owned UAT processes on ports `8012/5175` after browser verification. The isolated test schema remains in `cyberlab_test`; no fixture or UAT record was copied to production. Production services on `8000/5173` were left running.

## Acceptance evidence recheck — 2026-12-22 04:42 UTC

- No browser workflows were repeated because the latest current-source run already has PASS evidence for the role matrix, login/logout/session, safeguards, CSV, notifications, metadata-only simulations, keyboard/focus and responsive 390px coverage.
- Frontend regression evidence remains 61/61 tests, lint, full JSX/JavaScript typecheck and build PASS from the latest recorded run. This checkpoint reran backend Wazuh/DB tests only; it did not run a new browser session.
- **NOT RUN:** spoken screen-reader output. AX snapshots and keyboard focus tests do not verify speech, and the available computer-use session has no compatible audio input. A human listening check is still required for that assertion.
- No test or fixture data was copied into production. No Wazuh alert/notification was fabricated.

## Live Wazuh event API integration supplement — 2026-12-22 05:44 UTC

- This supplement is API evidence, not a new browser session. The current-source API was temporarily started on loopback 8012 with a schema guard for `cyberlab_test`; matching Vite UI on 5175 was stopped after verification. Existing browser PASS coverage above was not repeated.
- With the Collector enabled, a genuine Manager-local FIM event (alert 562/rule 554) was confirmed through Dashboard API, alert detail, incident linkage, notification, audit and CSV endpoints. All checks PASS. Data stayed in the isolated test schema.
- The backend detail regression caused by agent `000` year-9999 timestamp is fixed; targeted suite 59/59 PASS with one pre-existing deprecation warning. Actual browser screen-reader speech remains NOT RUN.
- Test policy disabled, temporary file removed, Manager configuration restored, UAT processes stopped. Production database and existing production UI/API processes were not changed.

## Current-source browser target recheck — 2026-12-22 06:31 UTC

- Computer Use `sky.list_apps()` and `sky.list_windows()` returned VMware Workstation and File Explorer, with no browser window available. Current-source UAT ports 5175/8012 are not listening; production 5173/8000 and older UAT 5174/8011 remain active on loopback.
- I did not launch Chrome with the owner profile, restore saved tabs/cookies, log in, or send UI input. The current-source role/session/CSV/simulation run from 2026-12-21 at 8012/5175 remains evidence for those assertions; this check did not repeat it or resolve the remaining M12-012 assertions. Spoken screen-reader acceptance remains **NOT RUN** until an isolated browser target plus suitable audio input or an owner listening check is available.
## Current-source UAT — 2026-12-22 15:27 UTC

- Target cô lập: frontend `127.0.0.1:5175`, backend `127.0.0.1:8012`; health, OpenAPI và UI trả HTTP 200. Startup guard xác nhận PostgreSQL database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`; collector disabled. Không ghi vào `cyberlab`.
- **PASS — Admin:** login thành công và vào Dashboard; Users/Roles hiển thị theo quyền.
- **PASS — Analyst:** login; Users API/direct Roles bị từ chối đúng RBAC; nav giới hạn; Reports mở được và chỉ có Assets CSV.
- **PASS — Operator:** login; nav giới hạn và Reports/Assets CSV khả dụng theo vai trò.
- **PASS — Viewer:** login; protected denial ở Reports/Users; dashboard, notification empty state và session persistence qua reload.
- Lỗi phát hiện: sau login 200, profile 200 nhưng app điều hướng về `/login` vì route được xem là hợp lệ. Đã thêm `resolvePostLoginPath()` để route login về Dashboard và giữ protected deep link hợp lệ; đồng thời ngăn stale 401 probe kết thúc phiên mới. Targeted evidence: 62/62 frontend tests, lint, typecheck, build PASS; backend parser regression 30 PASS.
- **NOT RUN:** xác nhận Narrator nói ra nội dung bằng tai người dùng. AX tree/keyboard không thay thế kiểm tra speech. Owner có thể kiểm tra trên trang Dashboard đang mở: bật Narrator, focus nút Notifications, mở panel, xác nhận tên nút, “Live updates connected” và “No notifications yet”; Tab qua các control, nhấn Escape và xác nhận focus trở lại nút mở panel.
- **BLOCKED:** production Wazuh event chain (Collector disabled và chưa có phê duyệt ghi event live). Không tạo fixture/giả alert và không sao chép dữ liệu UAT sang production.

## Notification center keyboard/focus review — 2026-12-22 16:54 UTC

- **Target:** current-source UAT Dashboard at `127.0.0.1:5175`; this remains the isolated `cyberlab_test` UAT process/schema recorded above, not production `cyberlab`.
- **PASS:** notification trigger exposed the accessible name `Notifications, 1 unread`; opening the panel showed `Live updates connected`, a labelled severity combobox, labelled Sound checkbox, Close and Mark all as read controls, and one existing UAT alert. Unread count stayed at 1; no read/clear action was activated.
- **PASS:** keyboard traversal reached Close notifications, Minimum severity, Sound, Mark all as read and the alert row in DOM order. Escape closed the panel and returned focus to the Notifications trigger.
- **NOT RUN:** actual Narrator speech remains unverified. Narrator was launched, but Computer Use audio capture returned `Computer audio recording requires a model that supports audio input`; an accessibility tree cannot establish spoken output. Owner listening is still required for this final assertion.

## Current-source dashboard and UAT target recheck — 2026-12-22 17:15 UTC

- Opened the isolated current-source dashboard at `http://127.0.0.1:5175/dashboard` in a temporary in-app browser tab. The Dashboard loaded under the existing UAT Admin session; no form or state-changing control was used.
- **PASS — database target and role separation:** a read-only connection check confirmed loopback PostgreSQL database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic revision `20261221_03`, non-superuser runtime role and a separate migration role. Runtime-role access to `alembic_version` was denied as intended; the revision was read through the migration role. No data was written.
- **PASS — current-source dashboard render:** persisted UAT summary and navigation rendered; browser console had zero errors/warnings. UAT records displayed here are not production or live-event evidence. Notification/unread or other application state was not modified.
- Narrator speech remains **NOT RUN**; no audio recording or human listening evidence was obtained in this check.


## Current-source availability check — 2026-12-22 17:47 UTC

The current-source UI responds at `http://127.0.0.1:5175/` (HTTP 200); its API at `http://127.0.0.1:8012/api/v1/health` returns HTTP 200 and OpenAPI has 78 paths. Both listeners bind to `127.0.0.1`. A separate read-only DB guard verified the current UAT schema and revision `20261221_03`; no browser action or database write occurred in this refresh. Existing alert records/checkpoint are historical test state and are not counted as a new live event. Actual Narrator speech remains NOT RUN.

## Current-source Admin smoke and 390px layout — 2026-12-23 05:22 UTC

- The guarded current-source UAT startup passed for `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, Collector disabled and VM-job worker off. UI/API were available on `127.0.0.1:5175` / `127.0.0.1:8012`.
- Admin login reached `/dashboard`; the dashboard and navigation rendered. At viewport width 390 CSS px, document width was 375 px and horizontal scroll was absent. Sign out returned to `/login`.
- This is a narrow current-source smoke check, not a rerun of prior role, CRUD, CSV, dialog, or notification assertions. Existing alert and incident rows shown by the UAT database are not evidence of a new production event. Narrator spoken output remains NOT RUN.

## Current-source UAT schema correction and browser lock — 2026-12-23 06:05 UTC

- A read-only inspection of the previously running API process environment showed that `8012` used `cyberlab_test` but had no PostgreSQL `search_path` override; an authenticated connection therefore selected `public`. That pair was disqualified for further UAT writes, and its exact project Uvicorn/Vite processes were stopped. Ports `8012/5175` are closed.
- A guarded replacement is running on loopback API/UI `8013/5176`. Pre-start checks verified `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Alembic `20261221_03`, distinct non-superuser runtime/migration roles and runtime table access with that schema selected. The live API process environment was checked: database target and `PGOPTIONS` match; job, Wazuh Collector and resource metrics workers are disabled. UI root and proxied health return 200; OpenAPI has 78 paths.
- Computer Use captured the Windows lock screen asking for the owner PIN. No PIN was entered and no browser input was sent. **BLOCKED:** interactive Browser UAT must wait until the owner unlocks Windows. Use `http://127.0.0.1:5176/` after unlock; do not use the retired `5175/8012` pair.
- No UAT login, session, event, or application record was written in this check. Narrator speech remains NOT RUN.

## UAT availability and locked desktop refresh — 2026-12-23 06:17 UTC

- Read-only checks reconfirmed UAT API `8013` health `ok`, UI `5176` HTTP 200, OpenAPI 78 paths; `8012/5175` remain closed.
- Computer Use re-observed Chrome with the Windows PIN lock screen in front. No click, typing, login, or session change was made. Browser acceptance still needs the owner to unlock the desktop.
- Windows `WazuhSvc` and `VMAuthdService` remain Stopped; `vmrun list` returns zero VMs. No owner-run elevated diagnostic or VM helper output has arrived.

## Browser automation retry — 2026-12-23 06:21 UTC

- The isolated UAT endpoints remain available: `http://127.0.0.1:5176/` and `http://127.0.0.1:8013/api/v1/health` both returned HTTP 200.
- Computer Use enumerated one Chrome window, but activation failed twice with `failed to activate captured window`. The documented retry limit was reached, so no click, keystroke, login, or other browser action was attempted. No Browser Use connector or installed Playwright/Puppeteer package is available in this workspace.
- Interactive assertions and Narrator speech remain **NOT RUN**. The frontend has no Playwright/Puppeteer dependency and no Browser Use connector is exposed. Owner can continue UAT manually at `http://127.0.0.1:5176/`; the current pair was previously verified against the isolated `cyberlab_test` schema, and the old `5175/8012` pair must not be used.

## Current UAT target guard and browser state — 2026-12-23 06:43 UTC

- **PASS — current process target evidence (read-only):** backend listener `127.0.0.1:8013` is the project virtualenv Uvicorn process. Its parent launch command checks the test URL host/database (`127.0.0.1` / `cyberlab_test`), sets `PGOPTIONS` to schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, disables job/Collector/metrics workers and binds loopback. A direct SQL read-only query returned `database=cyberlab_test`, the expected schema and runtime role `cyberlab_app`; UI/API returned 200. No database write occurred.
- **BLOCKED — browser control:** fresh Chrome observation showed `chrome://profile-picker/`, not the CyberLab page. Guest Mode click failed with exact error `failed to activate captured window`; after fresh app/window enumeration and re-observation, one retry failed with the same error. The chooser remained unchanged. No credentials or application form were entered. Stop further Computer Use attempts until a usable browser window is available.
- Prior recorded UAT assertions remain as dated evidence; they were not repeated. Narrator speech remains **NOT RUN**.

## Computer Use refresh — 2026-12-23 09:46 UTC

- `list_apps` exposed Edge only; its selected window title showed an open PDF, and the Edge window was minimized. `get_window_state` reported `window is minimized`; activation failed with `failed to activate captured window` both before and after refreshing the returned window handle. No browser navigation, click, typing, login, or app-state mutation occurred.
- Stop further automation attempts under the documented retry limit. Existing Browser UAT PASS evidence was not repeated or invalidated. Narrator speech remains **NOT RUN** and requires the owner to listen for the accessible page/dialog announcement.

## Current-source isolated smoke — 2026-12-23 (recorded 10:07 UTC)

- **PASS — target guard:** the temporary current-source API/UI pair was started with the test database guard: `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, distinct non-superuser runtime/migration roles, Collector/jobs disabled and loopback listeners. No production connection or write was used.
- **PASS — browser smoke:** Admin sign-in reached `/dashboard`, the persisted test-schema dashboard rendered, and Sign out returned to `/login`. This was a smoke check only; it does not repeat the earlier role matrix, dialog, CSV, keyboard/focus or 390px assertions.
- Existing dashboard rows belonged to the isolated UAT schema and are not genuine Wazuh alerts. No new alert, incident, notification or production data was created. Temporary UI/API ports 5175/8012 were stopped and verified closed; the owner UAT pair 5176/8013 was left running.
- **NOT RUN — Narrator:** actual spoken announcement was not captured. Owner must enable Narrator and listen to the Notifications control/status on `http://127.0.0.1:5176/users`, then report the exact announcement and Escape focus-return result.

## Read-only availability refresh — 2026-12-23 10:24 UTC

- Current-source UAT loopback UI `http://127.0.0.1:5176/` and API health `http://127.0.0.1:8013/api/v1/health` returned HTTP 200. The existing guarded UAT process remains separate from production; this availability request did not authenticate, submit forms, or write data.
- No role, CRUD, CSV, simulation, dialog, keyboard, focus, or responsive assertion was repeated. Their earlier dated results remain the evidence. Narrator speech remains **NOT RUN** and needs an owner listening check.
- Production Wazuh Agent heartbeat is independently confirmed, but there is still no genuine production FIM event; UAT data cannot substitute for that live evidence.

## Final isolated target refresh — 2026-12-23 16:31 UTC

- **PASS:** current-source UAT UI http://127.0.0.1:5177/ and API health http://127.0.0.1:8014/api/v1/health return HTTP 200. A read-only launch guard identifies cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, revision 20261221_03; Collector/jobs/metrics are disabled in the process environment.
- The IAB is prepared at http://127.0.0.1:5177/login; no credentials were entered and no new session or data write occurred. Earlier role, CSV, dialog, keyboard/focus and responsive PASS results were not repeated.
- **NOT RUN — Narrator:** owner must sign in using a known isolated UAT account, enable Narrator, open Notifications, listen for its accessible name/status and verify focus return after closing the dialog. Actual spoken output is an owner observation.
- Production Wazuh event ingestion and application records remain untouched; isolated UAT records are not evidence of a genuine security event. The separately observed pair 5175/8012 was not used because its database target is unverified.

## Availability and evidence refresh — 2026-12-23 16:51 UTC

- **PASS — availability only:** production UI/API on `127.0.0.1:5173/8000` and guarded isolated UAT UI/API on `127.0.0.1:5177/8014` returned HTTP 200. The UAT target guard had already established `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; no login, form submission, or test data write was made in this refresh.
- Previously recorded role, dialog, keyboard/focus, CSV, simulation and responsive results were not repeated. **NOT RUN — Narrator:** owner must hear the Notifications accessible name/status and confirm focus returns after closing the dialog. Do not mark speech as passed from DOM inspection alone.
- Genuine production Wazuh event flow remains untested: read-only Manager API inventory reports two active agents, while pinned SFTP metadata reports `alerts.json` absent. Collector remains disabled; isolated UAT rows are not a substitute.

## Current Browser UAT and live-source refresh — 2026-12-23 18:17 UTC

- Production UI/API at `127.0.0.1:5173/8000` and guarded isolated UAT UI/API at `127.0.0.1:5177/8014` each returned HTTP 200. All four listeners bind only to `127.0.0.1`; no UAT login, form submission, or database write occurred in this check.
- Computer Use selected the unique Chrome window, but activation failed with `failed to activate captured window`. A fresh window enumeration and one retry returned the same error; no navigation, click, typing, or login was attempted. Stop further automation attempts until the browser window is usable. Previously recorded Browser UAT PASS assertions are unchanged.
- Narrator spoken output remains **NOT RUN** and requires owner listening. Production genuine event evidence remains **FAIL/not verified**: the Manager root view now shows alert files, but the pinned SFTP reader still sees an empty source and production has 0 Wazuh alerts. Do not count UAT records as live-event evidence.

## Loopback health recheck — 2026-12-23 18:32 UTC

- Production UI/API (`127.0.0.1:5173/8000`) and guarded current-source UAT UI/API (`127.0.0.1:5177/8014`) all returned HTTP 200. The UAT launch guard remains associated with `cyberlab_test`; no login or data mutation was performed. Production/UAT listeners are loopback-only.
- No browser automation was attempted again after the prior activation failure. Existing dated role, dialog, CSV, simulation, keyboard and responsive assertions were not repeated. Narrator remains **NOT RUN** pending an owner listening check.

## Browser access check — 2026-12-23 18:41 UTC

- Production and guarded UAT UI roots returned HTTP 200; backend `/api/v1/health` returned HTTP 200 on ports 8000 and 8014.
- No Chrome window existed. A new Chrome window showed the locked Windows desktop; computer interaction stopped without opening a UAT URL, using credentials, or changing app state. No new Browser UAT assertions were run. The owner must unlock the desktop before interactive UAT can resume.

## Live runtime refresh — 2026-12-24 15:45 UTC

- **PASS — availability only:** production `/login` and API `/api/v1/health` return HTTP 200 on the loopback frontend/backend. The production Wazuh Manager API reports two active agents. The Collector is safely paused pending read-only SFTP source verification.
- **NOT RUN — authenticated production Browser UAT:** no current Admin session was used, and no alert page or CSV export was inspected in a browser during this refresh. Existing database evidence for the two existing FIM alerts does not by itself prove browser rendering or export behavior.
- The single existing policy remains disabled because its minimum-rule-level scope is global. Incident/notification effects, Narrator speech and app-mediated VM lifecycle remain **NOT RUN**; no owner acceptance is implied.

## Wazuh event availability refresh — 2026-12-24 16:05 UTC

- **PASS — production data is available for review:** the guarded Collector resumed from the existing no-gap cursor. PostgreSQL contains 347 alerts; the previously verified two genuine FIM alerts remain present. No authenticated browser session or CSV export was exercised in this refresh.
- **BLOCKED — source tail:** 3,835 bytes at the current Wazuh file tail have no newline and do not parse as a complete JSON object; no source or cursor repair was made. Use the two existing genuine FIM alert records for the browser assertion and do not create another marker until the tail is safely handled.
- **NOT RUN:** authenticated alert details/CSV, incident/notification effects, Narrator speech and lifecycle. The global policy remains disabled; no simulated or manually inserted live evidence was used.

## Production browser verification — 2026-12-24 23:15–23:18 +07

- **PASS — authentication navigation:** Admin sign-in reached `/alerts`; Sign out returned to `/login`. The temporary browser tab was closed after verification.
- **PASS — genuine persisted alert rendering:** filtering by the existing alert identifier returned a real Windows Agent FIM “File added to the system” event. Safe details showed the expected Agent and provider. Raw identifiers and machine paths are omitted from this report.
- **PASS — production dashboard:** the authenticated Dashboard rendered 347 persisted alerts, 2 medium and 345 low, with the Collector checkpoint healthy.
- **PASS — reports response and audit:** the Security alerts CSV export used `severity=medium`; production audit recorded `report.export` success with `row_count=2` and `filter_names=[severity]`. **NOT VERIFIED:** whether the temporary in-app browser saved a local CSV file; no new CSV was present in the host Downloads listing.
- **PASS — current downstream state:** Notification center reported 0 unread and no notifications; the Incidents page reported 0 incidents. The sole production policy remains disabled. These are accurate empty states, not a successful incident/notification propagation test.
- **BLOCKED — live Agent:** Security agents page and CA-verified Manager API both report the registered Windows Agent disconnected, last seen 15:49:46 UTC. Windows service is Running, but protected state/log files require Administrator access and the current user context was denied. Do not create a replacement marker until read-only Agent diagnostics and source-tail status are reviewed.
- **NOT RUN:** a new post-resume FIM event, resulting incident/notification, Narrator spoken-output assertion, and app-mediated real-VM lifecycle. No fixture or synthetic live record was used.

## Agent reconnect diagnostic — 2026-12-24 23:27 +07

Owner-run elevated diagnostics found repeated host-only duplicate-IP enrollment rejections after earlier TCP/1514 timeouts. The exact conflicting Manager record is not established yet. WazuhSvc remains running and no Windows/Manager configuration or registration was modified. Continue with the read-only Manager agent inventory below; do not remove an agent or re-enroll until reviewed.

## Khởi động lại UAT cô lập — 2026-12-24 17:24 UTC

- Khởi động backend UAT có guard đã vượt qua kiểm tra database chỉ đọc trên `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, role không-superuser và Collector tắt. Frontend/backend đều trả HTTP 200; listener chỉ bind `127.0.0.1` ở cổng 5177 và 8014.
- Computer Use không kích hoạt được cửa sổ Chrome vừa mở (`failed to activate captured window`) sau khi làm mới danh sách cửa sổ và thử lại một lần. Không điều hướng URL, đăng nhập, gửi form, tải file hoặc đổi trạng thái app. Không tính lần khởi động này là assertion Browser UAT.
- Các kết quả role, CRUD, CSV endpoint/audit, keyboard và responsive đã ghi ngày trước giữ nguyên. Narrator và VM lifecycle qua app vẫn **NOT RUN**.

## Isolated login accessibility and responsive check — 2026-12-24 17:45 UTC

- **PASS — test target:** a guarded read-only database check confirmed `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback-only database host and a non-superuser runtime role distinct from the migration role. The runtime role correctly cannot read `alembic_version`; revision was verified with the separate migration role in a read-only transaction.
- **PASS — login page accessible names and keyboard:** Username, Password and Sign in are exposed by the browser accessibility tree. Tab moves from Username to Password to Sign in.
- **PASS — empty-form validation:** activating Sign in with empty required fields produced the browser's “Please fill out this field.” message and focused Username; no credentials were entered.
- **PASS — responsive login at 390px:** viewport was temporarily set to 390×844. `documentElement.scrollWidth` and `clientWidth` were both 390, so no horizontal overflow was observed. Viewport was reset afterward.
- **PASS — browser console:** no console errors were returned for the login page.
- **NOT RUN — authenticated routes, role workflows, dialogs, notifications, CSV, simulations and Narrator:** no credentials were entered in this pass; these assertions remain separate. The browser tab is left at the UAT login page for owner continuation.

## UAT health and anonymous protected-route check — 2026-12-24 17:56 UTC

- **PASS — availability:** production API health at `127.0.0.1:8000`, UAT API health at `127.0.0.1:8014`, and UAT UI at `127.0.0.1:5177` each returned HTTP 200. All checked listeners are loopback-bound.
- **PASS — anonymous authorization:** unauthenticated `GET /api/v1/users?page=1&page_size=20` on the UAT API returned HTTP 401. No cookie, credentials, database write or test fixture was sent.
- **NOT RUN in this refresh:** authenticated role workflows and interactive assertions were not repeated; their prior dated UAT results remain PASS. HTTP 401 proves only the anonymous boundary, not each role's permissions.


## Authenticated UAT Dashboard render — 2026-12-25 09:37 UTC

- **PASS — UAT session:** owner signed into the isolated UAT page; the browser accessibility tree shows `/dashboard`, Overview, the notification control, five discovered VMs and five linked assets. API/UI are loopback on ports 8014/5177.
- **PASS — data boundary:** read-only runtime/migration checks confirm database `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, and non-superuser role separation. The displayed 2,408 alert / one incident summary is UAT data and is not production Wazuh evidence.
- This records only the newly observed authenticated Dashboard render. Previously passing notification, CSV, role, dialog, keyboard and responsive assertions were not repeated. Narrator speech and app-mediated VM lifecycle remain NOT RUN.

## Authenticated UAT notification center and Narrator boundary — 2026-12-25 09:49 UTC

- **PASS — UAT target/session:** the owner-confirmed Admin session remained at `http://127.0.0.1:5177/dashboard`; earlier target guard identifies the isolated `cyberlab_test` schema. No production endpoint or database was used for this UI check.
- **PASS — notification center opens and closes:** activating the accessible Notifications button exposed the notification panel, minimum-severity control, Sound checkbox, Mark all as read control, one existing UAT notification and the `Live updates connected` status. The panel was closed without marking the item read or changing notification data. This is UAT evidence only.
- **NOT RUN — Narrator speech:** Narrator did not appear as a targetable app/window. Two launch attempts did not expose a usable window. A later global-input attempt resolved to an unrelated Chrome window and stopped before sending any keypress; no unrelated page input or mutation occurred. Accessibility-tree visibility does not prove screen-reader speech.
- **Remaining UAT:** actual Narrator speech and app-mediated real-VM lifecycle are still NOT RUN. Existing role, CRUD, CSV, dialog, keyboard and responsive PASS evidence was not repeated in this check.

## Isolated responsive and notification keyboard refresh — 2026-12-25 11:14 UTC

- **PASS — target:** authenticated UAT page remained on loopback `127.0.0.1:5177`; the current guarded environment is `cyberlab_test` / schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`. No production DB target was used.
- **PASS — 390px responsive:** at 390×844, `innerWidth` was 390 and the document/body scroll width was 375; no horizontal overflow was observed. Viewport was reset after the check.
- **PASS — notification keyboard dismissal:** the existing Notifications panel was opened and Escape closed it; focus returned to the Notifications trigger and unread state stayed unchanged. No mark-read or other UAT mutation occurred.
- **NOT RUN — screen reader speech:** Narrator did not expose a targetable window and the available audio capture could not record system output. AX names/focus are not a substitute for speech. Keep this assertion open for owner-run Narrator verification.
- Existing role, CRUD, CSV and other interaction PASS results were not repeated. App-mediated live VM lifecycle remains outside browser PASS evidence.

## Browser window access retry — 2026-12-25 11:35 UTC

- **NOT RUN — new browser assertions:** Computer Use could enumerate one Chrome window titled `New Tab - Google Chrome`, but activation failed. A refreshed window selection and one retry failed the same way. No keys, clicks, navigation, form input or mutation were sent.
- Earlier dated role, CRUD, CSV, notification, responsive and keyboard evidence remains valid. This failed automation attempt does not change those results and does not verify the currently reported UAT Dashboard session.
- **OPEN:** owner-run Narrator spoken-output assertion and app-mediated real-VM lifecycle remain outstanding; lifecycle also requires the selected safe VM/action and the active host resource gate.

## UAT continuation interrupted — 2026-12-25 17:49 UTC

- **PASS — availability/target guard:** UAT UI/API listeners are loopback-only on ports 5177/8014 and returned HTTP 200. A separate read-only guard verified the configured `cyberlab_test` schema/revision. It does not prove that a browser session is open or that any UI assertion ran.
- The browser automation was stopped by physical Escape before the UAT URL loaded. No UAT page was inspected, no form or control was used, and no data changed in this attempt.
- Previously recorded PASS assertions were not repeated. Narrator speech and the real app-mediated VM lifecycle assertion remain NOT RUN; M07–M14 is not ready for owner acceptance.

## UI/API availability only — 2026-12-25 18:04 UTC

- Production UI/API and isolated UAT UI/API listeners remained loopback-bound; the two UI roots and two API health endpoints returned HTTP 200.
- This was an HTTP availability check, not a browser interaction. No page, role, control, dialog, export, keyboard, responsive, or Narrator assertion was run. Existing dated Browser UAT evidence is unchanged.
- Host RAM was 0.88/1.02/1.02 GiB available. No guest/lifecycle job was issued; the 4 GiB guest-start gate remains unmet. Narrator speech and owner acceptance remain open.

## Owner-run Narrator check — 2026-12-25 18:10 UTC

- **PASS — owner-reported speech/focus:** owner confirms Narrator spoke a label and Escape returned focus to the Notifications control on the UAT Dashboard.
- **NOT VERIFIED — exact spoken content:** the actual words for the page heading, Notifications control, panel heading and live-update status have not yet been recorded. Do not infer them from the accessibility tree.
- This was an owner observation on isolated UAT; no production data or VM lifecycle action was involved. The later live VMware lifecycle pass is recorded below; M07–M14 remains **NOT READY** pending exact accessibility evidence and owner acceptance.

## Live VM lifecycle verification after timeout correction — 2026-12-27 18:20 UTC

- **PASS — prior Start:** production Admin UI job `24a57047` on the owner-selected VMware `Ubuntu 64-bit` verified `stopped → running` (14.7 seconds).
- **Historical uncertain job, safely closed:** Restart job `c48f7953` exceeded the former 30-second process bound. It was not retried. A later read-only provider refresh observed stopped, and the job was closed unconfirmed.
- **PASS — post-fix live lifecycle:** Start job `aac74526` verified `stopped → running` (13.9 seconds); graceful Restart job `31f2dc49` verified `running → running` (47.6 seconds); graceful Shut down job `677a451f` verified `running → stopped` (41.8 seconds). A final provider refresh confirmed stopped. The Admin UI showed the corresponding `vm.job.complete` and enqueue audit events. Only this selected Ubuntu VM was power-cycled.
- **PASS — implementation regression and runtime:** lifecycle CLI bound is 90 seconds (runner ceiling 120); job lease is 300 seconds. M04 44/44, isolated PostgreSQL M05 4/4, full backend 194 passed + 13 subtests, Ruff and MyPy passed. Controlled runtime restart passed API health/UI readiness.
- At 18:20 UTC, fresh Wazuh ingest was blocked because the Manager VM was off and the elevated helper could not run. The later start and new-event result are recorded below.

## Live Wazuh reconnect and benign FIM evidence — 2026-12-27 18:26 UTC

- **PASS — Manager start:** started only the previously approved, exact `CyberLab-Wazuh` VMX using the located VMware CLI. `vmrun list` moved from zero to one running VM and listed only that VM. No network, guest configuration, or database migration was changed.
- **PASS — real Agent and collector:** read-only verified Wazuh Manager `4.14.11`, Windows Agent `001` `cyberlab-windows-host` active on `4.14.11`, and the production Collector checkpoint healthy/no-gap with history-skipped retained and source offset equal to file size. The guarded target was `cyberlab/public`, runtime `cyberlab_app`, loopback.
- **PASS — genuine event:** created one unique benign file marker in the already approved monitored FIM test directory and retained it to avoid a delete event. Wazuh generated alert `9053` (rule `554`, level 5) from Agent `001` at `2026-12-27T18:24:44.994Z`; PostgreSQL stored it as real source data.
- **PASS — production UI:** `/alerts` showed record `9053`, Agent `cyberlab-windows-host`, rule `554`, medium severity, source status `healthy`, and the matching latest-event time.
- **Scoped downstream status:** read-only production check found two policies, zero enabled and zero enabled auto-incident policies. No policy was changed; the new alert was not used to create a global incident or notification. The earlier genuine event `8521` retains its separately verified Incident/Notification/Audit/CSV evidence.

## Final live inventory synchronization and notification review — 2026-12-27 18:30 UTC

- **PASS — five real VMs and asset links:** read-only production DB inspection confirmed five active VM rows and a matching asset link for each. One `Refresh providers` action in the authenticated Admin UI completed successfully; Audit displayed `inventory.sync` with result `Success`.
- **PASS — Wazuh power state:** after refresh the UI changed `CyberLab-Wazuh` from stale `Unknown`/lock-marker reason to `Running` with VMware-confirmed explanation and available Restart, Shut down and Suspend actions. Current observations also showed Ubuntu, CentOS and Metasploitable2 stopped, and Kali suspended. No power action was issued for these four VMs during this refresh.
- **PASS — notification review:** the panel showed two unread incident notifications dated before Alert `9053`; the UI state was left unread. A DB read-only check confirmed Alert `9053` has zero incident links and zero direct notifications, matching the disabled policy state.

## Live Kali saved-state resume and lab topology — 2026-12-27 18:43 UTC

- **PASS — saved-state resume fix:** source review found that the VirtualBox adapter used `controlvm resume` for every resume action, although a saved VirtualBox machine must be restored with `startvm`. The adapter now selects `startvm <uuid> --type gui` for `suspended`/`saved` and keeps `controlvm resume` for a `paused` machine. Regression suite: 46/46; Ruff: PASS.
- **PASS — production UI/job/audit:** after a fresh provider refresh, one Kali Resume job `ef40994a` succeeded `suspended → running` in 25.9s. The VM Jobs page showed the provider-confirmed terminal result, and Audit Logs showed matching successful `vm.job.enqueue` and `vm.job.complete` rows. Kali is left running for owner use.
- **Historical failure preserved:** previous job `ed617857` failed with `incomplete_inventory`; it was not retried. This was an independent pre-dispatch inventory guard result, not evidence that a VM command ran.
- **BLOCKED — safe target testing:** read-only host VM configurations show Kali VirtualBox host-only plus NAT, but Metasploitable2 VMware NAT plus private LAN Segment. No shared isolated segment is confirmed and NAT egress is enabled. Did not start Metasploitable2, modify network/firewall/routes, or run any attack/simulation. A genuine target alert and live Simulation correlation therefore remain NOT RUN.
- **PASS — final backend regression:** 196 passed + 13 subtests after the correction; MyPy passed on 95 backend source files. One existing Starlette/httpx deprecation warning remains. Frontend source was unchanged.

## Isolated Alert → Incident → Audit browser UAT — 2027-01-02 02:48–02:57 UTC

- **PASS — target guard:** UAT UI/API ran on loopback ports `5177`/`8014`, against `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; the runtime role was non-superuser and the Collector was disabled. Production database `cyberlab` was not targeted for writes.
- **PASS — Admin browser flow:** from Alert `2408`, Admin opened “Create incident from this alert”; the form carried Alert ID `2408`, and the API created Incident `2`. The incident detail linked back to Alert `2408`; its audit view showed one successful `security.incident.create` entry.
- **PASS — persistence evidence:** a read-only query in the same guarded UAT schema confirmed Incident `2` linked to Alert `2408` and exactly one create audit. This is isolated UAT data, not a genuine live Wazuh alert claim.
- **NOT RUN — browser role denial:** a Viewer/browser session was not exercised in this pass. API/server RBAC and automated regression evidence remain separate and are not substituted for this browser assertion.
- **Environment left available:** current-source UAT URLs are `http://127.0.0.1:5177/` and `http://127.0.0.1:8014/api/v1/health`; both returned HTTP 200 after startup. No production database write or live VM action occurred.

## Production Admin event-chain verification — 2027-01-02 21:32–21:36 +07

- **PASS — Alerts:** after guarded cursor recovery and Collector restore, the authenticated production UI showed live Alert #9095, medium/rule level 5, Wazuh rule 554, `File added to the system`, Agent `cyberlab-windows-host`; source status was healthy.
- **PASS — Incident:** Incident #3 is `auto_created`, and detail links back to Alert #9095.
- **PASS — Notification:** panel showed the newly persisted “A security incident is ready for review” item; it was left unread.
- **PASS — Audit:** incident auto-create and both CSV exports have successful audit entries; policy enable/disable updates were visible in recent audit activity.
- **PASS — CSV:** Security Alerts CSV filtered to Security event + medium downloaded with 43 rows, includes 9095, and has no raw JSON column. Incidents CSV has three rows including Incident #3; the export does not include the alert link field.
- **Containment:** the approved threshold-5 policy was disabled after the one event. No triage, incident workflow edit, notification read, source edit, migration, network/VM change or Wazuh upgrade was performed.
- Overall M07–M14 remains **NOT READY** for acceptance; Kali-to-target simulation and owner acceptance remain open. Detailed evidence is `E-PROD-FIM-CHAIN-2027-01-02.md`.

## Alert triage and notification update — 2027-01-03 01:09 +07

- **FAIL observed before fix:** an Admin triage request returned 503. PostgreSQL logs identified the nullable joined-table `FOR UPDATE` error. The repository query is fixed and its PostgreSQL API regression passes, but the running production backend has not been restarted because automatic command review blocked the restart before it executed.
- **NOT RUN — live triage after deployment:** no triage status was selected or written by the agent. After restart, an Admin can retry the intended action on the same open alert and confirm a success response plus `security.alert.triage` audit.
- **Notification finding:** current socket state said “Live updates connected.” The recent alert has no linked incident and no notification row; the approved notification contract generates notifications for incidents, so no new item is expected for that alert. The UI now states this explicitly and serialized refresh prevents a concurrent realtime invalidation from being lost behind an in-flight REST read.
- **PASS — isolated regression:** backend 50/50 PostgreSQL cases and frontend 71/71, including the new race test. No production data was changed by verification.
