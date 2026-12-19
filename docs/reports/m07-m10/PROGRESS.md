# Tiến độ M07–M10

## Cross-milestone update — 2026-12-19

Các mục bên dưới giữ nguyên timestamp và là snapshot lịch sử của lần kiểm tra 2026-12-18. Lần xác minh mới nhất không thay đổi trạng thái owner: M07–M10 vẫn **chưa được nghiệm thu**. PostgreSQL đang ở `20261219_02` sau additive migration M11/M12 được owner chỉ đạo; 27 bảng hiện hữu giữ nguyên row counts. Full software regressions sau đó PASS (153 backend tests + 13 subtests; frontend 43/43), nhưng host read-only hiện không có Wazuh Windows service và cả hai hypervisor đều báo 0 VM đang chạy. Guest facts/network isolation, Wazuh source, genuine alert và owner UAT tiếp tục BLOCKED. Không khởi động VM hoặc tạo alert để thay cho bằng chứng thật. Trạng thái hiện thời và chi tiết M11–M14 ở [tiến độ mới nhất](../m11-m14/PROGRESS.md) và [bàn giao](../m11-m14/HANDOVER.md).

## Cập nhật hiện hành — 2026-12-19

- M03–M06 vẫn ACCEPTED; không mở lại các gate đã nghiệm thu. Bug `BUG-M04-002` đã được sửa trước đó và có regression cho state/action safety; real lifecycle UAT không được suy ra từ CLI smoke.
- Test evidence phần mềm: backend 144 passed + 13 subtests; frontend 38 passed; `npm ci`, whole-app strict JS/JSX typecheck, ESLint, production build, Ruff, Mypy, pip check, external-cache compileall và PostgreSQL test migration PASS.
- Production database `cyberlab` ở `20261218_03`. Backup được xác thực trước migration; 16 bảng hiện hữu giữ nguyên row counts; 10 bảng mới rỗng. Integration tests dùng `cyberlab_test`; không import SQLite hay ghi security event giả.
- App chạy loopback tại cổng 8000/5173. Health/UI/Swagger trả 200; security APIs không có session trả 401. Không có Wazuh Manager/agent, guest login hoặc real alert source; M07–M10 live acceptance vẫn BLOCKED. Chi tiết nguyên nhân/thủ tục ở `BLOCKERS.md` và `OWNER-UAT.md`.
- Assertion matrix 159 hàng: 143 PASS, 0 FAIL, 16 BLOCKED, 0 NOT RUN. M11 chưa bắt đầu.

Các mốc 2026-12-18 bên dưới là snapshot lịch sử, không mô tả trạng thái database/runtime hiện tại.

**Cập nhật:** 2026-12-18 23:27 UTC. M03–M06 giữ trạng thái ACCEPTED. M07–M10 chưa được owner nghiệm thu; không bắt đầu M11.

| Milestone | Software status (35 ticket headers) | Live status | Owner | Tóm tắt evidence |
|---|---|---|---|---|
| M07 | 3 VERIFIED, 4 BLOCKED | BLOCKED | PENDING | Adapter/security tests pass. Manager chưa cài. Guest Ubuntu đã được start/soft-stop một lần theo scope read-only; console dừng ở login nên OS release, actual guest capacity/routes/listeners và isolation unknown. Host config NAT + VMnet1; NAT có thể egress. Direct VirtualBox Kali startup succeeded; ACPI did not shut it down, so it is now in saved state (not running; resumes next time). At 23:14 UTC free RAM was 6.94 GiB; no VM is running and app ports are closed. Clean backend/frontend regression passes. Manager-only sizing/support and live gates remain BLOCKED. |
| M08 | 3 VERIFIED, 1 IMPLEMENTED, 3 BLOCKED | BLOCKED | PENDING | PostgreSQL inventory/API/RBAC có isolated tests; chưa enrollment agent hoặc tạo alert thật. |
| M09 | 10 VERIFIED, 0 IMPLEMENTED, 1 BLOCKED | BLOCKED | PENDING | M09-010 được nâng lên VERIFIED sau khi xác nhận browser-local cases, API contract, regression và full frontend checks; chưa ingest nguồn thật. |
| M10 | 6 VERIFIED, 2 IMPLEMENTED, 2 BLOCKED | BLOCKED | PENDING | M10-003 được nâng lên VERIFIED sau khi PostgreSQL-backed CRUD/RBAC/validation/persistence tests pass; recipient semantics và UI/live UAT còn mở. |

Rà soát ticket bổ sung lúc 23:27 UTC: 22 VERIFIED, 3 IMPLEMENTED, 10 BLOCKED trên 35 ticket. Đây là trạng thái software/ticket; M07–M10 live và owner gates vẫn BLOCKED/PENDING.

## Bộ kiểm tra cuối
- **Clean backend environment follow-up:** Python 3.14.3 temporary venv installed requirements-dev; pip check, Ruff, Mypy (56 source files), external-cache compileall and complete pytest passed: 144 tests + 13 subtests, one Starlette/httpx warning. The database guards limited tests to loopback cyberlab_test and distinct non-superuser roles. This supplements, but does not rewrite, M02 historical results.
- **Scoped guest inspection follow-up:** one VMware Ubuntu start and soft-stop completed under exact read-only approval. VMware Tools was running and DHCP lease existed; no guest credentials were entered. Running list is now 0; post-stop RAM 6.88 GiB and brief CPU mean 7.7%. Guest OS/resources/routes/listeners/egress are not verified. See TV-40 and M00-M10-CROSS-AUDIT.md.

- Backend full suite latest rerun at 22:39: `144 passed, 1 warning, 13 subtests passed`, exit 0 in 34.97 s.
- Isolated clean frontend `npm ci` from the checked-in lockfile added 180 packages; strict JS/JSX typecheck, lint, 38 tests and production build (1,612 modules) passed. No lockfile or active dependency-tree changes.
- Frontend browser-local AlertsPage verification covered loading, empty, error, pagination, filters, viewer restrictions, escaped untrusted text, cancellation and duplicate-submission protection.
- Ruff, Mypy (56 source files), `pip check`, `compileall` với cache ngoài source đều PASS.
- Local UI và health API: HTTP 200.
- Ticket assertion matrix: 159 hàng — 143 PASS, 0 FAIL, 16 BLOCKED, 0 NOT RUN. M07-003-T01 hiện BLOCKED vì actual Manager-only resource footprint chưa được đo; các BLOCKED còn lại là live/approval prerequisites. Xem `TEST-RESULTS.md` và `BLOCKERS.md`.
- Incident edits survive app recreation on the disposable PostgreSQL schema; this is software evidence, not a write to live `cyberlab`.
- Low-resource history: after the 15:42:43 UTC frontend run, RAM briefly fell to 1.68 GiB at 15:43 and was only 2.18 GiB at 15:52. Intensive checks were deferred until later host samples improved; they were rerun sequentially at 22:36–22:40 with free RAM 6.96–7.05 GiB and low CPU. Continue to preflight before any new intensive workload; defer below 2 GiB and release only agent-started temporary resources.
- Follow-up: backend pytest first passed 144 tests + 13 subtests after 4.90 GiB preflight. At 22:24 `MsMpEng` led the aggregate process counter while CPU was high; the later 22:35–22:36 Processor(_Total) cross-check measured 10.9–11.4%, after which frontend and backend full regressions were rerun successfully. No process or service was stopped.
- Resource-only samples at 22:27:36, 22:29:48, and 22:31:06 UTC measured 6.32, 6.53, and 6.27 GiB free RAM with CPU at 99–100%; they did not refresh provider/service/disk or change host state. CPU later eased and sequential checks resumed as recorded below.
- CPU counter cross-check at 22:35:58–22:36:00 UTC: Processor(_Total) 10.9%, 10.9%, 11.4%; formatted CIM reported 7%. Frontend checks ran sequentially at 22:36–22:38 with 6.96–7.05 GiB free and 1.4–13.4% CPU; backend full suite preflight 6.99 GiB/2.4% and postcheck 6.96 GiB/2.0%. No host process or service was stopped.

## Database / host safety

- Chỉ đọc `cyberlab`: Alembic revision `20261218_01`, không có bảng `security_%`. Không migrate, import SQLite hoặc ghi alert/incident thật.
- PostgreSQL 18 service đang chạy và listen trên loopback (`127.0.0.1`, `::1`, cổng 5432).
- VMware inventory/VMX và VirtualBox CLI được đọc chỉ đọc: 3 VMware guests đăng ký, 1 Kali VirtualBox `poweroff`, none running. RAM/CPU là metadata cấu hình; actual guest OS/free resources/routes chưa biết. Không đổi power state.
- Không có Wazuh Windows service tại lần đọc 22:34 UTC; không cài Manager, Agent, exporter hay dịch vụ mới.

## Git / trạng thái tiếp tục

- Branch `feature/m07-wazuh`; HEAD vẫn là baseline `7c9dba72ba2da793c4baa58a03b7adbedb7b030d` với thay đổi local chưa stage.
- `git diff --check` sạch; staged list rỗng; owner Git approval vẫn PENDING.
- Read-only fetch updated `origin/main` to `ea542de524a27b832b0d0b09d6425cf0a84c2565` (PR #5 merge). Local HEAD `7c9dba7` is an ancestor, so histories are not divergent; remote `feature/m07-wazuh` does not exist. No fast-forward, commit or push without the pending scoped Git approval.
- Owner review packet for the exact mixed M07–M14 worktree is maintained at `GIT-CHECKPOINT.md`; it records the path inventory and explains why shared files need patch-level separation for a M07–M10-only publication. No files are staged.
- Phần software verification độc lập đã chạy lại; live/owner gates không thể mở an toàn nếu chưa có guest/target và approval. Xem `RESUME.md` để tiếp tục sau prerequisites.
