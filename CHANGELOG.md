# Changelog

Project changes are recorded by milestone. Entries describe committed or locally prepared work only; they do not imply a milestone has been accepted.

## Unreleased

### Final integration read-only checkpoint — 2026-12-21 08:05 UTC

- Production `cyberlab` was verified in a PostgreSQL read-only transaction and remains at `20261219_02`; the source head is `20261221_03`. Exact table counts and privilege facts are in ignored local evidence; no row payload was read and no migration ran.
- PostgreSQL 18.7 is running on loopback. The runtime role remains non-superuser without schema CREATE or audit UPDATE/DELETE. Runtime API processes still use old source. Host RAM is 4.31/15.19 GiB, below the 6 GiB guest-start gate.
- Đã tạo custom-format backup production trong thư mục riêng `%LOCALAPPDATA%\CyberLab\backups` có ACL giới hạn current account/SYSTEM/Administrators. Dump 128,583 bytes; SHA-256 `84e4a79520cc23d4a787fa9c6033ad2af32e8b1455e05b555a4a95b8b08863a8`; `pg_restore --list` 320 entries và data-only stream-to-NUL PASS. Không overwrite backup cũ, không restore và không migrate. `logs\backups` không dùng vì quyền BUILTIN Users rộng.
- Working tree: 93 candidate paths (70 tracked, 23 untracked), 0 staged. `git diff --check` and high-confidence secret scan PASS. The previous 17-file/2-commit/push approval is complete and does not cover this diff.
- Ghi nhận trong recovery log lỗi wrapper backup đầu tiên: SQLAlchemy connect hook đã mở transaction trước `SET TRANSACTION`; đổi sang Psycopg trực tiếp với exported read-only snapshot và backup đạt kiểm tra. Database không bị thay đổi.

### Wazuh compatibility and host preflight — 2026-12-20 22:11 UTC

- Làm mới đánh giá bằng tài liệu Wazuh chính thức: 4.14.11 là candidate cho contract collector 4.x; Wazuh 5.0 yêu cầu Indexer credentials/certificates và không tương thích drop-in. Hướng dẫn 4.14 chưa xác nhận topology bỏ cả Filebeat lẫn Indexer.
- Đo lại host chỉ đọc: 5.62 GiB RAM trống, CPU trung bình 5.8%, D: còn 127.62 GiB, không VM nào chạy và không có Wazuh service. Guest-start gate 6 GiB chưa đạt; không thay đổi VM/service/network.
- Package/signature chưa xác minh; không cài Wazuh. Git vẫn local, 91 candidate paths/0 staged; chưa commit hoặc push do phê duyệt cũ nêu tập/branch khác.

### Runtime and database read-only recheck — 2026-12-20 22:30 UTC

- Xác minh `cyberlab` vẫn ở `20261219_02`, thiếu các bảng/cột của local head `20261221_03`; không chạy migration. OpenAPI 8000/8011 vẫn dùng route set cũ (66 routes), không restart service.
- Host chỉ còn 5.43 GiB RAM trống; không bật guest. Chrome Computer Use activation lỗi sau một lần retry theo hướng dẫn; không phát sinh browser input hay UAT write.

### Sequential regression and isolated migration recheck — 2026-12-20 22:39 UTC

- Full backend suite PASS: 167 tests + 13 subtests, exit 0; isolated frontend suite 60/60, strict typecheck, lint và production build (1,619 modules) PASS. Ruff và MyPy 94 files PASS; còn một Starlette/httpx deprecation warning.
- Alembic `--target test` PASS tới `20261221_03` trong schema dùng một lần trên `cyberlab_test`, schema được cleanup tự động. Không chạy migration trên `cyberlab`.
- Compileall mặc định bị Windows WinError 5 khi thay `.pyc` hiện có; compileall với `pycache_prefix=.cache\python-bytecode` PASS. Không đổi ACL.
- Git vẫn 91 candidate paths/0 staged. Phê duyệt 17 paths chưa bao phủ working tree hiện tại; chưa stage/commit/push.
- Ancestry recheck: tree `HEAD` khớp `origin/feature/m07-wazuh`; 17 path delta từ `2b0de015` đã có trên remote. Push trực tiếp HEAD chỉ đưa 5 merge commits từ main, nên sẽ không dùng. Hai commit source/docs có thể dựa trực tiếp trên local M07 branch nếu 91-path scope được duyệt.

### Runtime and origin read-only recheck — 2026-12-20 22:56 UTC

- GET UI/health returned 200; the UAT origin `127.0.0.1:5174` passed an OPTIONS preflight to 8011. This did not submit credentials or retest login. OpenAPI on both backends is still the old 66-path set; source/runtime parity remains FAIL.
- VMware and VirtualBox report no running guests; PostgreSQL 18 is Running, Wazuh Windows service absent. RAM was 5.91 GiB free, still below the 6 GiB guest-start gate. No service, VM, database or network state was changed.

### Final integration gap closure — 2026-12-20

- Completed software implementations for asset groups/tags and composite VM restart. The restart workflow requires fresh provider state, graceful shutdown, positive stopped confirmation and final running verification; unknown/timeout does not auto-start or replay. Asset linking is not required for a permitted restart. Changes are tested only in isolated PostgreSQL test schemas.
- Added migration `20261221_03` after `20261221_01` and `20261221_02`; current Alembic graph has one head. Production remains at `20261219_02`; no new migration or application data was written to `cyberlab`.
- Final source checks: backend 167 passed + 13 subtests, frontend 60/60, strict full-source typecheck, ESLint, build (1,619 modules), Ruff, MyPy (94 files), compileall, Alembic graph/drift, diff check and custom secret scan all PASS. One Starlette/httpx deprecation warning remains.
- Read-only runtime refresh confirmed the old backend processes do not expose current working-tree routes. Host RAM is below the 6 GiB guest-start threshold; no VM was running and no Wazuh service was installed. No live Wazuh/alert acceptance is claimed.
- No Git history, production DB, VM power state or network was changed. The previous Git approval (17 paths, 2 commits, push to `feature/m07-wazuh`) does not cover the current 91-path working tree on `feature/final-live-integration`.

### Current-source integration review — 2026-12-20

- Isolated Browser UAT verified Admin network/interface/IP create, update, cancel-delete and audit persistence in a temporary `cyberlab_test` schema; schema and only the temporary 5175/8012 services were cleaned up.
- Added Audit UI filters and action labels for network, network interface and IP address records after the browser review found those entity types missing from the filter list.
- Frontend 57/57 tests, lint, strict typecheck and production build passed after the UI fix. No production migration, production data write, VM operation or Git history change occurred.
- Prepared local current-source RC r6 with 408 source files, internal SHA-256 manifest, 410 verified archive entries and external checksum sidecar; not deployed or published.
- Continued isolated browser authorization UAT for Analyst: Users/Roles are absent from navigation, direct `/users` is denied, and Reports/Profile render. Operator/Viewer current-source checks remain NOT RUN. Dropped the exact task-created schema in `cyberlab_test`; confirmed the temporary 5175/8012 listeners stopped while retaining pre-existing 5174/8011 sessions. Current host sample is 5.47 GiB free RAM, below the 6 GiB guest-start gate.
- A later current-source role-UAT attempt recreated only a disposable schema at Alembic head `20261221_02` and started loopback-only 5175/8012; health returned 200. Windows was locked, so Chrome could not enter Guest mode and no role login was attempted. Stopped those two processes and dropped the exact schema after the database/loopback/owner/revision guard passed. Operator/Viewer UAT remains NOT RUN until the desktop is unlocked; production data and Git history were untouched.
- Verified Wazuh 4.14.11 component-level install guidance: Manager package can be selected separately; Filebeat forwards to Indexer, Indexer integration can be skipped for unused vulnerability detection and the Manager connector can be disabled. The published quickstart sizing is all-in-one only; Manager-only capacity is not established.
- Tightened the Wazuh deployment evidence because the official 4.14 guide defines Wazuh Server as Manager plus Filebeat; omitting Filebeat remains unverified. APT amd64 repository metadata reports 4.14.11-1 size 642,427,378 bytes; GPG signature and package hash verification are NOT RUN because no verifier is available. Host snapshot at 21:07:24 UTC: 5.79 GiB free, below the 6 GiB guest-start gate; no VM/package/network operation occurred.
- Read-only host refresh at 21:15:41 UTC: 5.68 GiB RAM free, CPU mean 14% across three samples, 127.63 GiB free on D:, VMware and VirtualBox running lists both empty, and no Wazuh Windows service. Guest start remains below the 6 GiB gate. Git still has 71 unstaged candidates on `feature/final-live-integration`; the prior 17-file authorization does not match this branch/scope. Gpg4win was inspected in Winget metadata only and was not installed; Wazuh APT signature verification remains NOT RUN.

### M06 network inventory gap closure — local working tree

- Thêm migration PostgreSQL additive `20261221_02` cho `networks`, `network_interfaces`, `ip_addresses` với `CIDR`, `INET`, unique/FK/index constraints, quyền runtime table-scoped và `networks:manage` riêng cho Admin/Operator.
- Thêm backend REST CRUD, validation canonical CIDR/gateway/subnet, conflict guards và sanitized audit; nối Lab Networks UI với PostgreSQL API cho network/interface/IP inventory, giữ topology tĩnh tách biệt.
- PostgreSQL test schema `cyberlab_test`: 4/4 network integration cases PASS. Frontend: 57/57, strict typecheck PASS; full suite/build verification is tracked separately. Không migrate `cyberlab`, không đổi network/VM thật, không stage/commit/push.

### Final integration gap closure — 2026-12-20 UTC

- Thống nhất Dashboard/security aggregates với dữ liệu `security_alerts` và `incidents` đã lưu; giữ server-side permission filtering.
- Bổ sung Admin password reset với Argon2id, revoke sessions và audit redaction; bổ sung VM unregister bằng archive CyberLab-only, từ chối khi có lifecycle job active/uncertain.
- Bổ sung historical host metrics (append-only table, bounded API/query, opt-in sampler mặc định disabled) qua migration mới `20261221_01`. Migration chỉ được kiểm tra trong isolated test schemas; production vẫn `20261219_02`.
- Backend 159 passed + 13 subtests và frontend 54 tests cùng typecheck/lint/build/tooling checks đã PASS. Đây là local software evidence, không phải live acceptance.
- Bổ sung network inventory gap closure: test backend hiện 163 passed + 13 subtests; frontend 57/57, lint, strict typecheck, Vite build (1,618 modules), Ruff, MyPy 74 files, compileall và Alembic graph đều PASS. Production đang ở `20261219_02`; hai migration mới vẫn chưa áp dụng.
- Tạo gap register, live integration results, final acceptance report và resume checkpoint. M07–M14 chưa owner-accepted; không có Wazuh install, genuine alert, production migration, VM operation, Git publication hoặc M15.

### Historical live environment synchronization — 2026-12-21 local (superseded)

Snapshot này đã được supersede bởi phần “Final integration gap closure” ở trên. Chỉ giữ làm lịch sử của release candidate r14; không dùng để khẳng định source/runtime parity hiện tại.

- Verified release candidate r14 archive SHA-256 and all 386 manifest entries against the archive; current application source matches the candidate. `cyberlab` remains at Alembic head `20261219_02`, and `alembic check` found no schema changes. No production migration or fixture import was needed.
- Started the production backend/UI on loopback ports 8000/5173; UI, Swagger, OpenAPI and Health returned HTTP 200, and protected Users API returned 401 without a session. UAT remains isolated on 8011/5174 against `cyberlab_test`.
- Aligned the local project venv from Paramiko 4.0.0 to 5.1.0, matching the approved constraint and RC resolution. `pip check` and 28 Wazuh parser regression tests passed. Wazuh deployment remains blocked pending host RAM headroom and verified Ubuntu guest/SSH identity; no VM or Wazuh service was started.

### Final integration QA — 2026-12-20

- Fixed the Paramiko dependency range after the clean release-candidate audit found an advisory affecting releases through 4.0.0: `backend/requirements.txt` now allows `>=5.0,<6.0`. A clean Python 3.14 install resolved Paramiko 5.1.0; `pip-audit --strict` found no known vulnerabilities. Release candidate r14 passed backend/frontend regression, typecheck, lint, build and archive integrity checks. Full evidence and remaining live/UAT gates are in `docs/reports/final-integration/OVERNIGHT-QA-REPORT.md`; no Git history or production data was changed.

### M11–M14 blocker resolution — 2026-12-19

- Continued isolated Browser UAT in Incognito against a disposable `cyberlab_test` schema. Fixed the Simulation page VM inventory URL from `/api/v1/vms` (404) to `/api/v1/inventory/vms` (200); scenario loading now succeeds with the parallel inventory/session requests. Verified all four roles and sampled RBAC, role matrix, CSV download, notification empty state, session persistence, confirmation cancellation, metadata-only simulation create/start/finish with `unknown` evidence, Admin last-account protection and required-field validation. No production DB write, alert/incident, or VM power operation occurred. Workspace frontend: 51/51 tests, lint, typecheck and production build PASS. Exact 390 px, full keyboard, duplicate-submit, screen-reader speech and owner acceptance remain pending.
- Completed M11 notification persistence/API/WebSocket/reconnect and M12 security/simulation/report software slices. Added a bounded CSV API, role-gated pages, manual-only simulation metadata, and M12 UI coverage matrix; no VM command or synthetic live alert was added.
- Applied additive Alembic revisions `20261219_01` and `20261219_02` to `cyberlab` from `20261218_03` after the owner instructed autonomous blocker resolution and a custom-format backup was verified (280 archive entries; SHA-256 recorded in the local acceptance report). Counts across the 27 existing tables remained unchanged; one fixed manual-review scenario catalog row was added. No SQLite import or alert/incident/notification/simulation evidence was created.
- Fixed five Mypy issues in notification DML typing and PostgreSQL regression test narrowing; fixed `npm ci` EPERM by stopping only the tracked CyberLab servers that held Vite/esbuild files, then reinstalling 180 lockfile packages in the workspace. Lockfile was unchanged.
- Reconciled the audit UI/API contract and completed M12-004: read-only exact actor, action, entity, result and inclusive timezone-aware `from`/`to` filters are wired through PostgreSQL and the React page; no migration or live DB write. Added an RBAC-protected safe alert-detail endpoint/dialog, exact alert-ID filter for incident navigation, and actor/UTC incident timeline display. Backend workspace and extracted candidate r2: 153 passed + 13 subtests each; frontend workspace and r2: 48 tests, full typecheck/lint and 1,616-module build pass. Candidate `npm audit` found 0 vulnerabilities; clean `npm ci` added 180 packages. Full Mypy over app/tests/migrations passes (103 files); Ruff passes. R3 and final r4 report-complete archives were hash/path checked; final r4 backend/frontend sources match candidate r2.
- Fixed the notification destination gap: toast/history links retain exact alert/incident IDs, internal navigation preserves the query string, and incident links load the authorized exact record while viewer access remains summary-only. Added bounded `incident_id` filtering (1..2,147,483,647) and PostgreSQL RBAC/validation regression coverage. Targeted result: 1 PostgreSQL integration test PASS; frontend 50/50, typecheck and lint PASS. Completed M14-006 scoped decision/date fields without recording any pending owner decision as approval; ticket assertion now PASS. Current aggregate: 29 VERIFIED / 4 IMPLEMENTED / 4 BLOCKED; 97 PASS / 15 BLOCKED / 0 FAIL / 0 NOT RUN.
- Clean-extracted r5 passed lockfile install, frontend 50/50, typecheck, lint, 1,617-module build, audit (0 vulnerabilities), and backend 153 tests + 13 subtests on loopback `cyberlab_test`. Candidate r6 includes the final test-URL fixture cleanup and passed the full PostgreSQL suite. Earlier report-complete r7 passed independent manifest, exclusion, hash and tested-source checks; final report-complete r12 supersedes it with runtime refresh, UTC timeline, role-boundary, and corrected checkpoint evidence. Artifacts are local/ignored; no Git publication occurred.
- Built and verified a local M11–M14 release candidate with an internal per-file SHA-256 manifest and external archive hash sidecar; clean extraction passed frontend and backend verification and a temporary loopback preview. It is not published or deployed.
- Restarted the tracked local app after migration/dependency repair: UI, API and Health returned HTTP 200 and OpenAPI exposes M11/M12 routes. PostgreSQL listens only on loopback; no Wazuh Windows service or running VMware/VirtualBox VM was found. No VM power command was issued.
- Final local integration smoke detected an old API process missing the exact incident filter. After verifying tracked PID identities, zero active UI/API connections and a read-only queue with no queued/running VM jobs, restarted only the tracked CyberLab services. Health/OpenAPI/UI and loopback binding then passed; the existing succeeded/uncertain job counts did not change. No VM provider command, migration or live application row change occurred.
- Fixed the simulation timeline display: UTC is explicit for session, event and link timestamps; manual match method/reason are visible; Unknown stays Unknown and source/target labels do not imply an attack path. Full frontend regression passed 51/51, typecheck, lint and 1,618-module build.
- M11–M14 ticket status: 29 VERIFIED, 4 IMPLEMENTED, 4 BLOCKED; direct reconciliation of the 112 ticket assertions gives 97 PASS, 15 BLOCKED, 0 FAIL and 0 NOT RUN. Owner acceptance remains PENDING. Browser visual/accessibility and screen-reader acceptance, genuine Wazuh alert-to-toast workflow, M07–M10 live prerequisites, and Git publication are not claimed complete. No stage/commit/push, merge, tag or M15 work occurred. See `docs/reports/m11-m14/HANDOVER.md`.

### M07–M10 blocker recovery — 2026-12-19

- Applied additive Alembic revisions `20261218_02` and `20261218_03` to `cyberlab` after a fresh custom-format backup was validated. Existing application table counts were preserved; the 10 new M07–M10 tables are empty. Runtime role ownership, inherited privileges, DDL access and table-scoped grants were rechecked. No SQLite import or security event was written.
- Re-ran test-database migration, application migration idempotency/head verification, and the full backend PostgreSQL suite (144 passed + 13 subtests); frontend clean `npm ci`, strict JS/JSX typecheck, lint, 38 tests and production build passed in an isolated copy. See TV-45–TV-49.
- Started the local backend and frontend. Health, UI and Swagger returned HTTP 200; unauthenticated protected security routes returned 401. Wazuh Manager, agent enrollment and genuine alert evidence remain blocked by missing guest login/source access; no alert was fabricated. M03–M06 remain accepted; M11 has not started.

### Cross-milestone verification follow-up — 2026-12-18

- Rà soát lại trạng thái M00–M10. M02 clean-environment tooling gap được xác minh bổ sung: cài sạch backend dependencies vào venv Python 3.14.3 dùng một lần; pip check, Ruff, Mypy (56 files), external-cache compileall và toàn bộ PostgreSQL tests (144 passed + 13 subtests) PASS. Frontend clean npm ci, strict JS/JSX typecheck, lint, 38 tests và production build PASS. Không thay lockfile hoặc venv dự án.
- Theo phê duyệt read-only giới hạn, start/soft-stop VMware Ubuntu 64-bit một lần; VMware Tools và DHCP lease có mặt, console đến GNOME login. Không có guest authentication, cấu hình, package, network, DB hay dữ liệu nào thay đổi; OS release, route, resources trong guest và isolation vẫn BLOCKED.
- VirtualBox RPC diagnostic: VBoxSDS/VBoxSVC are available and current logs do not reproduce the reported RPC code. One direct VBoxManage start of Kali succeeded; ACPI did not stop the guest, so a VirtualBox savestate preserved it and released RAM. Kali is currently saved, not poweroff, and will resume on next start. The CyberLab API/UI lifecycle route was not invoked because that writes a real job/audit record.
- M03–M06 vẫn ACCEPTED. Không cài Wazuh, không chạy migration trên cyberlab, không tạo alert giả, không commit/push M07–M10 và không bắt đầu M11.
- Rà soát evidence hiện hành: M09-010 (Alerts UI) và M10-003 (Incident CRUD/API) có toàn bộ software assertions PASS, được chuyển từ IMPLEMENTED sang VERIFIED; M07–M10 tổng cộng 22 VERIFIED, 3 IMPLEMENTED, 10 BLOCKED trên 35 ticket. TV-44 xác nhận read-only VBoxManage/VMware inventory thành công, Kali vẫn saved, không VM đang chạy, PostgreSQL chỉ loopback; VBoxSDS được quan sát Stopped rồi Running (Manual) trong chuỗi CLI reads, không điều khiển service hoặc VM. Live/owner gates không đổi.

### M07–M10 software implementation and live acceptance gates — 2026-12-18

- Implemented Wazuh Manager read-only API/SFTP adapters with explicit 4.x version contract, CA and pinned-host verification, bounded reads, timeouts and redacted failures; source/collector remains disabled unless local settings are explicitly supplied.
- Added additive PostgreSQL agent, alert/quarantine/checkpoint, incident/policy/history and notification-intent migrations, repositories, services, APIs, RBAC and connected React views. Regression data stays in `cyberlab_test` disposable schemas; the existing `cyberlab` database was not migrated or written.
- Implemented deduplicated alert ingestion, partial-line and rotation recovery, immutable raw evidence, incident state validation, alert links/comments/assignment, automatic threshold rules and durable notification intent. No M11 WebSocket/email/toast delivery was added.
- Added viewer-safe incident summaries; the API exposes only id/title/priority/status/timestamps to summary-only roles, while detail, comments, evidence and mutations stay server-side restricted. UI does not request analyst-only detail or assignees for viewers.
- Latest isolated software checks are recorded in `docs/reports/m07-m10/TEST-RESULTS.md`; live deployment, agent enrollment, real alert ingestion and owner UAT remain BLOCKED/PENDING. No Manager or exporter was installed and no real VM lifecycle acceptance test was run. One Ubuntu guest was started and soft-stopped solely for the separately approved read-only inspection recorded below; no live alert or incident was fabricated.
- Final local verification: backend `144 passed, 1 warning, 13 subtests passed`; frontend `38 passed`; mypy (56 files), Ruff, `pip check`, external-cache `compileall`, whole-source typecheck, ESLint and production build passed. Ticket evidence records 143 PASS, 0 FAIL, 16 BLOCKED and 0 NOT RUN assertions across 159 rows; M07-003-T01 is BLOCKED pending actual Manager-only footprint measurement. Live and owner gates remain separate. Added documented severity/agent/rule/IP/time filters with PostgreSQL validation and UI query mapping. Browser-local AlertsPage fixtures verified loading/empty/error/pagination/forbidden/XSS/cancel behavior, exposed duplicate triage and Agent ID validation defects, and confirmed both fixes. No fixture request reached the API or real database.
- Follow-up review of versioned official Wazuh 4.14 documentation established a lighter documented component plan: install only `wazuh-manager=4.14.11-1` from the official 4.x APT source, set the Indexer connector to `no`, omit Filebeat/Indexer/Dashboard, and retain local JSON alerts. This resolves the earlier uncertainty about a 4.14 no-Indexer configuration; it does not establish a Manager-only resource floor or 4.14 maintenance duration. Provider/run-state sample at 15:14:13 UTC showed 2.16 GiB free RAM, 78.7% average CPU across five 1-second samples, and no running VMs. Frontend test worker concurrency is pinned to one; the post-change frontend rerun passed 38/38 after a 2.43 GiB preflight. The next resource-only sample at 15:43:02 UTC showed 1.68 GiB free and 84.5% mean CPU, below the 2 GiB floor, so further intensive checks were deferred. It did not refresh providers/services/disks. No suitable guest was selected and no VM/service/package was changed. M07 live capacity/provisioning remains BLOCKED pending verified guest and scoped approval. Exact evidence is in `docs/reports/m07-m10/`.
- Current-source reconciliation confirms Wazuh 5.0.0 was released on 2026-12-15 and its Manager requires Indexer credentials/certificates with a published minimum of 8 GiB/4 CPU; versioned 4.14 docs support disabling the Indexer connector, but do not publish a Manager-only sizing floor or maintenance end date. The 4.14.11 Manager-only choice remains a candidate, not a proven low-resource or support-duration guarantee. The browser handover adds TV-22 for a read-only authenticated dashboard view; TV-B06 accurately records the unverified Narrator speech attempt and cleanup. Historical roadmap/TASKS/SOURCES status wording was reconciled. No code tests were rerun because this continuation changed documentation only.
- Low-resource continuation: the post-worker-cap frontend run passed 38/38 after a 2.43 GiB preflight. RAM measured 1.68 GiB at 15:43:02 UTC and 2.18 GiB at 15:52:33 UTC (88.1% mean CPU); those were resource-only, marginal samples and did not refresh provider/service/disk state. At that checkpoint no build/backend suite or live change was performed; a later backend rerun is recorded below.
- Sequential backend regression after resuming: at 22:16:56 UTC, preflight showed 4.90 GiB free RAM and CPU samples at 100%; `pytest -q` passed 144 tests + 13 subtests, one Starlette/httpx warning, exit 0 in 74.99 seconds. At 22:18:34 UTC, free RAM was 5.42 GiB and CPU remained at 100% in three brief samples. No provider/service state was refreshed; defer additional CPU-heavy validation.
- Read-only follow-up at 22:23:58 UTC found 6.29 GiB free RAM. Three CPU samples at 22:24:39 UTC remained at 100%; `MsMpEng` was the leading per-process counter. No Python/pytest process remained; no user process, VM, service, or security setting was stopped or modified. Further CPU-heavy work was deferred.
- Resource-only check at 22:27:36 UTC found 6.32 GiB free RAM and 100% mean total CPU over three one-second samples. No provider/service/disk state or CPU process attribution was collected; no process, VM, or service was stopped. CPU-heavy work remains deferred.
- Resource-only check at 22:31:06 UTC found 6.27 GiB free RAM and 100% CPU in all three one-second samples. No provider/service/disk state or process attribution was collected; no host resources were changed. CPU-heavy work remains deferred.
- Revalidated after CPU eased: isolated clean frontend install, strict JS/JSX typecheck, ESLint, 38 tests, Vite build (1,612 modules), and full sequential backend suite passed. Backend result was 144 passed + 13 subtests, 1 warning, exit 0 in 34.97 s. At 22:40:04 UTC post-suite RAM was 6.96 GiB free and CPU mean 2.0%. Read-only host refresh found no running VMs/Wazuh Windows service; no host state changed.
- Changes remain local on `feature/m07-wazuh` and are uncommitted pending explicit Git approval.

### M00–M06 post-acceptance audit — 2026-12-18

- Rechecked the accepted M00–M06 code and project state. Backend suite (100 passed, 13 subtests), Ruff, Mypy, compileall, migration-head verification, frontend suite (26 passed), ESLint, strict JS/JSX typecheck, and production build passed; PostgreSQL/host checks found no data-integrity or loopback-security anomaly.
- Corrected stale status/runbook statements: `cyberlab` is at `20261218_01`, M04–M06 are accepted, and frontend JavaScript/JSX is checked by strict TypeScript `checkJs`.
- Resolved the repo-local frontend install failure: the cache file was not locked; descendant ACLs under ignored `frontend/node_modules` gave the normal operator write but not delete access. After an elevated, scoped Modify grant over that dependency tree, `npm ci` added 180 packages without changing the lockfile. Frontend tests (26), lint, strict JS/JSX typecheck and build (1607 modules) passed. `scripts/start.ps1` started backend/frontend; health, Swagger and UI returned HTTP 200 on loopback. Authenticated live Dashboard and Host Resources pages rendered PostgreSQL-backed data read-only; missing VM capacity metadata remained Unknown. No database data or VM power state was changed.

### M04–M06 owner acceptance and application migration — 2026-12-18

- The project owner accepted M04, M05 and M06. M03 remains the accepted baseline. At that acceptance checkpoint M07 had not started; a separate owner authorization for the combined M07–M10 goal is recorded in the current unreleased section above.
- After explicit approval, verified test migration and PostgreSQL regression tests, Alembic revision `20261218_01` was applied to `cyberlab` from `20261217_03`. A fresh ignored custom-format backup was verified (`pg_restore --list`: 149 archive items; SHA-256 is recorded in the M05 acceptance report). A repeated upgrade was a no-op at head.
- Post-migration checks confirmed revision `20261218_01`, the new `assets.registration_source` column/check constraints, least-privilege `cyberlab_app` grants, and unchanged row counts in all 16 application tables. No SQLite data was imported.
- The migration test command and focused PostgreSQL regression run passed (33 tests). Previously recorded full backend/frontend, lint, typecheck, accessibility, read-only host and isolated browser results remain in the acceptance reports. Spoken screen-reader output, real VM lifecycle and real SQLite import remain NOT RUN under their stated capability/approval boundaries.
- Published the accepted M04–M06 implementation to [feature/m04-hypervisors](https://github.com/HHyter/CyberLab/tree/feature/m04-hypervisors) at commit `9f5748601d6a1ca98c9ce15de5bffd21316d55a8`; `git ls-remote` matched the remote hash. No merge, force-push, tag or M07 work is included.

### Milestones 04–06 — Hypervisors, Inventory and Product UI (pre-acceptance verification record)

- Added typed VMware and VirtualBox adapters, a bounded shell-free command runner, conservative state normalization, and discovery through explicit configuration, PATH, Windows Registry and standard installation directories. The ignored local config points to the operator-supplied VMware executable and three inventory roots. Post-fix read-only smoke found 3 VMware entries (2 stopped from validated VMX evidence, 1 unknown due to a lock marker) and one VirtualBox observation `stopped`. No lifecycle command was issued.
- Fixed **BUG-M04-002**: VMware stopped/suspended detection now requires validated inventory, VMX identity, checkpoint and lock evidence; absence from `vmrun list` alone never means stopped. Start/Resume now request GUI mode for VMware and VirtualBox, and the VM page explains why actions remain unavailable in Vietnamese. Actions are withheld when the provider itself is unavailable, even if a previously persisted VM observation is fresh. An authorized VMware VM can queue lifecycle work without an Asset link; RBAC, freshness, state, idempotency, concurrency and audit checks remain in place. One lock-marked real VMware VM intentionally remains unknown pending owner review.
- Added the PostgreSQL assets, VM links, inventory sync and durable jobs schema as additive migration 20261217_03, with repositories/services/APIs, RBAC, audit, validation, concurrency and recovery tests. After separate owner approval and a verified local backup, applied it to cyberlab and repeated the migration as a no-op.
- Added API-connected React pages for provider/VM inventory, assets, jobs and audit using the current authentication shell and shared same-origin client.
- Fixed a VM-job authorization time-of-check/time-of-use gap: after the service's final provider discovery and adapter executable resolution, the worker rechecks actor activity and `vm:operate`, claim token/lease, and persisted VM freshness/state immediately before the CLI runner. No database session remains open during provider I/O. A PostgreSQL regression changes the actor to a read-only role while provider discovery is blocked and verifies an audited denial with no adapter command.
- Final backend suite after BUG-M04-002: 92 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Targeted M04/M05 suite: 59 passed; BUG-M03-001 regression suite: 9 passed; five isolated SQLite importer regressions passed.
- Frontend: clean isolated `npm ci` using the existing lockfile passed; 24 tests, configured lint, full-source ESLint, strict TypeScript checking across all production JS/JSX source, declarations and Vite config, and 1602-module production build passed.
- Isolated browser workflows verified session persistence/logout/protected routes, dashboard, viewer RBAC, provider status refresh, asset CRUD/archive/duplicate rejection/link/unlink, fake job cancel/success/failure/uncertain, audit, unknown-route handling and 390 px keyboard navigation. A stale raw-state display was fixed and reverified.
- Fixed narrow-screen overflow in Audit, Users and Roles and gave the icon-only mobile Sign out control an accessible name; tested pages fit at 390 px and mobile menu keyboard focus/tab order passed.
- Marked decorative sign-in, shell and dashboard SVGs aria-hidden/non-focusable and added screen-reader text for role-matrix Allowed/Denied states after browser AX inspection found an unnamed login image. This continuation asserted login AX names and the Username → Password → Sign in keyboard order. Actual spoken screen-reader/native-dialog output is NOT RUN because the current request makes it conditional and audio input is unavailable.
- The application DB now runs 20261217_03. Existing users/roles/sessions/audit and legacy row counts were preserved; migration-added permissions were expected. Runtime grants match the least-privilege allowlist. No SQLite import occurred.
- Authenticated provider discovery through the UI previously persisted both local providers, three VMware inventory entries (then `unknown`), one stopped VirtualBox record and eight sync-run records. Post-fix host smoke confirms two VMware stopped and one unknown due to a lock marker; an app refresh is needed to persist the corrected observations. No VM lifecycle commands ran; no VM names, IDs or paths were recorded. Assets, links and jobs contain no records.
- Post-fix authenticated UI refresh is not yet verified: Chrome activation failed twice in desktop automation. UI and health endpoints return HTTP 200; the owner can refresh Virtual machines to persist the new observations. M04 remains pending owner review.
- Automated confirmation/cancellation, duplicate submission, session-expiry, request abort, timer cleanup and JobsPage effect-cleanup checks PASS. Spoken screen-reader/native-dialog announcements are NOT RUN because no suitable audio-input tool is available; this is conditional under the current instruction. Real VM lifecycle and import of real SQLite data remain NOT RUN under the current safety boundaries.
- A local credential was exposed in diagnostic tool output and rotated with owner approval. Both API backends were restarted; the value is not present in repository files.
- The authenticated post-fix provider refresh and owner review remain outstanding. M04–M06 are not marked accepted; no real VM lifecycle action ran.
- Published `feature/m04-hypervisors` at commit `63ba87a2957ef58f524929ec691829786ae7772d` after staged diff, secret-pattern and history checks; the remote ref was verified at the same hash. No merge to `main` was performed.

### Supplemental M04–M06 enhancements — pre-acceptance verification record (2026-12-18)

- Completed ENH-M05-M06-001 VM–Asset integration: create Asset from a discovered VM, search/select and link an existing Asset, explicit link/unlink, Asset/VM detail navigation and authorized lifecycle controls through the existing job path. Guest hostname/IP/OS remain unknown unless verified; atomicity, one-to-one constraints, concurrency, RBAC and audit remain covered by PostgreSQL tests. Migration `20261218_01` is verified in isolated `cyberlab_test` schemas only and has not been applied to `cyberlab`.
- Completed ENH-M04-M06-002 consistency and UX changes: Overview, VM inventory and Host Resources share canonical PostgreSQL data; missing configured CPU/RAM/disk remain null/Unknown; uncertain VM jobs support safe read-only observation refresh and are never replayed. Alert timestamps now communicate freshness without implying live source health; network data remains declared/unverified.
- Expanded the frontend ESLint scope to all `src/**/*.js` and `src/**/*.jsx` after review found the old script omitted legacy pages. Removed a render-time `Date.now()` check from Alerts and made the stored timestamp/source-health explanation explicit.
- Latest backend suite: 100 passed, 0 failed/skipped, 13 subtests passed; Ruff, Mypy (63 source files) and compileall using an external bytecode cache passed. One Starlette/httpx deprecation warning remains.
- In an isolated frontend copy, `npm ci` used the unchanged lockfile and added 180 packages; full-source ESLint, strict JS/JSX typecheck, 26 frontend tests and 1607-module production build passed.
- Isolated browser verification used a temporary schema in `cyberlab_test`: provider refresh displayed four read-only discovered VMs stopped; create-from-VM, Asset details/list, unlink cancellation, Overview counts and audit worked. The temporary schema and listeners were removed. No live DB write, SQLite import or VM power change occurred.
- Read-only checks confirmed `cyberlab` remains at `20261217_03`, lacks the new `registration_source` column, and has one historical uncertain VM job. M04–M06 remain unaccepted; no commit/push, merge, tag or M07 work occurred.
- A local migration-role credential was rotated after a diagnostic error echoed its connection URL. Updated URLs remain only in ignored `backend/.env`; both databases authenticate with the non-superuser migration role. Database data/schema and runtime-role privileges were not changed.

### Milestone 03 — PostgreSQL and Authentication (accepted 2026-12-17)

- Project owner confirmed M03 acceptance on 2026-12-17. The later M05 migration received separate approval and was applied after a verified backup; M03 acceptance remains unchanged.

- Replaced application SQLite runtime access with PostgreSQL through SQLAlchemy 2.0.59, Psycopg 3, and Alembic; added a read-only SQLite migration tool restricted to `*_test` databases.
- Added Argon2id login, hashed server sessions, logout/profile, CSRF/Origin checks, login throttling, RBAC, user/role management, and audit APIs.
- Added React login, protected shell, live database overview, users/roles/profile/audit pages, and real API integration.
- Disabled legacy VM action simulation in M03; VM status is displayed as a stored record and can be stale.
- Added backend security/unit, PostgreSQL integration, and frontend API-client tests. PostgreSQL-backed checks pass on the dedicated test database; browser authentication and management workflows were verified against the local application database.
- Added an interactive local PostgreSQL provisioner that preserves existing databases, creates only missing targets and stores a generated app credential in ignored `backend/.env` without printing it. Verified the PostgreSQL 18.7 service is already bound to loopback; no restart was needed.
- Isolated both PostgreSQL migration verification and integration tests in temporary schemas so pre-existing schemas and rows in `cyberlab_test` are preserved. The app migration refuses an unknown existing schema/revision.
- Hardened `scripts/start.ps1` with a least-privilege database check, loopback readiness checks, and rollback of processes it started on failure; it works with the existing `scripts/stop.ps1`. Added ESLint for the M03 JavaScript/JSX slice. TypeScript checking does not apply to the current JS/JSX source.
- Added Ruff and Mypy checks scoped to M03 backend modules; corrected import ordering and type issues found by the checks.
- Corrected the legacy Alerts page hint so PostgreSQL event records are not mislabeled as demo data.
- Provisioned local `cyberlab`/`cyberlab_test` with a dedicated non-superuser application role, migrated both databases without replacing existing contents, and ran the PostgreSQL suite (17 passed, 13 subtests). A copied SQLite source was imported only to `cyberlab_test`; all 8 legacy rows matched and the original file hash remained unchanged.
- Started backend/frontend locally; Health API returned HTTP 200. The first Admin was created interactively and logged in on Chrome; session persistence, dashboard, users, roles, profile, audit, user create/update/disable, role permission save/restore, logout and protected-route redirect all worked against PostgreSQL. Audit records confirmed the writes without recording passwords or session tokens. One temporary UI test account remains disabled in local `cyberlab`.
- Lowered the one-time local first-admin bootstrap minimum to 6 characters for testing; API user creation and password change still require 12 characters. Added boundary tests and documented the scope.
- Updated agent workflow and roadmap to require vertical slices from M03 onward.
- Final acceptance review added a dedicated non-superuser migration role, PostgreSQL table-scoped runtime grants, an append-only audit privilege boundary, and a guarded local hardening script. Ownership/grants were applied to `cyberlab` after regression tests passed; row counts were preserved.
- Fixed **BUG-M03-001**: migration validation now follows Alembic's linear revision graph instead of rejecting all revisions except a hardcoded head. Added PostgreSQL tests for empty initialization, revision `20261217_01` upgrade/data preservation, head idempotence, unknown revisions/schemas, missing runtime roles, unsupported branches and effective grants. The actual `cyberlab` upgrade and a repeated no-op run both passed.
- Separated test migration and runtime connections with `TEST_MIGRATION_DATABASE_URL`; integration requests run as the application role against their disposable PostgreSQL schema. Latest backend suite: 27 passed, 13 subtests passed, zero failures/skips. Full-repository Ruff still reports seven baseline lint findings in unchanged bootstrap/legacy files; the M03-scoped checks pass.

### Milestone 02 — Project Bootstrap

- Tách hướng dẫn setup Windows và environment samples backend/frontend; thêm settings validation, runner backend và kiểm tra cấu hình trước khi listen.
- Thêm health route tối giản `/api/v1/health`, giới hạn backend/Vite ở loopback, cố định Vite proxy vào backend local.
- Sửa thiếu import `useState` trong trang alerts; thêm automated tests cho settings và health.
- Ghi nhận compileall mặc định bị Windows chặn và workaround bytecode cache đã kiểm chứng; thêm kết quả nghiên cứu tương thích Wazuh chính thức.
- Không cài dependency, sửa schema/database hoặc thay đổi VM/mạng/firewall.

### Milestone 01 — Infrastructure

- Rà soát báo cáo hạ tầng chỉ đọc hiện có và ghi giới hạn xác minh cùng xung đột topology chưa giải quyết vào tiến độ.
- Thêm ignore rule cho inventory host/VM chi tiết để dữ liệu local không bị stage mặc định.
- Không thay đổi VM, mạng, firewall hoặc cấu hình guest.

### Milestone 00 — Architecture Standardization

- Added the canonical v2.0 project tree and layer responsibilities.
- Synchronized agent instructions, prompts, README, system architecture, UI architecture, roadmap, and legacy integration/network references.
- Added Git ignore, line-ending, editor, branch, review, and Conventional Commit guidance.
- Added automatic per-milestone identity, authentication, staged-file review, commit, and feature-branch push steps; merges to `main` still require user acceptance.
- Sanitized host-specific executable/VM paths from shared samples and ignored local hypervisor configuration, disks, and VM state files.
- Normalized Markdown metadata and trailing blank lines in the existing JSX snapshot so `git diff --cached --check` passes; no runtime behavior changed.
- Published M00 on `feature/m00-architecture` as commit `5a58d48`, preserving the `origin/main` parent and leaving M01 assessment local.
- Added `docs/development/technical-debt.md` with TD-001–TD-004, verification states, and follow-up milestones M02/M04.
- Preserved the existing product requirements, API contract, database schema, and observed infrastructure values.
- No application behavior, dependency, database schema, VM, or network configuration was changed.
