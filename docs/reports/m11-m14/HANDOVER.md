# Bàn giao M11–M14 — 2026-12-19

## Core integration update — 2026-12-27 16:08 UTC

- Production Wazuh Manager 4.14.11 and Windows Agent 001 are online. After Manager restart changed source generation, the owner-approved gap rebaseline skipped historical `alerts.json` bytes and preserved 9,019 existing alerts plus 2 quarantine rows. The Collector then imported 16 new genuine records and reached healthy/no-gap EOF.
- One owner-approved benign FIM marker produced genuine alert #9039 (rule 554, medium), auto-created Incident #2, one notification and one success audit. Temporary policy #2 is disabled; no policies remain enabled. Existing alert source files and records were not removed.
- Simulation now provides read-only, bounded alert suggestions using session time plus exact asset identity; an authorized user confirms each match, which is revalidated and audited. `correlated_alert` completion requires confirmed evidence. No migration was needed.
- Targeted PostgreSQL Simulation test 1/1, frontend Simulation test 3/3, typecheck, Ruff and MyPy passed. Production API health and UI returned HTTP 200; OpenAPI contains suggestion/confirm routes.
- Final regression on 2026-12-27: backend 190 passed + 13 subtests; frontend 62/62; lint, full JSX/TypeScript typecheck, production build (1,620 modules), Ruff and MyPy passed. The backend suite ran against the isolated PostgreSQL test database.
- Owner-confirmed Browser UAT: Narrator announced the Notifications control label and focus returned after Escape.
- Git checkpoint `a81a693b00055b40c9178e9d349b9e3740f5be1d` is pushed to `origin/feature/final-live-integration`; no merge or force-push.
- Current limits: alert #9039 was verified in persisted production data but its browser CSV download was not repeated; real app-mediated VM lifecycle was not executed. M07–M14 remain pending owner acceptance; M03–M06 remain ACCEPTED; M15 remains unopened.

## Bổ sung trạng thái — 2026-12-20 UTC

- Báo cáo gap closure cuối đã hoàn tất. Tổng trạng thái theo 37 ticket: 30 VERIFIED / 4 IMPLEMENTED / 3 BLOCKED; 112 assertion rows vẫn 97 PASS / 15 BLOCKED / 0 FAIL / 0 NOT RUN.
- Candidate local `logs/releases/cyberlab-mvp-gap-final-20261220-r1.zip` có 400 source files + manifest; SHA-256 `f644017adc9f7d7c6e555971a803cae28abb7ecc5b24cac6f35a3fb661eaff23`. Package integrity PASS; chưa clean-extracted/deployed/published.
- M14-007 software handover đã VERIFIED; live BLOCKED và owner PENDING. M07–M10 và M11–M14 chưa được nghiệm thu. Snapshot chi tiết tại `../final-integration/FINAL-ACCEPTANCE-REPORT.md`.
- Working tree hiện không còn khớp RC r14; production `cyberlab` vẫn `20261219_02`, local Alembic head `20261221_01`, nên không dùng phần đồng bộ lịch sử dưới đây làm current source parity.

## Kết luận

- **M03–M06:** giữ trạng thái ACCEPTED theo xác nhận trước đây của project owner.
- **M07–M10:** software đã được kiểm tra; live/owner acceptance vẫn BLOCKED.
- **M11–M14:** 29 ticket VERIFIED, 4 IMPLEMENTED, 4 BLOCKED; owner acceptance PENDING.
- **Khuyến nghị:** **READY FOR SOFTWARE REVIEW; NOT READY FOR LIVE ACCEPTANCE.** Không có milestone M07–M14 nào được tự động nghiệm thu.
- Không bắt đầu M15; không publish Git, merge `main`, tạo tag, import SQLite, tạo live alert, cài Wazuh/Prometheus/Grafana hoặc đổi power state VM.

## Chức năng đã hoàn thành

- M11: notification persistence theo user, preferences/read state, authenticated WebSocket, post-commit dispatch và REST reconnect reconciliation; dedupe và cleanup được kiểm thử.
- M12: API-connected security/incident/policy views, simulation metadata-only workflow, filtered role-scoped CSV export và UI coverage matrix. Đã khép các gap trước đó: audit actor/time filters, RBAC-protected safe alert detail, exact alert-to-incident navigation, incident notification links preserve exact incident ID and auto-select only for authorized managers; viewer receives summary only. Simulation evidence displays UTC session/event/link times with match method and reason, preserves Unknown, and labels source/target separately without implying an attack path. Không có shell/attack runner hoặc VM executor trong simulation.
- M13: full PostgreSQL suite, restore rehearsal, type/lint/build/security regression, bounded latency/resource evidence và blocker runbooks.
- M14: operational/backup/restore documentation, scoped decision packet, factual demo guide và local release candidate có per-file SHA-256 manifest.

## Kiểm thử và số liệu

- Đối chiếu trực tiếp các ticket cho thấy **97 PASS / 0 FAIL / 15 BLOCKED / 0 NOT RUN trên 112 rows**. Một assertion M11-008-T03 gộp kiểm tra keyboard/accessibility với screen-reader speech chưa nghe/xác minh; giữ BLOCKED cho tới khi có UAT thật. BLOCKED không được tính là PASS.
- Backend workspace và candidate r5 sau notification fix: mỗi suite **153 passed + 13 subtests**, exit 0; một cảnh báo Starlette/httpx deprecation. Candidate là source archive đã giải nén; test URLs chỉ tới loopback `cyberlab_test` với runtime/migration roles khác nhau, và `DATABASE_URL` trong process test được override sang test role.
- Ruff PASS; mypy toàn app/tests/migrations: **103 files PASS**; compileall dùng bytecode cache ngoài source PASS; pip check PASS.
- Frontend workspace sau sửa simulation timeline: **51/51 tests**, strict JS/JSX typecheck, ESLint và Vite production build 1,618 modules PASS. Candidate r5 clean `npm ci` trước đó thêm 180 packages không đổi lockfile; 50/50, typecheck, lint, build 1,617 modules và `npm audit` 0 vulnerabilities PASS. Candidate r6 full backend suite sau fixture cleanup PASS: 153 tests + 13 subtests trên loopback `cyberlab_test`; runtime/migration users tách biệt.
- Extracted candidate Vite preview trả HTTP 200 trên loopback port 4173. Preview process do test khởi động đã dừng; listener không còn.
- 30 request alert API trong `cyberlab_test`: p50 11.33 ms, p95 12.00 ms, max 83.23 ms. 10 notification fixture events: p50 13.25 ms, p95/max 54.35 ms. Cả hai đều là fixture/test DB, không phải live Wazuh SLA.
- Xem chi tiết lệnh và kết quả trong [TEST-RESULTS](TEST-RESULTS.md), trạng thái theo từng ticket trong [PROGRESS](PROGRESS.md), và [EVIDENCE-INDEX](EVIDENCE-INDEX.md).
- Trình tự live integration, migration, backup/rollback và nghiệm thu M07–M14 được tập hợp tại [M07–M14 Live Integration Plan](M07-M14-LIVE-INTEGRATION-PLAN.md); đây là kế hoạch có cổng phê duyệt, không phải bằng chứng rằng các thao tác live đã xảy ra.

## Database, host và runtime

- PostgreSQL Windows service đang chạy; các listener PostgreSQL là `127.0.0.1:5432` và `[::1]:5432`.
- Trong smoke check cuối, phát hiện API process cũ dù source/test và Vite đã có exact incident navigation. Tôi xác minh PID/start-time là đúng tiến trình CyberLab, không có kết nối UI/API đang mở, rồi đọc `vm_jobs` bằng transaction chỉ đọc: `succeeded=1`, `uncertain=1`, không có `queued/running`. Tôi restart đúng các tiến trình được `logs/*.pid` quản lý bằng script của dự án. Sau restart, Health `ok`, Swagger OpenAPI công bố `incident_id` tùy chọn với giới hạn 1..2147483647, UI HTTP 200 và hai link thông báo được Vite phục vụ; listener chỉ bind `127.0.0.1`. Trạng thái các job không đổi. Không có migration, lệnh provider VM hay thay đổi dữ liệu hàng đợi/audit/notification.
- `cyberlab` ở Alembic revision `20261219_02`; `--verify-head` PASS. Migration additive M11/M12 đã chạy sau backup và theo chỉ đạo trước đó. 27 bảng cũ giữ nguyên row counts; không import SQLite; không ghi alert, incident, notification hoặc simulation record thật.
- Runtime role và migration role vẫn tách biệt; không tăng quyền. Kiểm tra chỉ đọc xác nhận `cyberlab_app` không đọc được Alembic metadata (đúng least privilege), còn `cyberlab_migrator` đọc revision `20261219_02` và không có quyền superuser/CREATEDB/CREATEROLE. `cyberlab_test` là target của automated tests.
- Read-only host probes: VMware CLI và VirtualBox CLI có mặt, mỗi hypervisor báo 0 VM đang chạy; Windows Wazuh service count là 0. Không gọi power command.
- CyberLab đang phục vụ trên loopback: [UI](http://127.0.0.1:5173), [Swagger](http://127.0.0.1:8000/docs), [Health](http://127.0.0.1:8000/api/v1/health). Ba URL trả HTTP 200.

## Release candidate

- Candidate cũ `cyberlab-m11-m14-rc-20261219.zip` đã bị xác định stale: manifest thiếu cập nhật ở 34 file so với workspace, gồm source M12 và acceptance/report evidence. Không dùng gói cũ.
- Clean-tested source candidate r5 is a local ignored artifact under `logs/releases`; its ignored `.sha256` sidecar records the archive digest. It has 384 project files plus its manifest and passed extracted frontend/backend verification.
- Final report-complete archive r12 is a local ignored artifact under `logs/releases`; exact digest is stored in its ignored `.sha256` sidecar. Its manifest, exclusions and path safety were verified after build; backend source matches tested r6 and the three reviewed frontend additions/changes passed the 51-test, typecheck, lint and build checks. Local only; not published.
- Gói không được chứa `.env`, database/dump, logs, `node_modules`, build output, cache, inventory local hoặc VM disks.
- Isolated candidate extraction and `node_modules` remain under ignored `logs/releases/extracted-r5`; excluded from the final ZIP. No unrelated processes were stopped.
- Sidecar là nguồn hash có thẩm quyền; không nhúng hash của ZIP vào chính ZIP để tránh self-reference.

## Blockers thật sự còn lại

Phần software có thể kiểm thử an toàn đã được chạy. Các prerequisite live/browser/owner sau đây cần bằng chứng hoặc quyết định thực tế; không thay chúng bằng fixture hoặc kết quả suy diễn:

1. **M07–M10 guest/Wazuh:** chưa có guest console/source đăng nhập, OS/resources/routes/isolation chưa xác minh, không có Wazuh Windows service hay genuine event. Cần thực hiện O-01..O-04 trong [OWNER-APPROVAL](OWNER-APPROVAL.md) và các lệnh read-only/benign trong [OWNER-UAT](OWNER-UAT.md).
2. **M11 genuine alert-to-toast:** thiếu nguồn Wazuh thật và recipient group do owner chọn. Số đo fixture không thay thế yêu cầu này.
3. **M12 browser/accessibility:** API/frontend assertions PASS. Isolated headless CDP launch was rejected before process creation; the Computer Use skill returned Chrome but window activation failed twice after a refreshed retry. No UI interaction occurred; authenticated role matrix, CSV download, keyboard/focus, dialog/responsive and Narrator speech remain untested.
4. **M14 owner/Git:** demo/sign-off của owner còn pending. Working tree chưa stage; không commit/push vì chưa có phê duyệt publication cho exact file set.

Mỗi blocker có prerequisite và procedure cụ thể trong [BLOCKERS](BLOCKERS.md), [OWNER-UAT](OWNER-UAT.md) và [OWNER-APPROVAL](OWNER-APPROVAL.md). Không yêu cầu người dùng xử lý lại bất kỳ test phần mềm nào đã PASS.

## Git và thay đổi

- High-confidence secret scan trên 385 non-ignored project files: 0 matches, 0 database/VM/`.env` artifacts; gói r10 đã kiểm tra cùng các điều kiện loại trừ.

- Branch hiện tại: `feature/m07-wazuh`.
- HEAD tại lúc bàn giao: `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`. Đây là ancestor của `origin/main` (`ea542de524a27b832b0d0b09d6425cf0a84c2565`); không merge `main`.
- Source/docs cho M07–M14 còn local trên working tree; remote `feature/m07-wazuh` chưa tồn tại. Staged paths: 0. Không có commit/push mới.
- Danh sách đầy đủ path hiện tại, phân loại M07–M10 source với phần M11–M14 dùng chung, `git diff --check`, ancestry và điều kiện owner review nằm trong [Git checkpoint](../m07-m10/GIT-CHECKPOINT.md). Thay đổi M07–M14 cùng tồn tại trên branch nên không thể coi việc stage toàn bộ file-level diff là một M07–M10-only commit.
- Checkpoint đã chuẩn bị để review; active goal không cho stage/commit/push. Quyết định publication của owner vẫn PENDING.

## Manual acceptance

1. Mở UI ở `http://127.0.0.1:5173` và đăng nhập bằng session/tài khoản hiện có; không gửi password qua chat.
2. Thực hiện role-by-role checks, dialogs/cancel/double-submit, keyboard/focus, responsive layout, notification center, simulation metadata và tải CSV theo `OWNER-UAT.md`.
3. Dùng Narrator để kiểm tra output được đọc thực tế.
4. Chỉ sau khi guest/network/Wazuh prerequisites được xác minh, thực hiện một benign live event được owner cho phép và kiểm tra source ID → alert → notification/incident/audit.
5. Review report và diff; owner quyết định nghiệm thu. Git publication là quyết định riêng.
