# Bàn giao M07–M10

## Bản cập nhật hiện hành — 2026-12-19

- M03–M06 vẫn được giữ nguyên trạng thái ACCEPTED. Cross-audit đã rà lại M00–M10; M02 tooling gaps được đóng bằng kiểm tra cô lập và lỗi M04 `BUG-M04-002` đã có regression evidence. M01 guest-level route/isolation còn thiếu dữ kiện do không có guest login.
- PostgreSQL `cyberlab` đã lên Alembic head `20261218_03` sau khi tạo và xác minh custom-format backup. Migration chỉ bổ sung schema, giữ nguyên row counts của 16 bảng cũ; 10 bảng mới rỗng. Runtime role tiếp tục tách khỏi migration role, không ownership/inherited membership/DDL. Không import SQLite hoặc tạo alert/incident giả.
- Backend suite: 144 passed + 13 subtests, 1 warning. Frontend suite: clean `npm ci`, 38 tests, strict whole-app typecheck, lint và build PASS. Ruff, Mypy, pip check và compileall dùng cache ngoài repo PASS. Command/evidence trong `TEST-RESULTS.md`.
- Backend/frontend đang chạy loopback: `http://127.0.0.1:8000`, `http://127.0.0.1:5173`; Health/UI/Swagger HTTP 200; security APIs không có session HTTP 401. Điều này chứng minh startup và auth boundary, không chứng minh authenticated live workflow.
- Còn BLOCKED: không có guest credential/console session để xác minh OS, capacity, routes và isolation; do đó chưa thể cài Wazuh an toàn, enroll agent hoặc sinh genuine alert. Browser owner UAT cần người dùng đăng nhập cục bộ; actual screen-reader speech không khả dụng trong công cụ này. Exact commands/prerequisites được liệt kê trong `BLOCKERS.md` và `OWNER-UAT.md`.
- Git publication sẽ được hoàn tất sau staged diff/secret/ancestry review. M07–M10 chưa được owner nghiệm thu; M11 không bắt đầu.

Phần snapshot ngày 2026-12-18 bên dưới được giữ làm lịch sử; mọi claim về database revision, migration approval, startup và Git phải đọc theo bản cập nhật hiện hành ở trên và `TEST-RESULTS.md`.

## Bổ sung rà soát chéo — 2026-12-18 23:27 UTC

- M00 và owner-accepted M03–M06 được giữ nguyên. M02 clean-room tooling gaps đã được xác minh bổ sung bằng backend venv tạm và frontend copy cô lập: backend pip check/Ruff/Mypy/compileall/full pytest PASS (144 tests + 13 subtests); frontend clean npm ci/typecheck/lint/38 tests/build PASS.
- Ubuntu 64-bit VMware được start một lần theo phê duyệt read-only và soft-stop thành công. VMware Tools và DHCP lease hoạt động; cấu hình host là NAT + VMnet1, không có bridged NIC trong VMX đọc được. Guest dừng tại GNOME login vì không đăng nhập; không có guest OS release, free RAM/disk, routes, listeners hay egress evidence. VM hiện dừng; NAT có thể cho phép outbound nên isolation chưa được chứng minh.
- VirtualBox host recheck found VBoxSDS/VBoxSVC present; the previously reported RPC code was absent from the current service log. A direct VBoxManage start of Kali succeeded. ACPI did not shut down the guest after about 60 seconds, so savestate was used rather than hard power-off; VirtualBox now reports Kali `saved` and no running guests. It will resume from that state next time. The CyberLab job/API route was not invoked, so the app Start button is still unverified.
- Không cài Wazuh/agent, không migrate hay ghi cyberlab, không tạo alert giả, không thực hiện VM lifecycle acceptance, không commit/push và không bắt đầu M11. Human intervention còn lại chỉ gồm guest console login/decision về topology và các approval live được liệt kê trong BLOCKERS.md.

**Ngày kiểm tra:** 2026-12-18
**Nhánh:** `feature/m07-wazuh`
**Baseline trước thay đổi:** `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`
**Kết luận:** Software slices M07–M10 đã được triển khai và kiểm thử trong môi trường cô lập. **M07–M10 chưa sẵn sàng nghiệm thu end-to-end/live** do Wazuh, agent, migration live và owner UAT còn bị chặn. Không bắt đầu M11.

## Tóm tắt milestone

| Milestone | Chức năng | Software gate | Live gate | Owner |
|---|---|---|---|---|
| M07 | Wazuh settings, Manager API/SFTP read-only adapter, health/error boundary và provisioning review | VERIFIED cho adapter/settings tests; capacity/topology/version pin BLOCKED | BLOCKED: một guest đã được kiểm tra read-only nhưng chỉ tới login; Manager chưa có | PENDING |
| M08 | Agent persistence/namespaces/status, asset mapping, API/RBAC và UI | VERIFIED/IMPLEMENTED cho các ticket software đã liệt kê | BLOCKED: không có agent/enrollment hoặc alert thật | PENDING |
| M09 | Bounded reader/parser/quarantine, dedup/cursor/rotation, worker và alert API/UI | VERIFIED/IMPLEMENTED cho isolated PostgreSQL/fake-source cases | BLOCKED: chưa có source thật hoặc live DB schema | PENDING |
| M10 | Incident/policy CRUD, state history, assignment/comments/alert association, auto-evaluation và notification intent | VERIFIED/IMPLEMENTED cho isolated API/DB/RBAC tests | BLOCKED: chưa có alert thật, live migration hoặc owner UI UAT | PENDING |

35 ticket files có 159 assertion rows: 143 PASS, 0 FAIL, 16 BLOCKED và 0 NOT RUN. M07-003-T01 được chuyển BLOCKED vì chưa đo footprint Manager-only thực tế; official all-in-one requirements không thay cho phép đo đó. Sau rà soát bằng chứng hiện hành, có 22 ticket software VERIFIED, 3 IMPLEMENTED, 10 BLOCKED; M09-010 và M10-003 đã được nâng từ IMPLEMENTED sang VERIFIED theo các test case đã pass. M07-002 capacity/topology remains BLOCKED because guest configuration metadata is not guest OS/resource/network verification. Ticket status không đồng nghĩa owner acceptance. Chi tiết theo ticket trong `docs/tickets/m07-m10/BACKLOG.md`.

## Sản phẩm đã triển khai

- Backend Wazuh integration là opt-in; dùng HTTPS CA verification, version check, read-only API/SFTP, pinned host key, strict file path, timeout/size bounds và lỗi đã loại bỏ credential. Không dùng `shell=True` hoặc endpoint/path do UI nhập.
- Bounded security collector có advisory singleton lock, backoff, cursor/checkpoint, rotation/partial-record recovery, quarantine/dedup và transaction với alert/policy/incident/notification intent. Raw alert payload bất biến và không dùng làm nhãn/UI summary.
- PostgreSQL models/repositories/services/API cho agents, alerts, incidents và policies; server-side RBAC, validation, audit/history và viewer-safe incident summary.
- React agent/alert/incident/policy pages dùng API thật, không có mock alert/incident; viewer không tải analyst detail/assignee.
- Migrations `20261218_02` và `20261218_03` chỉ được xác minh trong `cyberlab_test` và disposable schemas. Không áp dụng lên `cyberlab`.
- M10-007 recipient logic hiện chỉ tạo notification intent cho active admin/analyst, loại viewer/operator. Product spec chưa chỉ rõ recipient roles; đây là assumption cần owner xác nhận trước live reliance.

## Kiểm thử cuối

- Backend full suite latest rerun at 22:39:11 UTC: **144 passed**, **13 subtests passed**, **0 failed**, **1 deprecation warning**, exit code 0 in 34.97 seconds. Preflight was 6.99 GiB free RAM and 2.4% mean CPU. The run used default sequential pytest execution and isolated `cyberlab_test` schemas.
- Incident app-recreation persistence check: **1 passed** on isolated PostgreSQL test schema; updated metadata, state, assignment, alert link and comment remained readable after constructing a new FastAPI app/client. No live DB write.
- Latest clean frontend validation in a unique temporary copy used the existing lockfile; `npm ci` installed 180 packages. Strict JS/JSX typecheck, ESLint, 38 tests (single worker), and Vite production build all passed; Vite transformed 1,612 modules. Workspace lockfile and active `node_modules` were untouched.
- Frontend test suite: **38 passed**, **0 failed**, exit code 0. The post-worker-cap rerun at 15:42:43 UTC used one Node worker after a 2.43 GiB free-RAM preflight and completed in 1.67 seconds.
- Browser-local AlertsPage acceptance: pending/loading, empty, HTTP error, pagination, viewer-forbidden actions, literal rendering of an XSS-shaped description, false-positive cancellation, and advanced filter query mapping were verified with fetch intercepted before the backend. A double-click reproduced duplicate triage writes; a per-alert in-flight ref now permits exactly one mutation. Agent ID validation accepts valid positive integers. No real alert/API/database data was read or changed; temporary harnesses were removed.
- Strict JS/JSX TypeScript check, ESLint, Vite production build (1,612 modules), Ruff, Mypy (56 source files), `pip check`, `compileall` với bytecode cache ngoài source: **PASS**.
- Local UI `http://127.0.0.1:5173` và health API `http://127.0.0.1:8000/api/v1/health`: HTTP 200. Đây không phải browser-authenticated M07–M10 acceptance.
- Public login keyboard/accessibility smoke (TV-18): accessibility tree named the Username/Password textboxes and Sign in button; prior Tab-order and 375 px checks passed with no horizontal overflow. During the latest isolated login-page review, the tree again exposed the named fields/button. No credentials were entered, no auth submitted and no database write occurred. Actual Narrator speech remains NOT RUN: launching Narrator exposed a process/window, but native UI automation returned `Accessibility state unavailable`; system-audio capture was rejected because this model lacks audio input. Narrator was closed with `Ctrl+Windows+Enter` and its process absence was verified. See TV-B06 for the exact remaining procedure.
- Read-only authenticated dashboard observation (TV-22): the existing Admin session rendered `/dashboard`; it displayed PostgreSQL-backed inventory observations, four VMs (0 running/4 stopped), available providers, host readings, no configured security source, zero alerts and one pre-existing uncertain job. No refresh/action/sign-out or data write occurred. This verifies only the dashboard view in an existing session; security pages and real alert UAT remain NOT RUN because the live schema/source is absent and approval is pending.
- Whole-project typecheck, lint (no warnings) and production build after the duplicate guard all exit 0.
- Ticket table tổng: 159 assertion rows; 143 PASS / 0 FAIL / 16 BLOCKED / 0 NOT RUN. M07-003-T01 remains BLOCKED until actual Manager-only resource footprint is measured safely.
- Isolated PostgreSQL filter tests verify severity, agent, rule, source IP, UTC time boundaries, triage state, compatibility alias, and invalid-input rejection.
- Một `StarletteDeprecationWarning` ghi nhận việc Starlette `TestClient` dùng `httpx` sẽ bị deprecate. Không ảnh hưởng kết quả; chưa đổi dependency.
- Lệnh chẩn đoán DB đầu tiên dùng SQLAlchemy URL scheme với Psycopg raw driver nên thất bại trước truy vấn; đã đổi scheme trong tiến trình chẩn đoán và truy vấn READ ONLY thành công. Không in URL và không có thao tác ghi. Xem `RECOVERY-LOG.md`.

## Feasibility / Wazuh (M07)

Provider inventory and registered VM metadata were checked read-only at 14:30 UTC and remain as summarized below. The provider/run-state sample at 2026-12-18 15:14:13 UTC showed Windows 11 Pro, 12 logical CPUs, 15.19 GiB visible RAM, 2.16 GiB free, CPU average 78.7% across five one-second samples, PostgreSQL 18 Running, no Windows Wazuh service and zero running VMware/VirtualBox VMs. A later resource-only sample at 15:36:58 UTC showed 2.20 GiB free and 80.7% average CPU across three one-second samples; this did not refresh provider/service state. Disk free space was last measured at 15:03 UTC: C: 20.69 GiB and D: 131.71 GiB. WSL Ubuntu and docker-desktop were Stopped at the earlier provider check. VMware has three registered VMX configs: CentOS 8 (2 GiB/2 vCPU; NAT + custom VMnet1), Ubuntu metadata (4 GiB/2 vCPU; NAT + custom VMnet1), and Metasploitable2 (512 MiB/1 vCPU; NAT + `pvn`). VirtualBox 7.2.20 has one registered Kali VM, `poweroff`, 4 GiB/2 vCPU, host-only + NAT. These are configured host-side values; no guest OS/version, free capacity or route was asserted. No VM power/configuration changed.

The owner clarified that the newest overall Wazuh release is not required and prefers a light footprint. Official versioned 4.14 documentation confirms a component-only plan: install `wazuh-manager=4.14.11-1` from the official 4.x APT repository on a confirmed Ubuntu 24.04 x86_64 guest, disable the Indexer connector, omit Filebeat/Indexer/Dashboard, and keep JSON alerts local. This resolves the earlier uncertainty about whether 4.14 documents a no-Indexer option. The 4.14 Quickstart's 4 vCPU/8 GiB/50 GB applies to all central components together; the vendor publishes no tested lower Manager-only sizing floor or explicit 4.14 maintenance duration. The resource-only sample at 15:36:58 UTC left 2.20 GiB RAM free (0.20 GiB over the defer floor) with brief CPU samples averaging 80.7%; no intensive workload or new guest was started. Guest OS/resources/routes, package signatures, and actual fit remain unknown. This is a deployment candidate, not authorization to start/configure a VM or install packages. No Wazuh Manager/Indexer/exporter was installed. See [M07-ACCEPTANCE.md](M07-ACCEPTANCE.md) and [M07-PROVISIONING-GATE.md](M07-PROVISIONING-GATE.md).

## Low-resource execution record

- Host has 16 GB physical RAM. Resource-only samples after the 15:42 frontend run: at 15:43:02 UTC RAM free fell to 1.68 GiB (below the 2 GiB floor; CPU mean 84.5%); after resuming, the 15:52:33 UTC sample showed 2.18 GiB free and 88.1% mean CPU. Backend-suite preflight at 22:16:56 UTC showed 4.90 GiB free with 100% CPU samples; after the 74.99-second run, the 22:18:34 UTC sample showed 5.42 GiB free and 100% CPU. At 22:23:58 UTC RAM was 6.29 GiB free; at 22:24:39 UTC CPU remained 100% and the leading process counter was Windows Defender `MsMpEng` at 1131.8% aggregate scale. Resource-only checks at 22:27:36, 22:29:48, and 22:31:06 UTC showed 6.32, 6.53, and 6.27 GiB free RAM; CPU means were 100%, 99.0%, and 100%, respectively. The last sample had three 100% readings. These checks did not attribute the later load or refresh provider/service/disk state. No process or service was stopped. These are brief samples, not sustained capacity benchmarks.
- CPU counter cross-check at 22:35:58–22:36:00 UTC showed Processor(_Total) 10.9%, 10.9%, and 11.4%; CIM reported 7% at 22:36. Process counters are on an aggregate multi-core scale (Idle was the largest), not a normalized system percentage. Subsequent frontend and backend preflights at 22:36–22:39 had 6.96–7.05 GiB free RAM and 1.4–13.4% CPU. Post-suite at 22:40:04 UTC RAM was 6.96 GiB and CPU averaged 2.0%. No process/service/VM was stopped; these are short samples, not a sustained benchmark.
- Frontend `npm test` is configured with `--test-concurrency=1`. Backend pytest has no xdist configuration and the recorded command used no parallel flag. Each future build or suite must be run sequentially after a fresh RAM preflight. If free RAM is below 2 GiB, defer new intensive work. Release only temporary services/VMs started by the validation agent, gracefully; do not stop user-owned processes or interrupt active workloads.
- After the CPU readings eased, clean frontend `npm ci`, full JS/JSX typecheck, lint, all 38 frontend tests, production build, and the backend full suite were rerun sequentially and passed. The only test warning is the existing Starlette/httpx deprecation. Defender and other user processes were left untouched; no VM/service or user process was stopped.

## Database và bảo toàn dữ liệu

- Kết nối read-only bằng `cyberlab_migrator` xác nhận DB `cyberlab` vẫn ở `20261218_01`; số security tables tìm được là 0.
- PostgreSQL integration suite dùng `cyberlab_test` với schema test; không đọc/ghi production DB qua test fixture.
- Không import SQLite, không chạy migrations M07–M10 lên `cyberlab`, không tạo alert/incident giả hoặc ghi dữ liệu live.
- Runtime/upgrade thật chỉ được tiếp tục sau khi owner duyệt backup/restore, exact migration/privileges và write scope; hiện `OWNER-APPROVAL.md` còn PENDING.

## Những mục chưa chạy hoặc bị chặn

| Status | Hạng mục | Lý do và thao tác còn lại |
|---|---|---|
| BLOCKED | Wazuh Manager/API live | Một guest đã được khởi động và soft-stop đúng scope read-only; console dừng ở GNOME login nên chưa có guest OS/resource/route evidence. Wazuh service chưa cài; exact package/service approval còn PENDING. Đăng nhập cục bộ vào guest, xác minh OS/resources/isolation, review package signature/support and rollback, rồi xin approval cụ thể trước khi cài và kiểm tra health/version/API bằng credentials local. |
| BLOCKED | Agent enrollment, benign FIM event và real alert evidence | Chưa xác nhận isolation/topology, chưa có agent và chưa duyệt exact VM/network/file path. Owner chọn topology, xác minh không bridged/egress, duyệt enroll và một benign event; ghi source/rule/agent/UTC evidence thật. Không chạy Kali exploit. |
| BLOCKED | Real alert ingest, checkpoint/restart và live dedup | Không có reader CA/host key/credential/path hoặc live source. Sau approval, poll giới hạn một lần trên nguồn thật, đối chiếu API/DB/checkpoint rồi thử restart. |
| BLOCKED | Migration M07–M10 trên DB hiện tại | `cyberlab` ở `20261218_01`, không có security tables; migration và data-write approval đang PENDING. Owner review backup/restore và exact SQL/grants; chỉ sau khi duyệt mới migrate bằng migration role. |
| NOT RUN | Authenticated browser UAT với real alerts/incidents | TV-22 read-only loaded `/dashboard` in an existing Admin session, but did not exercise security pages. `cyberlab` still lacks M07–M10 schema and no real security source is configured; no mutations were made. After migration/source approval, owner uses `http://127.0.0.1:5173` and performs `OWNER-UAT.md`. |
| NOT RUN | Actual screen-reader session | Narrator was launched and its process/window appeared, but CUA could not read its accessibility state (`Accessibility state unavailable for window 2099906`). Audio capture failed with `Computer audio recording requires a model that supports audio input`; no spoken output was verified. Public login accessibility-tree and keyboard checks in TV-18 are not screen-reader evidence. Remaining prerequisite: an audio-capable test session or owner-run Narrator check. Procedure: inspect login first; after live schema/UAT is approved, inspect authenticated agent, alert, incident, policy, dialogs, loading and error states; record spoken name/role/state and focus order. |
| BLOCKED | Git commit/push | Approval bundle PENDING; không stage/commit/push. `origin/main` hiện ở `ea542de524a27b832b0d0b09d6425cf0a84c2565`; local HEAD `7c9dba7` là ancestor, không có divergence; remote chưa có `feature/m07-wazuh`. Còn lại: owner duyệt chính xác diff và publish action. Không fast-forward branch, merge `main`, force-push hoặc rewrite history khi chưa duyệt. |

Mọi mục BLOCKED/NOT RUN và cách tiếp tục được liệt kê trong [BLOCKERS.md](BLOCKERS.md), [OWNER-UAT.md](OWNER-UAT.md), [OWNER-APPROVAL.md](../../tickets/m07-m10/OWNER-APPROVAL.md).

## Security / stability review

- Secret scan cuối trên 296 tracked/unignored repository paths (giá trị khớp không được in): không có private-key marker, AWS key pattern, GitHub token pattern hoặc credential hardcode. Detector nhận diện năm PostgreSQL URL validation strings chỉ trong test, sáu URL templates trong script provisioning (mật khẩu chỉ được nối từ giá trị sinh runtime), bốn scheme mentions trong tài liệu và một literal password test-only. `.env`, database và dump bị ignore nên không được quét hoặc in.
- Wazuh transport outbound từ host, verified CA/host key, timeout/read bounds, no arbitrary commands; collector disabled by default.
- Runtime RBAC server-side; raw evidence/history protected; viewer list trả exact safe summary, viewer detail/mutation bị 403 trong integration tests.
- Collector uses bounded polling, replay/idempotency and no deletion of source/audit history; no false alert/metric was generated.
- No database data, VM configuration/network/firewall or installed service changed. One approved Ubuntu read-only start/soft-stop and one Kali direct CLI startup/save-state diagnostic changed VM runtime state; both guests are currently not running. Kali remains saved, not powered off, and these actions were not CyberLab lifecycle acceptance tests.

## Kiểm kê thay đổi

- Backend: cấu hình và dependency (`backend/.env.example`, `backend/requirements.txt`, `backend/pyproject.toml`); router/lifespan và models; Wazuh adapter, security API/schema/repository/service/collector; migrations `20261218_02` và `20261218_03`; regression tests cho M03/M05 và bộ PostgreSQL/parser M07–M10.
- Frontend: route/layout và Alerts page; các trang security agents/alerts/incidents/policies, API integration, styles và package scripts cho kiểm tra frontend.
- Tài liệu dự án: `TASKS.md`, `PROGRESS.md`, `CHANGELOG.md`, `docs/04-api.md`, roadmap, ticket backlog M07–M10 và báo cáo dưới `docs/reports/m07-m10/`.
- Phần đề xuất M12A chỉ cập nhật trong `docs/09-roadmap.md` và `docs/architecture/decisions/ADR-002-prometheus-grafana-observability.md`. Không cài Prometheus, Grafana hoặc exporter.
- Danh sách đầy đủ theo trạng thái Git nằm trong working tree; không có file nào staged. Test fixtures không chứa dữ liệu từ database thật hoặc alert thật.

## Manual owner acceptance procedure

1. Review `BLOCKERS.md` and fill the exact targets/scopes/rollback fields in `OWNER-APPROVAL.md`; never send DB/Wazuh passwords or keys in chat.
2. The one-time diagnostic start approval is complete and the guest is stopped. To continue guest verification, log into the VMware Ubuntu console locally and run the read-only commands in `BLOCKERS.md`; do not share credentials. If another boot is needed, obtain scope for that exact start. Confirm OS, free CPU/RAM/disk, routes/listeners, and no bridge or out-of-scope egress before any Wazuh work.
3. After explicit approval, install only the pinned supported Wazuh components and restricted agent/reader. Verify Manager health/version and CA/host-key trust.
4. After explicit database approval and verified backup, apply the additive migrations with the migration role; check Alembic head, row counts and runtime grants.
5. Enable the collector with local secret settings; verify one genuine benign alert from source through PostgreSQL and UI, then dedup/cursor/restart behavior.
6. Owner logs into `http://127.0.0.1:5173` and checks agent status, alert details/triage, incident/policy, role boundaries and audit/history against `OWNER-UAT.md`. Also test keyboard/focus and screen reader.
7. Record actual evidence and decision. Keep M11 stopped until M07–M10 acceptance is explicitly recorded.

## Git and deliverables

- Diff is local and unstaged; `git diff --check` passes; staged set is empty; secret scan found no real secret (one reviewed empty-field regex false positive).
- Remote `origin` is `https://github.com/HHyter/CyberLab.git`; local HEAD is `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`, ancestor of current `origin/main` `ea542de524a27b832b0d0b09d6425cf0a84c2565` (PR #5 merge). No remote `feature/m07-wazuh` exists. No M07 commit hash or GitHub feature URL exists because approval is pending and work remains uncommitted.
- No force-push, merge to main, tag, commit or push occurred. `OWNER-APPROVAL.md` remains PENDING.
- Latest host verification (TV-44, 23:27 UTC): Kali remains `saved`, VirtualBox and VMware running lists are 0, and free RAM is 7.18 GiB. PostgreSQL is Running and bound only to loopback; app ports 8000/5173 are closed; Wazuh is absent. VBoxSDS was Stopped in the initial read-only sample and Running (Manual) after the VBoxManage read-only version/showvminfo/list queries; no explicit service control or VM power command was issued. Guest OS/resources/routes and isolation remain unknown; Kali resumes its saved session on next start.
- Final recommendation: **M07–M10 software is reviewable; the combined milestone is NOT READY for owner acceptance/live operation.** Wait for the scoped owner approvals and use `RESUME.md`; do not start M11.
