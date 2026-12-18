# CyberLab Manager — Milestone Task Plan

Kế hoạch này bám theo CyberLab Specification v2.0 trong `docs/architecture/project-structure.md` và `docs/09-roadmap.md`. Mỗi milestone chạy trên branch riêng. Chỉ thực hiện milestone vừa được người dùng phê duyệt; sau nghiệm thu phải dừng.

## Tổng trạng thái

- [x] **M00 — Architecture Standardization & Documentation Synchronization:** tài liệu đã được nghiệm thu và commit `5a58d48` đã push lên `feature/m00-architecture` ngày 2026-12-17; nhánh dựa trên `origin/main`, không force-push/merge.
- [x] **M01 — Infrastructure:** hoàn tất khảo sát chỉ đọc ngày 2026-12-17; báo cáo inventory chi tiết được giữ local/ignored theo quy tắc bảo vệ dữ liệu VM.
- [x] **M02 — Project Bootstrap:** hoàn tất bootstrap trên `feature/m02-bootstrap`; commit và push đã hoàn thành.
- [x] **M03 — PostgreSQL, Authentication and Access Management:** **ACCEPTED** bởi project owner ngày 2026-12-17; giữ M03 làm baseline đã duyệt cho M04–M06. Xem `docs/acceptance/M03-acceptance-report.md`.
- [x] **M04 — Hypervisor Integration — ACCEPTED 2026-12-18:** software gate VERIFIED; latest read-only smoke found 3 VMware VMs and 1 VirtualBox VM with stopped evidence; provider inventory complete. No real VM lifecycle action ran.
- [x] **M05 — VM and Asset Management — ACCEPTED 2026-12-18:** migrations `20261217_03` and owner-approved `20261218_01` are applied to `cyberlab`; post-migration schema, all 16 table row counts and runtime least-privilege grants were verified.
- [x] **M06 — Product UI Integration and Accessibility — ACCEPTED 2026-12-18:** full-source frontend typecheck/ESLint, 26 tests, production build (1607 modules), and isolated browser asset/dashboard workflows passed. Spoken screen-reader output and real VM lifecycle remain NOT RUN for the documented tool/safety boundaries.
- [ ] **M07–M14:** chưa bắt đầu.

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
- [ ] Real VM lifecycle acceptance — NOT RUN; no VM state changed under the explicit no-power-change boundary.

**Tiêu chí nghiệm thu:** end-to-end UI/API workflows, automated checks and accessibility/manual review; project owner accepted M04–M06 on 2026-12-18. Migrations `20261217_03` and `20261218_01` are deployed to `cyberlab`. Spoken screen-reader output and real VM lifecycle remain NOT RUN; real SQLite import also remains NOT RUN and requires separate approval. These limitations do not revoke the recorded milestone acceptance.

## Supplemental M04–M06 enhancements

- [x] **ENH-M05-M06-001:** explicit VM–Asset create/link/unlink/details flows, nullable guest/resource data, atomic linking, one-to-one/RBAC/audit enforcement and migration `20261218_01` verified in isolated PostgreSQL schemas and applied to `cyberlab` after approval. All 16 table counts were preserved. Write-flow browser verification used a disposable test schema; the subsequent live authenticated Dashboard and Host Resources pages were checked read-only. Four VMs lack configured capacity metadata and are shown as Unknown. Bulk registration is deferred.
- [x] **ENH-M04-M06-002:** dashboard, VM inventory and Host Resources use canonical PostgreSQL inventory; missing resource metadata stays unknown; uncertain jobs get read-only reconciliation without replay; alerts/network/audit UX and responsive/keyboard safeguards reviewed. Latest safe backend/frontend suites and host smoke pass.
- [x] **Owner acceptance:** project owner accepted M04–M06 on 2026-12-18. Real VM power changes and real SQLite import remain NOT RUN under their separate approval boundaries. Do not start M07.

## M07 — Wazuh Deployment

**Branch:** `feature/m07-wazuh`

- [ ] Xác minh supported Wazuh version và manager/agent OS bằng nguồn chính thức.
- [ ] Xác minh disk/resource budget và phương án OS thay thế nếu cần.
- [ ] Chỉ deploy manager sau khi người dùng duyệt thay đổi guest/software.
- [ ] Không triển khai Indexer/Dashboard trong MVP.

**Tiêu chí nghiệm thu:** deployment tương thích có bằng chứng; manager health xác minh được; không phơi backend ra guest; mọi VM change được duyệt trước.

## M08 — Security Agent and Lab

**Branch:** `feature/m08-security-lab`

- [ ] Chốt topology Metasploitable2 và phạm vi thử nghiệm với người dùng.
- [ ] Kiểm tra cô lập/no forwarding trước khi agent/lab changes.
- [ ] Enroll agent được duyệt và xác minh status/heartbeat từ Wazuh.
- [ ] Thực hiện một benign event thủ công đã được duyệt; không attack automation.

**Tiêu chí nghiệm thu:** isolation và quyền sở hữu target được ghi nhận; alert thật có source/time/evidence; không có hoạt động ngoài phạm vi.

## M09 — Security Alert Management

**Branch:** `feature/m09-security-alerts`

- [ ] Collector host-initiated read-only với pinned host key, least privilege, bounded polling/backoff.
- [ ] Checkpoint, partial-line/rotation handling, quarantine lỗi, size caps, stable dedup.
- [ ] Atomic transaction cho alert/checkpoint; normalized alert API list/filter/page/detail/triage.
- [ ] Fixtures có nhãn test và storage riêng khỏi live records.
- [ ] Test idempotency, recovery, schema validation, authorization và real event evidence.

**Tiêu chí nghiệm thu:** fake fixture tests pass; collector health/lag quan sát được; real alert chỉ đánh dấu đạt khi có evidence; không push API ra guest network.

## M10 — Incident and Policy Management

**Branch:** `feature/m10-incidents-policies`

- [ ] Incident CRUD/link alerts/assignee/comments/history/transition rules.
- [ ] Severity policies và at-most-one auto-incident per alert.
- [ ] Enforce analyst/admin roles, ownership, transactions và audit.
- [ ] Test valid/invalid transitions, duplicates, ownership và rollback.

**Tiêu chí nghiệm thu:** resolve cần resolution; close từ resolved; reopen cần reason; auto-incident idempotent; audit/history không thiếu.

## M11 — Real-time Notifications

**Branch:** `feature/m11-notifications`

- [ ] Persist notification theo user/read state/preferences.
- [ ] Authenticated same-origin WebSocket; Origin validation; broadcast sau commit.
- [ ] Reconnect/backoff và REST reconciliation; một shared frontend connection manager.
- [ ] Test quyền sở hữu, duplicate events, reconnect và commit ordering.

**Tiêu chí nghiệm thu:** không đọc chéo user; không phát raw log; notification phục hồi sau reconnect; latency được đo.

## M12 — System Integration

**Branch:** `feature/m12-system-integration`

- [ ] Tích hợp Dashboard/Monitoring, hypervisors/VMs, assets/networks, agents/alerts, incidents/policies, notifications, audit, reports và simulations.
- [ ] Implement filtering/pagination/loading/error/empty states theo contract.
- [ ] CSV formula safety; simulation correlation theo thời gian/target/source và manual confirmation.
- [ ] E2E workflow bằng fake integrations; authorized live workflow chỉ sau phê duyệt.

**Tiêu chí nghiệm thu:** API/UI flow end-to-end đạt; live/demo được phân tách; không có attack claim thiếu evidence; export an toàn.

## M13 — Testing and Optimization

**Branch:** `feature/m13-testing`

- [ ] Chạy unit/integration/frontend/type/build suites; khắc phục regressions.
- [ ] Review security controls, permissions, error leakage, secrets, command/path validation, CSV and logging.
- [ ] Đo latency/performance với sample count và môi trường cụ thể.
- [ ] Thu thập evidence cho live acceptance L01–L04 chỉ khi đã duyệt.

**Tiêu chí nghiệm thu:** kết quả PASS/FAIL/NOT RUN có lệnh/output; không fake evidence; blocker có owner/action; regression không còn lỗi nghiêm trọng chưa ghi nhận.

## M14 — Final Delivery

**Branch:** `feature/m14-final-delivery`

- [ ] Hoàn thiện setup/troubleshooting, kiến trúc, security, demo/report và hướng dẫn tiếng Việt.
- [ ] Tạo backup và xác minh restore trên bản sao tạm.
- [ ] Quét staged diff để loại secrets, DB, VMX path, UUID và lab details chưa duyệt công khai.
- [ ] Chuẩn bị GitHub sync/PR không force-push; merge chỉ sau user acceptance.

**Tiêu chí nghiệm thu:** operator khác có thể setup; backup/restore đã kiểm chứng; public files đã rà soát; báo cáo và demo có evidence thật.

## Quy tắc cập nhật trạng thái

- Chỉ milestone hiện tại được chuyển sang `in progress`.
- Check task/exit criterion chỉ khi có bằng chứng; ghi PASS/FAIL/NOT RUN thực tế.
- Kết thúc milestone: cập nhật PROGRESS.md và CHANGELOG.md, báo blocker/manual steps, rồi dừng chờ nghiệm thu.
- Không stage secrets/local inventory; không push/merge milestone chưa được duyệt.
