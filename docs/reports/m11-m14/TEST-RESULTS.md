# M11–M14 test and verification results

## Kiểm thử giao diện production và inventory — 2027-01-02 04:49 UTC

| Case | Command / evidence | Expected result | Actual result | Status |
|---|---|---|---|---|
| LIVE-DASHBOARD-CATEGORY-01 | Dashboard production đã đăng nhập; nút `View Security events` | Hiển thị số category thật; link mở đúng filter Alerts | 9.083 security event, 4 system-status, 0 unclassified; tổng 9.087. Link mở `/alerts?event_category=security_event` và giữ đúng category. Source status hiển thị degraded. | PASS — browser/dữ liệu live |
| LIVE-ALERT-9081-CSV-01 | Mở chi tiết Alert 9081, xuất Reports lọc Security event + medium; đọc CSV tải xuống và truy vấn audit chỉ đọc | Alert 9081 có trong CSV lọc và export được audit | Alert 9081 rule 554, medium, security_event, “File added to the system.” CSV 42 dòng, có 9081/rule554/category; audit `report.export` success, row_count 42. | PASS — browser/dữ liệu live |
| LIVE-ALERT-9081-DOWNSTREAM-01 | PostgreSQL chỉ đọc các liên kết `incident_alerts`, `incidents.auto_alert_id`, `notifications` của 9081 | Báo cáo liên kết incident/notification thực tế của alert | Truy vấn đã chạy; không có incident link, auto-incident hoặc notification liên quan. Bằng chứng full chain của Alert 8521 là riêng; không tạo policy/incident mới. | PASS — trạng thái được xác minh; downstream workflow của Alert 9081 chưa chạy |
| LIVE-INVENTORY-REFRESH-01 | UI production `Refresh providers`; xem trang VM và Dashboard | Làm mới observation VMware/VirtualBox hiện tại và giữ asset links | Refresh hoàn tất; 5 VM, 1 running (`CyberLab-Wazuh`), 4 stopped, 5 linked assets; cả hai adapter available. Không có power command. | PASS — provider discovery live |
| LIVE-WAZUH-CURSOR-EOF-01 | Script pause Collector; `python -m app.tools.wazuh_cursor --rebaseline-after-gap`; SFTP metadata-only probe ban đầu | Source alert không rỗng, generation ổn định và cursor đủ điều kiện trước `--apply` | Ở snapshot ban đầu checkpoint DB `degraded`, `gap=false`; SFTP trả missing-source sentinel, chưa có EOF xác minh. Gap-only CLI guard BLOCKED. Collector vẫn false; không ghi cursor/data/policy. Snapshot root sau đó xác nhận file có tại Manager nhưng target bind chưa mounted. | BLOCKED — được cập nhật bởi LIVE-WAZUH-CURSOR-EOF-02 |
| LIVE-WAZUH-CURSOR-EOF-02 | Owner-run root metadata only; SFTP preflight sau đó | SFTP read-only target nhìn thấy chính file Manager và metadata ổn định | Manager source file tồn tại 104.202 byte; `findmnt --target` mới nhất chỉ ra `/`, SFTP target `alerts.json` absent. Không có source EOF qua SFTP. | BLOCKED — bind mount `ro` chưa gắn ở snapshot mới nhất |
| CURSOR-UNAVAILABLE-REBASELINE-01 | `backend\.venv\Scripts\python.exe -m pytest -q tests\test_m07_security_postgres.py` từ `backend` trên `cyberlab_test` | Rebaseline chỉ checkpoint tới EOF, giữ nguyên alerts/quarantine; reject stale state/counts và giữ nguyên các guard trước đó | 49 passed, 1 existing Starlette/httpx deprecation warning; bao gồm success preserve-data, state/count guards và collector/gap regressions. Ruff check, cursor format check và targeted MyPy cũng pass. | PASS — isolated PostgreSQL |

## Dashboard Wazuh category summary — 2027-01-02

| Case | Command / evidence | Expected result | Actual result | Status |
|---|---|---|---|---|
| WZ-DASHBOARD-CATEGORY-PG-01 | From `backend/`: `.\.venv\Scripts\python.exe -m pytest -q tests\test_m07_security_postgres.py::test_dashboard_uses_collector_alerts_incidents_and_source_state tests\test_m07_security_postgres.py::test_dashboard_hides_security_aggregates_without_summary_permission tests\test_security_alert_classification.py` | Dashboard counts each event category using the shared PostgreSQL JSONB classifier; restricted role receives no category data | FIM, Wazuh status and generic metadata fixtures yielded one row in each category. Summary, severity/day totals and role-restricted null response matched expectations. | PASS — 5 tests, one existing Starlette/httpx deprecation warning |
| WZ-DASHBOARD-CATEGORY-FRONTEND-01 | `npm.cmd test --prefix frontend`; `npm.cmd run lint --prefix frontend`; `npm.cmd run typecheck --prefix frontend`; `npm.cmd run build --prefix frontend` | Dashboard exposes category counts and direct Alerts filter links; deep-link filter initializes; app compiles | 70/70 frontend tests; lint and strict typecheck exit 0; Vite transformed 1,622 modules and built successfully. | PASS |
| WZ-DASHBOARD-CATEGORY-RUNTIME-01 | Controlled `scripts\stop.ps1` / `scripts\start.ps1`; GET health/OpenAPI/UI | Production runtime uses the new API schema and remains loopback-bound | Database target guard passed; health `ok`; UI 200; `DashboardAlerts.by_category` present in OpenAPI; listener address `127.0.0.1`. | PASS — runtime |
| WZ-DASHBOARD-CATEGORY-BROWSER-01 | Authenticated production Dashboard at `127.0.0.1:5173` | Inspect live category counts and open each category-filtered Alerts view | UI is at the sign-in page; no Admin session was available. | NOT RUN — Admin login required |

## Wazuh event classification correction — 2027-01-02

| Case | Command / evidence | Expected result | Actual result | Status |
|---|---|---|---|---|
| WZ-CLASSIFY-PG-01 | From `backend/`: `.\.venv\Scripts\python.exe -m pytest -q tests\test_security_alert_classification.py tests\test_m07_security_postgres.py::test_security_alert_filters_match_allowlisted_fields_and_reject_invalid_ranges tests\test_m07_security_postgres.py::test_report_exports_are_filtered_bounded_role_scoped_and_formula_safe` | PostgreSQL JSONB category expression and API/CSV filters agree; unsupported category is rejected; raw payload remains excluded | Unit cases covered rules 502/505, 554, 5715, 5502 and generic/malformed metadata. Disposable PostgreSQL tests covered status/FIM/auth/unknown groups, filtering, CSV category, formula escaping and RBAC. | PASS — 5 tests, one existing Starlette/httpx deprecation warning |
| WZ-CLASSIFY-FRONTEND-01 | `npm.cmd test --prefix frontend`; `npm.cmd run lint --prefix frontend`; `npm.cmd run typecheck --prefix frontend`; `npm.cmd run build --prefix frontend` | Alert and CSV category controls use API contract and compile | 68/68 tests; lint and strict typecheck exit 0; Vite transformed 1,622 modules and built successfully. | PASS |
| WZ-CLASSIFY-RUNTIME-01 | Controlled `scripts\\stop.ps1` / `scripts\\start.ps1`; GET health/OpenAPI/UI; target-guarded read-only PostgreSQL aggregate | Production stays on loopback/cyberlab, new filter is loaded, and status/auth/FIM categories use stored rule metadata | Start guard passed; health `ok`; UI 200; OpenAPI contains `event_category`; DB read-only aggregate is 9,083 security events and 4 status records. Rule 502/503 are status; 5501/5502/5715 are auth/session; rule 554 is security/FIM. | PASS — runtime/read-only |
| WZ-CLASSIFY-BROWSER-01 | Authenticated production browser at `127.0.0.1:5173` | Review category labels/filter and Alert 9081 CSV on real DB | No Admin browser session was available. No policy or data was changed to make this assertion pass. | NOT RUN — Admin login required |

No migration or manual/fixture write to the production DB ran. The preconfigured Collector was left in normal operation; its routine ingestion may continue independently. The category aggregation itself was a target-guarded read-only query that selected only rule/category/count metadata and no raw alert payloads.

## Simulation latency correction — 2026-12-27 16:33 UTC

| Case | Command / evidence | Actual result | Status |
|---|---|---|---|
| SIM-LATENCY-01 | `pytest -q tests/test_m07_security_postgres.py::test_simulation_metadata_api_lifecycle_evidence_and_role_scope tests/test_m07_security_postgres.py::test_simulation_latency_requires_valid_monotonic_utc_timestamps` | Persisted session start, Wazuh event and Notification timestamps yielded 10,000 ms detection and 2,000 ms notification-record latency. Client-supplied correlated `detection_latency_ms=0` returned 422. Missing, naive and negative intervals returned null. Test database only. | PASS (2 tests) |
| SIM-LATENCY-02 | `node --test src/features/reports/reportsSimulation.test.js` | UI exposes both measurement boundaries in clear text and keeps unknown-value rendering; no VM/command path. | PASS (3 tests) |
| SIM-LATENCY-LINT | Ruff on changed backend files; MyPy on Simulation service/repository/schema | No findings. | PASS |
| VM-QUEUE-READ-01 | Read-only runtime config and `SELECT status,count(*) FROM vm_jobs GROUP BY status` | Target `cyberlab/public`, role `cyberlab_app`; config flag `CYBERLAB_JOB_WORKER_ENABLED=true`; counts `succeeded=1`, `uncertain=1`, no queued/running rows. No job/action submitted. | PASS — read-only snapshot |
| CORE-REGRESSION-02 | Backend `python -m pytest -q`; frontend `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`; backend Ruff and MyPy | Backend 191 passed, 13 subtests, one upstream Starlette/httpx deprecation warning; frontend 62/62; lint/typecheck pass; 1,620 modules built; Ruff pass; MyPy 76 files pass. | PASS |
| RUNTIME-SOURCE-02 | Controlled restart via tracked `scripts/stop.ps1` and `scripts/start.ps1`; read-only health/OpenAPI/Vite source requests | Only tracked backend/frontend stopped and started. Health `ok`; exact `{session_id}` suggestion/confirm routes exist; Vite serves both new labels. No production DB write or VM command. | PASS |

`notification_latency_ms` ends at durable notification row creation and is not browser-delivery time. No production Simulation row/event link was created in this verification. Real VM lifecycle remains unperformed pending an owner-selected VM/action.

## Core integration update — 2026-12-27 16:08 UTC

| Case | Command / evidence | Actual result | Status |
|---|---|---|---|
| WZ-LIVE-09 | `backend\.venv\Scripts\python.exe -m app.tools.wazuh_cursor --rebaseline-after-gap` | Read-only preflight PASS on `cyberlab/public` as `cyberlab_app`; 9,019 alerts and 2 quarantine rows preserved; no historical import; stable source EOF 24,375 bytes. | PASS |
| WZ-LIVE-10 | Same command with `--apply`, then guarded read-only cursor check | Advisory lock acquired; cursor rebaselined at EOF after source generation changed; Collector imported 16 genuine post-EOF alerts and reached `healthy`, `gap=False`, pending 0. | PASS |
| WZ-LIVE-11 | Approved host FIM marker `cyberlab-benign-fim-e696f7b7000c4c2dbe840748ae9bda0b.txt`; read-only production DB verification | Genuine Agent `cyberlab-windows-host` alert #9039, rule 554, medium → Incident #2 → 1 Notification → 1 `security.incident.auto_create` audit. One-shot policy #2 was disabled immediately; enabled policy count is 0. | PASS |
| SIM-EVIDENCE-01 | `pytest -q tests/test_m07_security_postgres.py::test_simulation_metadata_api_lifecycle_evidence_and_role_scope` on isolated `cyberlab_test` schema | Alert suggestions require the session time range and linked target-agent asset; confirmation is explicit and audited; a manual link or missing confirmation cannot produce `correlated_alert`. | PASS (1 test) |
| SIM-UI-01 | `node --test src/features/reports/reportsSimulation.test.js` | Real suggestion/confirm routes and explicit confirmed-alert finish UI present; no VM/command execution path. | PASS (3 tests) |
| LIVE-APP-01 | Production health/UI/OpenAPI read-only HTTP checks | API health `ok`, UI HTTP 200, simulation suggestion and confirmation routes published. | PASS |

This update supersedes earlier Wazuh offline/gap/Collector-disabled snapshots. It does not mark M07–M14 owner-accepted and does not verify app-mediated VM power changes or browser CSV export for alert #9039.

### Final core regression — 2026-12-27

| Check | Command | Actual result | Status |
|---|---|---|---|
| REG-BE-01 | `backend\.venv\Scripts\python.exe -m pytest -q` | 190 passed, 13 subtests passed, 0 failed; one upstream Starlette/httpx deprecation warning. Tests use the configured isolated PostgreSQL test database. | PASS |
| REG-FE-01 | `npm.cmd test` | 62 passed, 0 failed. | PASS |
| REG-FE-02 | `npm.cmd run lint` | ESLint completed with exit code 0. | PASS |
| REG-FE-03 | `npm.cmd run typecheck` | `tsc --noEmit` completed with exit code 0 across the frontend. | PASS |
| REG-FE-04 | `npm.cmd run build` | Vite production build completed; 1,620 modules transformed. | PASS |
| REG-PY-01 | Ruff on changed Simulation backend/test files; MyPy on four changed Simulation source files | Both completed with no findings. | PASS |
| UAT-A11Y-01 | Owner-reported Browser UAT on the UAT Dashboard | Narrator announced the Notifications control label; after Escape closed the panel, focus returned to the Notifications control. | PASS — owner confirmed |

### Windows Agent connected — 2026-12-23 09:54 UTC

| Case | Command / evidence | Actual result | Status |
|---|---|---|---|
| WZ-LIVE-06 | Owner-run `stage-and-install-wazuh-windows-agent.ps1` output (09:28 UTC) | Agent 4.14.11-1; WazuhSvc Running; connection `connected`; FIM-only scope; other collection/security modules disabled; no event generated. | PASS |
| WZ-LIVE-07 | Read-only current-source `WazuhManagerAPI.list_agents()` invocation | Manager 4.14.11; two agents; `<registered-windows-agent>=active`. No credential or response payload was printed. | PASS |
| WZ-LIVE-08 | Read-only `WazuhSFTPAlertSource.read(None, 0)` using local configured trust/key settings | Read returned zero bytes, `file_size=0`, and no gap; no alert payload or database write. This is an empty-source observation, not a genuine-event result. | PASS — source read only |
| WZ-BLOCK-03 | Read-only configuration and production policy/checkpoint review | Collector flag false; no initial `local-manager` checkpoint or active security policy. Genuine production event chain was not run; a minimum level 5 policy would apply to every alert at level 5+. | BLOCKED — pending scoped owner approval |

## Cross-milestone regression supplement — 2026-12-20 21:51 UTC

- Latest complete source run: backend **167 passed + 13 subtests, 0 failed**; frontend **60/60**; strict TypeScript/JSX typecheck, ESLint, Vite production build (1,619 modules), Ruff, MyPy (94 source files), compileall and Alembic drift check PASS. One upstream Starlette/httpx deprecation warning remains.
- Changes since the older rows include Dashboard/security source consistency, Admin password reset, VM unregister, metrics history, network inventory, asset groups/tags and safe composite VM restart. PostgreSQL writes from automated runs used isolated schemas in `cyberlab_test`; none targeted production `cyberlab`.
- Local Alembic head: `20261221_03`; production revision: `20261219_02`. Existing r14/r6 artifact does not include this working tree and is stale. No current-source browser acceptance or final owner acceptance is inferred.

Execution date: 2026-12-19 UTC. Commands ran sequentially on the 16 GiB Windows host. Tests with database writes used temporary schemas in the dedicated `cyberlab_test` database and the separate non-superuser runtime/migration roles. No test targeted `cyberlab`.

## Executed checks

| Evidence ID | Ticket / assertion | Environment and command | Expected | Actual / side effects | Status |
|---|---|---|---|---|---|
| BE-R2-153 | M11-009, M12-001..010, M13-002..005, M14-002 | Candidate r2 extracted source; `backend\.venv\Scripts\python.exe -m pytest -q` | Full backend suite; both DB URLs must resolve only to loopback `cyberlab_test` with distinct non-superuser runtime/migration roles | Exit 0; 153 passed, 13 subtests passed, one Starlette/httpx deprecation warning, 50.35 s. Env values were loaded without printing from ignored local config; safety assertions confirmed database, host and role separation. Test schemas were cleaned; no production DB target. | PASS |
| BE-WS-153 | M13-002, M12-002..004 | Workspace after M12 fixes; `backend\.venv\Scripts\python.exe -m pytest -q` | Full isolated PostgreSQL backend regression, including new alert/audit/incident checks | Exit 0; 153 passed, 13 subtests passed, 1 deprecation warning, 48.57 s. Test writes stayed in disposable schemas under `cyberlab_test`. | PASS |
| BE-FINAL-R5 | M11-008, M12-003, M13, M14-003 | Extracted r5 `backend`; workspace Python 3.14 venv runs `pytest -q` with DB URLs loaded from ignored config only after verifying both test URLs are loopback `cyberlab_test` and runtime/migration users differ; process `DATABASE_URL`/`MIGRATION_DATABASE_URL` are overridden to test roles | Full PostgreSQL regression against the exact extracted backend source; no application DB target | Exit 0; 153 passed, 13 subtests passed, one upstream deprecation warning, 49.31 s. Test output redacted known passwords before display. | PASS |
| BE-FINAL-R6 | M11-008, M12-003, M13, M14-003 | Extracted r6 `backend`; ignored test URLs validated as loopback `cyberlab_test`, runtime/migration users differ, process app/migration URLs overridden to test roles | Full PostgreSQL regression includes final URL-fixture cleanup and notification exact-ID endpoint; no application DB target | Exit 0; 153 passed, 13 subtests passed, one upstream deprecation warning, 50.96 s. Output redacted known passwords. | PASS |
| BE-AUDIT-FILTERS | M12-004-T02 | `pytest tests\test_m03_postgres_integration.py -q` | Actor/action/entity/result filters; inclusive UTC range; invalid actor, naive and reversed time rejection | Exit 0; 2 passed, 1 upstream warning, 7.59 s; disposable `cyberlab_test` schema only. | PASS |
| BE-ALERT-DETAIL | M12-002-T02 | `pytest tests\test_m07_security_postgres.py::test_security_api_enforces_rbac_and_never_returns_raw_evidence -q` | Safe detail response; raw payload/digest omitted; 404 and viewer 403 | Exit 0; 1 passed, 1 upstream warning, 5.41 s; disposable `cyberlab_test` schema only. | PASS |
| BE-INCIDENT-NAV | M12-003-T02, M11-008-T03 | `pytest tests\test_m07_security_postgres.py::test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation -q` | Incident actor/timezone history, exact alert and incident ID filters, viewer summary-only response, and invalid ID rejection | Exit 0; 1 passed, 1 upstream warning, 8.60 s; disposable `cyberlab_test` schema only. | PASS |
| BE-TARGET-11 | M13-002 regression after type-only fixes | `pytest tests\test_bootstrap.py tests\test_m03_sqlite_importer_postgres.py -q` | Affected test/bootstrap and isolated SQLite import regressions pass | Exit 0; 11 passed, 9 subtests passed, 5.87 s; only the isolated test DB used. | PASS |
| BE-URL-FIXTURES | M13-004, M14-003 | `pytest tests\test_m03_security.py -q` after removing password fields from synthetic URL-validation fixtures | Keep loopback/driver/database/query security cases without credential-like literals in source | Exit 0; 10 passed, 4 subtests passed, 1.63 s. | PASS |
| BE-RUFF | M13-002 | `python -m ruff check app tests migrations` | No lint errors | Exit 0; all checks passed. | PASS |
| BE-MYPY | M13-002 | `python -m mypy app tests migrations` | Whole backend app/test/migration type check | Exit 0; no issues in 103 source files. | PASS |
| BE-COMPILE | M13-002 | `PYTHONPYCACHEPREFIX=.cache\python-bytecode-final; python -m compileall -q app migrations tests` | Compile all Python source without writing into protected source bytecode directories | Exit 0; bytecode went to the external cache path. | PASS |
| BE-PIP | M13-002 | `python -m pip check` | No incompatible installed requirements | Exit 0; no broken requirements. | PASS |
| FE-WORKSPACE | M11-008, M12-002..004, M13-002 | Workspace `npm test`, `npm run typecheck`, `npm run lint`, `npm run build` | Earlier frontend regression after exact notification destinations and query-preserving internal navigation | Node tests 50/50; full JS/JSX typecheck and lint pass. Newer simulation UTC fix is recorded in `FE-SIM-UTC-R10`. | PASS — historical result |
| FE-SIM-UTC-R10 | M12-008, M12-011, M13-002 | `npm.cmd test --prefix frontend`; `npm.cmd run typecheck --prefix frontend`; `npm.cmd run lint --prefix frontend`; `npm.cmd run build --prefix frontend` | Explicit UTC simulation timestamps and linked-alert match method/reason; unknown values remain unknown; report filter/session-expiry regressions | Full frontend suite 51/51; UTC/invalid timestamp tests pass; typecheck and lint exit 0; Vite build transformed 1,618 modules. | PASS |
| FE-UAT-SIM-ROUTE | M12-008, M12-012 | Targeted `node --test src/features/reports/reportsSimulation.test.js`; Chrome Incognito on `5174` with API `8011`, UAT schema in `cyberlab_test` | Simulation page must fetch the scenario catalog, use the canonical VM inventory route, load sessions and show a correct singular/plural count; metadata workflow must not call a hypervisor | Found stale `/api/v1/vms` request returning 404; changed it to `/api/v1/inventory/vms`. Regression checks canonical route, absence of stale route and singular label; targeted tests 3/3 pass. Browser log shows scenario, inventory and session GETs all 200; options rendered; one completed session is labeled `1 session`. | PASS |
| UI-UAT-SIM-01 | M12-008, M12-012 | Owner-authenticated Analyst browser on isolated test UI; read-only guards before and after writes using runtime/migration roles | Create/start/finish metadata-only recording; cancel confirmation must have no side effect; no inferred alert evidence or VM power operation | Target guard: `cyberlab_test`, schema `m12_test_f051837f33ed4904b8e2492e8e26566a`, revision `20261219_02`, separate non-superuser roles, 1 enabled scenario, 4 VM observations, 0 sessions. Cancel left status planned with no transition audit. Create/start/finish API returned 201/200/200; final read-only state is completed with `detected=NULL`, latencies NULL, evidence `unknown`, three successful audit actions, 0 alerts/incidents. No hypervisor call or `cyberlab` write. | PASS — isolated UAT only |
| UI-UAT-OTHER-01 | M12-012 | Chrome Incognito visual/accessibility tree, UI actions, API access log and read-only UAT-schema queries | Role denial, file download, notification empty state, session persistence, admin safeguards and keyboard focus are observable | Admin, Analyst, Operator and Viewer signed in separately. Sampled protected routes/API calls denied Analyst/Operator/Viewer as expected (HTTP 403); Viewer incident view is summary-only and simulations are creator-scoped. Role matrix rendered. CSV returned 200/header-only; notification center showed connected/0 unread/empty state and Escape returned focus; Ctrl+R preserved Analyst session. Admin self-disable Cancel sent no action; confirmed request returned 409 for last-admin guard and was audited as failure. Empty user form was rejected by native required validation. Read-only UAT snapshot: one account per role, 1 completed simulation, 0 assets/alerts/incidents. 792 px window showed collapsed navigation. Follow-up evidence verifies exact 390 CSS px, complete keyboard traversal, duplicate-submit and disable/enable; actual spoken screen-reader output remains NOT RUN (see `BROWSER-UAT.md`). | PARTIAL |
| FE-UAT-REGRESSION-20261219 | M12-012, M13-002 | `npm.cmd test`; `npm.cmd run lint`; `npm.cmd run typecheck`; `npm.cmd run build` in `frontend` | Full frontend regression after correcting the simulation inventory endpoint | Tests 51/51; lint exit 0; typecheck exit 0; Vite transformed 1,618 modules and build exit 0. Commands ran sequentially. | PASS |
| RESOURCE-UAT-20261219 | M13-005 | Read-only `Win32_OperatingSystem` RAM sample before and after sequential frontend regression/build | Keep free RAM above 2 GiB and avoid unrelated process termination | Free physical RAM was 4.45 GiB before and 4.48 GiB after; 15.19 GiB visible total. No temporary VM/service was started or stopped. CPU was not sampled. | PASS |
| FE-FINAL-R5 | M11-008, M12-003, M13-002, M14-003 | Extracted r5 frontend: `npm ci --no-audit --no-fund`, `npm test`, typecheck, lint, build and `npm audit` | Clean lockfile install and complete frontend quality/security checks on the packaged source | `npm ci` added 180 packages without changing the lockfile; tests 50/50; full typecheck, lint and 1,617-module production build PASS; audit 0 vulnerabilities. | PASS |
| RESOURCE-R5 | M13-005 | Read-only `Win32_OperatingSystem` and 2-sample CPU counter before/after candidate backend suite | Keep >2 GiB physical RAM free; do not terminate unrelated processes | Before full extracted suite: 5.80 GiB free; after: 5.79 GiB; CPU mean 3.9%. No unrelated process/service was stopped. | PASS |
| RESOURCE-R10 | M13-005 | Three 1-second CPU samples and physical-memory readings before/after the final sequential frontend build | Maintain at least 2 GiB free; do not stop unrelated work | Before: 5.72 GiB free, CPU mean 3.1%; after: 5.70 GiB free, CPU mean 1.5%. No unrelated process was stopped. | PASS |
| RESOURCE-R6 | M13-005 | Read-only physical RAM and 2-sample CPU counter before/after final extracted backend suite | Maintain >2 GiB free and limit workload parallelism | Before: 5.80 GiB free; after: 5.79 GiB; CPU mean after suite 2.7%. No unrelated process/service was stopped. | PASS |
| FE-CANDIDATE-R2 | M12-012, M14-003 | Candidate r2 extracted frontend; clean `npm ci --no-audit --no-fund`, `npm test`, `npm run typecheck`, `npm run lint`, `npm run build` | Clean lockfile install, full JS/JSX checks, tests and production bundle | `npm ci` added 180 packages; 48/48 tests, typecheck, lint, and Vite build transforming 1,616 modules passed. | PASS |
| FE-CONFIRM-CANCEL | M12-003, M12-004, M12-012 | Workspace `npm test` | Regression guard ensures canceled policy deactivation and incident closure return before their PATCH/POST requests | Workspace suite passed 50/50. It checks guard ordering/early return; it is not a browser interaction test. | PASS — SOURCE CONTRACT |
| FE-M12-DETAIL-NAV | M11-008, M12-002..004 | Workspace `npm test` | Alert links preserve exact ID; incident links filter and select exact authorized record; audit actor/time filters remain serialized | Source-contract assertions pass as part of 50/50; ID parsing rejects invalid/overflow values; browser interaction is separately BLOCKED. | PASS — SOURCE CONTRACT |
| M14-006-PACKET | M14-006-T02 | PowerShell read-only assertion over `OWNER-APPROVAL.md` | Each scoped request O-01..O-09 has a UTC request date and an explicit pending/resolved owner decision/date state; no pending decision is described as granted | Exit 0; 9/9 rows match; O-01..O-08 are PENDING with no decision received; O-09 implementation decision is RESOLVED 2026-12-19. | PASS |
| FE-AUDIT-R2 | M13-004 | Candidate r2 `npm audit --no-fund` | No known dependency advisories for lockfile dependencies | Exit 0; 0 vulnerabilities. | PASS |
| PKG-INTEGRITY-R2 | M14-003 | Create/extract `logs/releases/cyberlab-m11-m14-rc-20261219-r2.zip`; validate manifest/path/exclusions | Every candidate file hash matches; no traversal, ignored environment, database, logs, generated dependencies/build or VM disk | 383 non-ignored project files plus manifest; 384 ZIP entries; 0 unsafe paths, 0 hash mismatches. ZIP SHA-256 is in its ignored local sidecar. This test candidate predates final report count reconciliation; the final archive includes the corrected reports and is independently hash-checked. | PASS |
| PKG-INTEGRITY-R3 | M14-003 | Create/extract `logs/releases/cyberlab-m11-m14-rc-20261219-r3.zip`; validate source manifest and compare backend/frontend hashes to tested r2 | 383 current non-ignored project files, no unsafe paths, every content hash matches; runtime/test code is byte-identical to clean-tested r2 | 384 ZIP entries; 0 unsafe paths; 0 manifest mismatches; 0 backend/frontend source differences from tested r2. ZIP sidecar SHA-256 is in the ignored local release area. | PASS |
| PKG-FINAL-R4 | M14-003 | Report-complete archive `logs/releases/cyberlab-m11-m14-rc-20261219-r4.zip`; validate sidecar, internal manifest, path/exclusion set and source identity after build | Final reports included; source behavior remains the tested r2/r3 candidate; no local-only files or generated output included | Final archive has 383 project files + manifest, 384 entries; 0 unsafe paths/mismatches; all backend/frontend source hashes match tested r2. External SHA-256 sidecar is the artifact hash record. | PASS |
| PKG-CANDIDATE-R6 | M14-003 | `logs/releases/cyberlab-m11-m14-rc-20261219-r6.zip`; compare external sidecar, internal per-file manifest, all archive paths, forbidden-content exclusions and backend/frontend source hashes to workspace | Candidate contains the final incident ID fix and password-free URL test fixtures; no credentials, local data or unsafe path | 384 project files + manifest, 385 entries; sidecar matches; 0 unsafe paths, hash mismatches, source differences or forbidden files. SHA-256 `fd267fccf2668867f3dabe9a827253715d30fdedfb2e153ec4e28f38776bcf5d`. | PASS |
| PKG-FINAL-R12 | M14-003 | Create and extract final report-complete `logs/releases/cyberlab-m11-m14-rc-20261219-r12.zip`; verify ignored sidecar, internal file manifest, safe paths, forbidden-content exclusions and tested-source identity | Final review archive contains current project source/docs; backend matches tested r6 and frontend changes are limited to the UTC timeline formatter/display and its regression test | 385 project files + manifest, 386 entries; sidecar matches archive SHA-256; 0 unsafe paths, hash mismatches or forbidden files; all backend files match tested r6 and only three expected frontend paths differ/add. Digest is recorded in the ignored sidecar. | PASS |
| PKG-PREVIEW-R2 | M14-003 | Candidate r2 extracted build; Vite preview on `127.0.0.1:4174` | Candidate serves locally; temporary process is cleaned up | HTTP 200 and CyberLab title verified; preview session received Ctrl+C, listener count was 0 afterward. | PASS |
| BROWSER-CDP | M12-012 | Attempted hidden Chrome 159 headless launch with isolated profile and loopback CDP port 9223 | Run read-only browser/accessibility checks without user cookies | Execution platform rejected `Start-Process` before process creation; port 9223 had no listener and no Chrome test ran. No policy workaround was attempted. | BLOCKED |
| BROWSER-CUA | M12-012, M14-004 | Computer Use `list_apps` → `get_window` → `activate_window`; refresh with `list_windows` and retry once | Capture actual UI/accessibility state and continue read-only visual review | Chrome app/window was returned. Both activation attempts failed with `failed to activate captured window`; no screenshot/tree or UI input was obtained. Followed skill recovery instructions and stopped. | BLOCKED |
| DB-HEAD | M13-003 | `python -m app.tools.db_migrate --target app --verify-head` | Current app schema equals supported Alembic head | Exit 0; `cyberlab` at `20261219_02`; read-only verification. | PASS |
| DB-PRESERVE | M13-003 | Pre/post row-count comparison after approved additive migration | Preserve every pre-existing application row | All 27 existing tables retained their prior row counts. Five additive M11/M12 tables exist; only the built-in scenario catalog has one fixed record. No live alert, incident, notification or simulation data was inserted; no SQLite import occurred. | PASS |
| DB-ROLE-SEPARATION | M03/M13 | Read-only role check against local `cyberlab` | Runtime role must not read Alembic history; migration role reads schema revision without superuser/database/role-creation privileges | `cyberlab_app` SELECT on `alembic_version` was denied as expected; `cyberlab_migrator` returned `20261219_02`, with `rolsuper`, `rolcreatedb`, and `rolcreaterole` all false. No grants or data changed. | PASS — LEAST PRIVILEGE |
| DB-PRIV | M13-004 | Read-only queries using migration and runtime roles | Runtime least privilege and role separation | Runtime role can read/insert only its allowed new records, cannot update/delete whole tables, and cannot change notification event identity. No grant was broadened. | PASS |
| APP-LOOPBACK | M14-001 | `Invoke-WebRequest` to UI, Swagger and Health; inspect listeners; read-only check at 2026-12-19 07:30:28 UTC | Local service endpoints respond only on loopback | UI `:5173`, Swagger `:8000/docs`, Health `:8000/api/v1/health` each HTTP 200. PostgreSQL listens at `[::1]:5432` and `127.0.0.1:5432`. This GET check does not constitute browser UI acceptance. | PASS — HTTP ONLY |
| APP-RUNTIME-REFRESH | M11/M12 integration | Read-only check of PostgreSQL vm_jobs; verify tracked process PID/start-time, then `scripts\stop.ps1` and `scripts\start.ps1`; GET health/OpenAPI/UI and Vite notification module | Runtime serves current notification-to-exact-incident API contract while preserving queued VM work | Initial OpenAPI lacked `incident_id`. No established UI/API connections; tracked process identities matched. Read-only job counts: succeeded=1, uncertain=1, queued/running=0. After tracked restart, Health `ok`; OpenAPI contains optional query `incident_id` bounded 1..2147483647; UI HTTP 200; Vite serves both exact-action links; listeners only `127.0.0.1:8000` and `127.0.0.1:5173`. Post-start read-only counts unchanged. No migration, VM command, or lifecycle/audit/notification data row change. | PASS (local integration smoke; no browser acceptance) |
| HOST-READONLY | M07/M13 live gate | Read-only invocation of the locally configured VMware and VirtualBox executables; Windows Wazuh service inventory | Read-only host discovery, no VM/service changes | Both CLI queries returned zero running VMs; Wazuh Windows service count 0. PostgreSQL 18 service Running on loopback. No VM lifecycle command or service installation was performed. Executable paths remain local configuration and are not embedded here. | PASS (read-only check only) |
| RESOURCE-R2 | M13-005 | Read-only RAM/CPU samples before and after sequential candidate backend suite | Maintain low-resource policy; defer if free RAM <2 GiB | Before: 5.86 GiB free, CPU 22%; after: 5.87 GiB free, CPU 20%. No unrelated process was stopped. | PASS |
| LAT-ALERT-30 | M12-009, M13-005 | PostgreSQL-backed alert API, 30 isolated `cyberlab_test` requests | Record measured sample statistics without inventing a live SLA | 30 samples; p50 11.33 ms, p95 12.00 ms, max 83.23 ms. | PASS (fixture/test DB only) |
| LAT-NOTIFY-10 | M11-009, M13-005 | 10 fixture notification commits to authenticated WebSocket TestClient on `cyberlab_test` | Measure software path; label source honestly | 10 samples; p50 13.25 ms, p95/max 54.35 ms. Output says `source=fixture; not-live-Wazuh`. | PASS (not live-source evidence) |
| SECRET-SCAN-R10 | M13-004, M14-003 | Final high-confidence scan after simulation formatter/docs changes; 385 non-ignored tracked/untracked files; scanner suppresses matched values | No private key, credential-bearing database URL, known cloud/chat token or JWT literal; no DB/VM/local env artifacts in source or candidate | Exit 0; 0 secret matches and 0 forbidden files. Ignored environment/database/log/cache/node_modules remain excluded. | PASS |
| SECRET-SCAN | M13-004, M14-003 | Final high-confidence scan of 384 non-ignored tracked/untracked project files for private-key headers, credential-bearing DB URLs, AWS/GitHub/Slack/Google tokens and JWT literals; scanner never prints values | No committed or packaged credentials, local database or VM artifacts | Exit 0; 0 matches and 0 forbidden files. Ignored `backend/.env`, database dumps, logs, cache, `node_modules` and VM files are excluded. | PASS |
| GIT-CHECKPOINT-R12 | M14-006 | Compare exact `git status --porcelain` inventory with the owner checkpoint, verify branch ancestry/staging/whitespace, and reconcile the current secret-scan count | Review packet must describe the actual combined working tree and branch without staging or publishing | Exact inventory match: 199 paths (34 modified, 165 untracked), 0 staged; HEAD ancestor of `origin/main`; diff checks exit 0; final high-confidence scan covers 385 project files with 0 matches. | PASS |
| GIT-DIFF | M14-006 | `git diff --check` and `git diff --cached --check` | No whitespace errors; no accidental staging | Final result recorded after all report edits. No files staged, committed or pushed. | PASS |

## Acceptance assertions by ticket

The individual assertion rows are recorded in each ticket under `docs/tickets/M11/` through `docs/tickets/M14/`. Directly reconciling those files gives 112 assertions: **97 PASS, 0 FAIL, 15 BLOCKED, 0 NOT RUN**. One blocked assertion explicitly requires both accessible UI checks and verified screen-reader speech. BLOCKED rows require genuine live, browser/speech or owner evidence; they are not counted as PASS. See [blockers and exact remaining procedure](BLOCKERS.md) and [owner UAT](OWNER-UAT.md).

## Not verified in this execution

- Remaining browser check: actual spoken screen-reader output. The exact 390 CSS px viewport, complete Tab/focus sequence, duplicate-submit, and non-admin disable/enable were verified for all applicable UAT routes and are documented in `BROWSER-UAT.md`. No automated axe/Playwright/Cypress accessibility scanner is configured; the spoken output must not be inferred from component/API tests or the browser accessibility tree.
- Wazuh Manager/Agent installation and a genuine benign event: no service or verified authenticated guest source exists. Synthetic fixture events were restricted to `cyberlab_test`; they are not live evidence.
- Real VM lifecycle, guest changes, alert ingestion to the real database, external publication or owner acceptance: not performed.

## Supplemental gap-closure verification — 2026-12-20 UTC

| Evidence ID | Assertion | Environment and command | Expected | Actual / side effects | Status |
|---|---|---|---|---|---|
| FI-BE-01 | M05 VM unregister safety | `cd backend; .\.venv\Scripts\python.exe -m pytest -q tests/test_m05_inventory_postgres.py::test_m05_vm_unregister_archives_only_cyberlab_record_and_blocks_active_jobs` | PostgreSQL-only archive, active-job conflict, audit and RBAC; no provider call | 1 passed. Random test schema in `cyberlab_test`; no production row or provider state changed. One Starlette/httpx deprecation warning. | PASS |
| FI-BE-02 | Dashboard, password reset, metrics history and full backend regressions | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | Full suite on dedicated PostgreSQL test schemas | 159 passed, 13 subtests passed, 0 failed; one Starlette/httpx deprecation warning. `cyberlab` untouched. | PASS |
| FI-FE-01 | Full frontend regression | `cd frontend; npm test` | All unit/contract tests | 54/54 passed. | PASS |
| FI-FE-02 | Whole frontend typecheck, lint and build | `cd frontend; npm run typecheck; npm run lint; npm run build` | Full JS/JSX source is typechecked; lint and production build succeed | All PASS; Vite 6.4.6 transformed 1,618 modules. | PASS |
| FI-BE-03 | Backend static checks | `cd backend; ruff check app migrations tests; mypy app tests migrations` | No lint/type errors | Ruff PASS; Mypy PASS, 100 source files. | PASS |
| FI-MIG-01 | Working-tree Alembic graph | `cd backend; .\.venv\Scripts\python.exe -m alembic -c migrations\alembic.ini heads; .\.venv\Scripts\python.exe -m alembic -c migrations\alembic.ini history --verbose` | One supported linear head with `20261219_02` as parent | One head `20261221_01`, parent `20261219_02`. This command did not upgrade a database. Production remains at `20261219_02`. | PASS |
| FI-LIVE-01 | Runtime source/schema parity | Read-only GET health/OpenAPI on loopback ports 8000 and 8011; read-only DB revision via migration role | Both runtime APIs expose current routes and production schema is at source head | All health/UI URLs returned HTTP 200, but both OpenAPI documents omit password-reset and resource-history routes; production revision is `20261219_02`, local head is `20261221_01`. No restart or migration was done. | FAIL — parity |
| FI-SEC-01 | Candidate secret/path scan | 51 current Git candidate paths, unstaged | No private-key header, credential-bearing PostgreSQL URL or local user path | High-confidence scan rerun after the `M14-003` report edit; no matches. Broader password-assignment matches in isolated tests are synthetic fixtures only. Nothing staged. | PASS |
| FI-GIT-01 | Checkpoint ancestry and scope | `git status --short; git rev-list --left-right --count origin/main...HEAD; git merge-base --is-ancestor origin/feature/m07-wazuh HEAD` | Exact reviewed candidate and safe ancestry | `origin/main...HEAD` is `0 0`; M07 branch is ancestor. Current tree has 51 candidates (39 tracked modifications, 12 untracked) and 0 staged; no commit/push because current paths/branch differ from the approved 17-file checkpoint. | BLOCKED — approval scope mismatch |
| FI-UAT-01 | Releasing UAT processes | Read-only `Get-NetTCPConnection` for ports 5174/8011 at 2026-12-20 19:15 UTC | Stop only if no user activity remains | Three established TCP connections were present; UAT processes/schema were left running and intact to avoid interrupting active sessions. | BLOCKED — active connections |
| FI-PKG-01 | Release candidate r1 integrity | `git ls-files -z --cached --others --exclude-standard`; build ZIP and SHA-256 manifest under ignored `logs/releases`; reopen ZIP and validate CRC/path/hash/exclusions | Full repo source and current changes, no local secrets/data/generated folders | 400 source files + manifest (401 entries); CRC clean, 0 traversal, 0 forbidden files, 0 manifest mismatches, 0 private-key/DB-URL/local-user-path matches. SHA-256 `f644017adc9f7d7c6e555971a803cae28abb7ecc5b24cac6f35a3fb661eaff23`. Artifact is local only and not clean-extracted or deployed. | PASS — package integrity only |
| FI-PKG-02 | Reconciled release candidate r2 integrity | Build from repository root after updating the exact 51-path checkpoint and current resource/UAT snapshot; reopen ZIP and verify CRC, path safety, per-file manifest and high-confidence secret scan | Current non-ignored project files, no local secrets/data/generated folders | 400 source files + manifest (401 entries); CRC clean, 0 traversal, 0 forbidden files, 0 manifest mismatches, 0 secret/path matches; sidecar matches ZIP digest. Artifact remains local/ignored, not clean-extracted, deployed or published. | PASS — package integrity only |

## Current-source follow-up — 2026-12-20 20:27 UTC

- The final-integration report supersedes earlier supplemental totals: backend suite 163 passed + 13 subtests; frontend 57/57; Ruff, MyPy (74 configured files), compileall, full-source typecheck, lint, build and Alembic head `20261221_02` PASS. Production remains `20261219_02` and was not migrated.
- Browser current-source evidence includes Admin network/interface/IP workflow and Analyst sampled route authorization. Operator/Viewer current-source UAT remains NOT RUN. Exact test schema in `cyberlab_test` and task-owned ports 5175/8012 were cleaned; existing UAT ports 5174/8011 were retained.
- Current candidate r6 is local and ignored; 408 source files plus internal manifest/metadata, 410 entries. Integrity checks pass, but it has not been clean-extracted, deployed, committed or published. Current git scope is 71 paths on `feature/final-live-integration`; the prior 17-path approval for `feature/m07-wazuh` does not match and no Git write occurred.

### Final integration release package — 2026-12-20 22:18 UTC

| Test ID | Scope | Actual result | Status |
|---|---|---|---|
| FI-PKG-R15 | Package current non-ignored source, create internal SHA-256 manifest, reopen archive, verify CRC/path/exclusions/secret patterns and external sidecar | `logs/releases/cyberlab-m00-m14-final-integration-rc-20261220-r15-final.zip`; 411 project files + manifest, 412 ZIP entries, 411 manifest hashes matched; 0 traversal paths, forbidden artifacts or high-confidence secret-pattern matches. External SHA-256 is in ignored `.zip.sha256` sidecar. Artifact is local and not extracted/deployed/published. | PASS — package integrity only |

## Warning and resolved transient errors

- Full backend test runs each emit one upstream Starlette/httpx TestClient deprecation warning; it does not fail tests. Do not make an unpinned dependency change solely to suppress it.
- A workspace `npm ci` initially hit Windows `EPERM` because a tracked Vite process held esbuild files. Only the project processes identified by its PID records were stopped; install then passed in workspace and in extracted release candidate.
- A broader mypy run initially exposed two test annotations/narrowing errors; these were corrected and the full 103-file mypy run plus affected test files passed.

## Current-source browser availability — 2026-12-22 06:31 UTC

| Evidence ID | Ticket | Environment and check | Actual result / side effects | Status |
|---|---|---|---|---|
| BROWSER-TARGET-20261222 | M12-012, M14-004 | Computer Use `sky.list_apps()` / `sky.list_windows()`; read-only listener check for 5173/5174/5175/8000/8011/8012 | Computer Use returned only VMware Workstation and File Explorer windows; no browser window. Current-source UAT 5175/8012 are stopped; production 5173/8000 and older UAT 5174/8011 remain loopback listeners. No Chrome profile was opened, no login/input was sent and no application data changed. | BLOCKED |

This does not replace or invalidate earlier browser evidence. No fresh browser run was possible in this check; the previously recorded current-source flows from 2026-12-21 remain valid evidence for those assertions. Actual screen-reader speech remains unverified.
## Targeted regression after login fix — 2026-12-22 15:27 UTC

| Check | Command/result | Status |
|---|---|---|
| Frontend unit/regression suite | `npm.cmd test` — 62/62 pass | PASS |
| Frontend lint | `npm.cmd run lint` | PASS |
| Full frontend typecheck | `npm.cmd run typecheck` | PASS |
| Production build | `npm.cmd run build` | PASS |
| Wazuh parser regression | `backend\.venv\Scripts\python.exe -m pytest tests/test_wazuh_parser.py -q` from `backend` — 30 pass | PASS |
| Wazuh provisioning/security helper suite | `backend\.venv\Scripts\python.exe -m unittest discover -s scripts\tests -v` — 30 pass | PASS |
| Current-source browser roles/session | Admin, Analyst, Operator, Viewer; auth, RBAC, reports/CSV and notification empty state | PASS for recorded assertions |
| Notification panel keyboard/focus | Accessible names and status; Tab order through close/filter/sound/mark-read/alert; Escape closes and restores trigger focus; unread state unchanged | PASS — current-source UAT, 2026-12-22 16:54 UTC |
| Narrator actual speech | No supported audio-input path in automation | NOT RUN; owner listening required |

### Owner-provided live event-path diagnostics — 2026-12-23

| Case | Verification | Actual result | Status |
|---|---|---|---|
| WZ-LIVE-06 | Owner-run elevated Windows Agent diagnostic and XML FIM entry | Agent 4.14.11, service Running, enrolled key present, XML parse/scope checks PASS, `realtime=yes` on the approved test directory, no recent Agent warnings/errors. | PASS — Agent readiness only |
| WZ-LIVE-07 | Owner-provided Ubuntu `wazuh-control status` | Core standalone Manager daemons, including remoted, syscheckd, analysisd, logcollector, db, authd and apid, are running; cluster daemon is inactive as expected. | PASS — daemon presence only |
| WZ-LIVE-08 | Strict pinned SFTP metadata after the sole approved marker; read-only PostgreSQL counts | `alerts.json` remains absent about 15 minutes after the marker; production alerts, incidents and notifications remain zero. No second event was created. | FAIL — genuine event not observed |
| WZ-LIVE-09 | Read-only Manager alert-file/config inspection | Owner screenshot did not return file metadata or `jsonout_output`/`log_format`/`log_alert_level`. Agent's pinned SSH `sudo -n` check stopped at `sudo: a password is required` before running the diagnostic. | BLOCKED — one owner interactive sudo check required |
| WZ-LIVE-10 | Dashboard, notification, incident, audit and CSV assertions for this genuine event | No Manager alert exists to trace into CyberLab. No fixture or synthetic record was substituted. | NOT RUN — source event prerequisite failed |

### Wazuh Windows Agent route recovery — 2026-12-22 16:54 UTC

| Check | Command/result | Status |
|---|---|---|
| Route source parsing regression | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1` — CIM-shaped source resolves; other interface and non-VMnet1 reject | PASS |
| Live host-only route | `Test-NetConnection <WAZUH_MANAGER_HOST_ONLY_IP> -DiagnoseRouting` + local helper; selected source maps to VMnet1 interface 17 | PASS — read-only |
| Host-only service ports | TCP/1514 and TCP/1515 probes to approved Manager endpoint | PASS |
| Previous installer attempt | `Get-Service WazuhSvc` — service absent; failure occurred before MSI | PASS — no installation side effect |
| PowerShell parser and `git diff --check` | Installer, helper, staging wrapper, regression test parse; diff check clean | PASS |

### Windows Agent install sequencing hardening — 2026-12-22 17:12 UTC

| Check | Command/result | Status |
|---|---|---|
| MSI install arguments | Targeted config regression verifies MSI receives only `/i`, package path, `/qn`, and verbose log path; no `WAZUH_*` variables; embedded-quote path is rejected | PASS |
| Configure before service | Source review: MSI returns before `ossec.conf` mutation; service is verified stopped; config is atomically written and checked by Wazuh binaries before explicit `Start-Service` | PASS — sequence review; real endpoint retry not run |
| Wazuh 4.14 documented order | Official 4.14 Windows guide shows MSI installation followed by separate `Start-Service wazuhsvc` step | PASS — documentation review |
| Real MSI/service/enrollment | Requires elevated PowerShell on owner host | NOT RUN |

### Read-only current-source UAT guard — 2026-12-22 17:15 UTC

| Check | Command/result | Status |
|---|---|---|
| Test database target | Python read-only connection with test runtime and migration roles; verified loopback `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, non-superuser runtime, and separate roles | PASS |
| Least-privilege boundary | Runtime role denied SELECT on `alembic_version`; migration role read the revision using a read-only transaction | PASS |
| Current-source dashboard | Browser opened `127.0.0.1:5175/dashboard`; dashboard rendered and browser console reported no errors/warnings; no writes/actions performed | PASS |

### Windows Agent staged artifacts — 2026-12-22 17:16 UTC

| Check | Command/result | Status |
|---|---|---|
| Public Manager CA staging | Rechecked local ProgramData certificate; SHA-256 pin, validity and CA constraints match reviewed values | PASS |
| Wazuh Agent MSI staging | Rechecked staged 4.14.11-1 MSI; Authenticode publisher/signature and expected SHA-512 match | PASS |
| Install side effects | `Get-Service WazuhSvc` absent; expected Agent directory absent | PASS — MSI not run |

### Windows Agent route retry validation — 2026-12-22 17:22 UTC

| Check | Command/result | Status |
|---|---|---|
| Actual Windows route object | Current installer helper received the live `Microsoft.Management.Infrastructure.CimInstance`; resolved `<WINDOWS_HOST_ONLY_IP>` on VMware Network Adapter VMnet1 | PASS — read-only |
| Manager host-only ports | `Test-NetConnection <WAZUH_MANAGER_HOST_ONLY_IP> -Port 1514/1515` — both reachable | PASS — read-only |
| Regression | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1` | PASS |
| Install side effects | `Get-Service WazuhSvc` absent; the failed attempt did not install MSI | PASS — verified |
| Real Agent enrollment | Not attempted during this check; requires elevated PowerShell owner execution | NOT RUN |

### Windows Agent partial MSI install recovery — 2026-12-22 17:30 UTC

| Check | Command/result | Status |
|---|---|---|
| MSI install | Wazuh verbose MSI log reports product `Wazuh Agent`, version `4.14.11`, installation completed successfully, return code 0 | PASS |
| Windows package layout | Read-only file inventory shows `wazuh-agent.exe`; the expected per-daemon `wazuh-*.exe` validator files are absent | PASS — actual package evidence |
| Post-failure safety | `WazuhSvc` is Stopped; `client.keys` length is 0; no Agent heartbeat or FIM event is claimed | PASS — read-only |
| Config rollback verification | Non-elevated file read is denied; installer-created baseline file exists. Recovery will compare current config hash with that baseline before any write | BLOCKED — privileged read/write required |
| Recovery implementation | Source now reuses only a stopped 4.14.11 install at the exact service path, with empty keys and baseline config hash; MSI is skipped | PASS — local code review + targeted tests |
| Recovery regression and parse | `scripts/tests/test_wazuh_windows_agent_config.ps1`; PowerShell parser for 4 changed scripts | PASS |
| Agent service/Manager heartbeat | Not started yet; needs approved elevated recovery invocation | NOT RUN |

### Wazuh Agent recovery final local check — 2026-12-22 17:33 UTC

| Check | Actual result | Status |
|---|---|---|
| Windows Agent state | `WazuhSvc` Stopped; `wazuh-agent.exe` present; `client.keys` length 0; dedicated FIM directory empty | PASS — read-only |
| Recovery regression | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1` | PASS |
| PowerShell parser | 4 scripts parsed with no syntax errors | PASS |
| Diff check | `git diff --check` completed without whitespace errors (only existing CRLF normalization warnings) | PASS |
| High-confidence secret-pattern scan | 55 changed paths, no private-key/credential-URL/credential-assignment matches; staged paths 0 | PASS — pattern scan only |
| Elevated recovery invocation | Tool process is medium integrity; no elevated PowerShell window is exposed to the available computer-use surface and tool escalation is unavailable under current policy | BLOCKED — elevated owner shell is the prerequisite |

### Wazuh 4.14 configuration contract — 2026-12-22 17:34 UTC

| Check | Evidence | Status |
|---|---|---|
| CA pin field support | Wazuh 4.14 `client` reference documents `<enrollment><server_ca_path>` and says it verifies the Manager certificate; absolute paths are allowed | PASS |
| Windows configuration location | Wazuh 4.14 Windows enrollment guide uses `C:\Program Files (x86)\ossec-agent\ossec.conf` | PASS |
| Validator assumption | Official configuration verification examples use `/var/ossec/bin` daemon executables; live Windows MSI inventory lacks those per-daemon binaries | PASS — docs + host evidence |


### Collector and Agent follow-up — 2026-12-22 17:38 UTC

| Check | Command/result | Status |
|---|---|---|
| Windows recovery regression | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1` | PASS |
| Backend parser regression | `backend\.venv\Scripts\python.exe -m pytest -q tests/test_wazuh_parser.py` — 30 passed | PASS |
| Manager API read | HTTPS using configured CA and read-only account; one active internal Manager agent; no IDs or credentials emitted | PASS |
| Pinned SFTP directory | Known-host verified; `/var/ossec/logs/alerts` has zero entries | PASS — transport; no alert available |
| Production collection | Collector enable flag false; no worker/database operation invoked | NOT RUN — intentionally disabled |
| Agent recovery | Windows MSI installed, service Stopped; guarded elevated recovery remains pending | BLOCKED — elevated token unavailable to agent |


### Current-source UAT runtime and source checkpoint — 2026-12-22 17:47 UTC

| Check | Evidence | Status |
|---|---|---|
| UAT UI/API | Loopback `5175/8012`; UI root 200, `/api/v1/health` 200, OpenAPI has 78 paths | PASS |
| UAT DB guard | `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; separate non-superuser runtime/migration roles; read-only query | PASS |
| Least privilege | Runtime role denied `alembic_version`; migration role can read revision in a read-only transaction | PASS |
| Existing UAT alert state | Historical checkpoint age about 12 hours; 2,408 alert rows already exist; provenance is not re-established in this check | PASS — observed only; not current-event evidence |
| Current SFTP alert path | Read-only host-key-pinned listing completed and returned zero entries | PASS — transport/path probe only |
| Current alert ingest | No alert file exists to consume; no DB/worker event run | NOT RUN — source event prerequisite absent |
| Production runtime | UI/API ports 5173/8000 closed; `.env` enables VM job and metrics workers, so default production startup was not attempted | BLOCKED — unsafe to start default workers without the relevant gate |


### Guest access and host capacity — 2026-12-22 17:49 UTC

| Check | Evidence | Status |
|---|---|---|
| SSH identity and guest | Strict pinned host-key SSH; Ubuntu 24.04.5, Wazuh 4.14.11-1, Manager/gateway active | PASS |
| Guest resources | 2 vCPU, ~3.1 GiB available, ~44 GiB root free | PASS |
| Listener binding / host-only | TCP/1514, 1515, 55000 pass on VMnet1; 1514 binds VMnet1 and 1515 binds wildcard | PASS — observed |
| NAT-side exposure | TCP/1514, 1515, 55000 probes to `<WAZUH_GUEST_NAT_IP>` fail | PASS — inbound filtered |
| Host capacity | ~3.55 GiB RAM available, CPU sample 11%, D: ~112 GiB free | PASS — sample only |
| Extra VM start | Not attempted because available host RAM is below the 4 GiB start gate | NOT RUN — capacity gate |

### UAT schema and live endpoint verification — 2026-12-23 06:05 UTC

| Check | Evidence | Status |
|---|---|---|
| Previous UAT process target | Read-only process environment showed `cyberlab_test` with default `public` schema; old project listeners `8012/5175` were stopped and verified closed | PASS — unsafe target removed |
| Replacement UAT database guard | Test runtime/migration URLs both loopback `cyberlab_test`, distinct non-superusers; exact schema owner/head and runtime access checked | PASS |
| Replacement UAT process environment | Live API PID environment: `DATABASE_URL` resolves to `cyberlab_test`, `PGOPTIONS` selects `m12_test_164f760d21a644baa506437ee4b6ab8a`; workers false | PASS |
| Replacement UAT endpoints | UI `5176` HTTP 200, API health through Vite proxy `ok`, OpenAPI 78 paths | PASS |
| Interactive browser | Screenshot shows Windows PIN lock screen; no input/authentication attempted | BLOCKED — owner must unlock Windows |
| Narrator spoken output | No human speech observation | NOT RUN |

### Focused regression refresh — 2026-12-23 06:54 UTC

| Case | Command / verification | Actual result | Status |
|---|---|---|---|
| WZ-REG-03 | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/test_wazuh_windows_agent_config.ps1`; same for `test_wazuh_windows_agent_diagnostic.ps1` | Both config-scope/atomic-write and read-only diagnostic safety tests passed. | PASS — 2 tests |
| WZ-REG-04 | `python -m unittest discover -s scripts/tests -v` | Wazuh env, collector, gateway, Manager provisioning/enrollment tests all passed. | PASS — 40 tests |
| WZ-REG-05 | From `backend/`: `.venv\Scripts\python.exe -B -m pytest -q tests/test_wazuh_parser.py` | Parser and timestamp regressions passed. An initial invocation from repository root failed collection due to wrong import working directory; corrected invocation passed. | PASS — 30 tests |
| WZ-REG-06 | From `backend/`: `.venv\Scripts\python.exe -B -m pytest -q tests/test_m07_security_postgres.py --tb=short --maxfail=1` | Tests used disposable PostgreSQL schemas under guarded `cyberlab_test`; one pre-existing Starlette/httpx deprecation warning. | PASS — 29 tests |
| WZ-REG-07 | `npm.cmd test --prefix frontend`; `npm.cmd run lint --prefix frontend`; `npm.cmd run typecheck --prefix frontend` | 62 tests passed; ESLint and full TypeScript checking exited 0. | PASS |
| WZ-SEC-01 | Secret-pattern scan over all current changed/added paths; `git diff --check` | 57 paths scanned; no private-key block, credential URL, or credential assignment found; diff check exit 0 with CRLF normalization warnings. | PASS |
| WZ-LIVE-03 | Run live Agent diagnostic from current Codex token | It fails closed with `DIAGNOSTIC=BLOCKED reason=Administrator_required`, exit 2. Owner ACL evidence is sufficient but does not expose the live XML/log to this token. | BLOCKED — elevated owner execution required |

### Live Agent and Collector readiness — 2026-12-23 09:47 UTC

| Case | Command / verification | Actual result | Status |
|---|---|---|---|
| WZ-REG-08 | From `backend/`: `.venv\Scripts\python.exe -B -m pytest tests/test_wazuh_parser.py -q` | Missing/empty source → first real line regression plus existing parser/SFTP tests; 32 passed. | PASS |
| WZ-REG-09 | `python -m ruff check app/integrations/wazuh.py tests/test_wazuh_parser.py`; targeted PostgreSQL `test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation` | Ruff clean; 1 PostgreSQL Agent/RBAC workflow passed in isolated schema (one existing Starlette/httpx warning). | PASS |
| WZ-LIVE-04 | Owner-run Agent wrapper and current-source read-only Manager API | Windows Agent 4.14.11-1 connected; Manager 4.14.11 reports `<registered-windows-agent>` active. | PASS |
| WZ-LIVE-05 | Read-only API/SFTP preflight with configured CA and pinned known-hosts | Manager API succeeded; SFTP host-key/auth succeeded. `alerts.json` absent; empty initial source cursor candidate, no payload returned. | PASS — no event created |
| WZ-SEC-02 | Read-only production DB/privilege query | `cyberlab`/`20261221_03`; no `local-manager` checkpoint and no security policies. Agent sync has scoped column UPDATE only; audit is not UPDATE/DELETE. | PASS — read only |
| WZ-BLOCK-03 | Production Collector + auto-incident policy | Owner đã duyệt một cửa sổ thu thập EOF có guard; source và checkpoint phải đạt trước khi thu thập. Policy global theo min-level sẽ ảnh hưởng nhiều alert hơn event thử. | BLOCKED — Manager source file có thật nhưng SFTP bind target chưa mounted; không ghi policy/checkpoint |
| WZ-UAT-02 | Owner xác nhận thủ công Notifications bằng Windows Narrator | Tên accessible của Notifications được đọc; Escape đóng panel và đưa focus về nút mở | Owner xác nhận đã nghe nhãn Notifications và focus quay lại nút Notifications sau Escape. Phạm vi này không chứng minh toàn bộ điều hướng screen reader. | PASS — xác nhận thủ công của owner |
| WZ-SEC-03 | Secret-pattern scan and `git diff --check` | 59 candidate files scanned; no high-confidence secret match; diff check passed with CRLF normalization warnings. Zero staged paths. | PASS |

## Current live integration evidence — 2026-12-23 10:07 UTC

| Evidence ID | Acceptance | Environment and command | Expected | Actual / side effects | Status |
|---|---|---|---|---|---|
| LIVE-WAZUH-AGENT | Manager/Agent connectivity | Read-only `WazuhManagerAPI.list_agents()` using configured TLS CA; owner-run elevated wrapper output | Manager version and external Agent are active; no credential disclosure | Manager `Wazuh v4.14.11`, total 2 agents; `<registered-windows-agent>=active`. Owner wrapper confirms 4.14.11-1 connected and FIM-only test path. No FIM event or DB write. | PASS |
| LIVE-BROWSER-SMOKE | Current-source Admin session/dashboard | Guarded `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, Collector/jobs disabled | Login, dashboard render, logout without production target | Passed on temporary loopback 5175/8012 pair; it was stopped after use. Existing UAT rows are not genuine Wazuh evidence. Owner pair 5176/8013 remained healthy. | PASS |
| LIVE-GUEST-ISOLATION | Guest network boundary | Strict pinned SSH and read-only guest facts | Verify interfaces/routes and firewall before claiming isolation | Ubuntu 24.04.5 and host-only/NAT interfaces recorded; default route uses NAT. Exact UFW rules were not available without interactive sudo. No route/firewall change. | PARTIAL |
| LIVE-PRODUCTION-EVENT | Bằng chứng Wazuh end-to-end thật | Owner đã duyệt một cửa sổ EOF có guard và một event lành tính | Một event thật mới đi qua Dashboard/Notification/Incident/Audit/CSV | Manager/Agent API active, nhưng SFTP không thấy `alerts.json`; checkpoint degraded/no-gap. Collector vẫn paused; không cursor apply/policy/event. Full chain Alert 8521 trước đây là bằng chứng riêng. | BLOCKED — chưa xác minh được EOF source |
| LIVE-NARRATOR-VM | Tách bằng chứng Narrator và VM lifecycle | Narrator: owner nghe nhãn Notifications và xác nhận focus return; VM: cần một VM/action được owner chọn và thao tác live | Narrator assertion hẹp đã được owner xác nhận; chưa chạy lifecycle command trong lượt này | PASS — Narrator assertion của owner; NOT RUN — live VM lifecycle |
## Regression recheck — 2026-12-23 18:00 UTC

- **PASS:** PowerShell Windows Agent config and diagnostic regressions; PowerShell parser checks for the changed installer/provisioning/diagnostic wrappers; Bash syntax and isolated certificate self-test; Wazuh provisioning/helper unit suite **40/40**.
- **PASS:** Backend Wazuh parser/SFTP suite **32/32** and PostgreSQL security/RBAC integration suite **29/29** on the guarded test database. One existing Starlette/httpx deprecation warning was emitted.
- **PASS:** Frontend tests **62/62**, ESLint, full TypeScript typecheck and Vite production build.
- These checks do not resolve the live source event gap: Manager `alerts.json` is still absent; Dashboard/Notification/Incident/Audit/CSV checks for a real alert remain **NOT RUN**. No production event or VM action was created during this regression run.

## Alert-to-incident integration refresh — 2027-01-02 02:48 UTC

| Case | Command / evidence | Expected result | Actual result | Status |
|---|---|---|---|---|
| SEC-INCIDENT-FROM-ALERT-01 | From `backend/`: `.venv\Scripts\python.exe -m pytest -q tests/test_m07_security_postgres.py::test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation` | Create an incident with one existing `alert_id`; exact alert association is returned by detail and creation has a success audit | 1 passed on guarded disposable `cyberlab_test`; no production DB write. Existing Starlette/httpx deprecation warning only. | PASS |
| UI-INCIDENT-FROM-ALERT-01 | `npm.cmd test`; `npm.cmd run lint`; `npm.cmd run typecheck`; `npm.cmd run build` from `frontend/` | Role-gated Alert action carries a bounded ID into incident create; frontend regression, lint, typecheck and production build pass | 67/67 tests; lint/typecheck exit 0; Vite transformed 1,622 modules and built successfully. Live dev source endpoint returned HTTP 200 with the new action. | PASS |
| UI-INCIDENT-FROM-ALERT-BROWSER-ADMIN | Authenticated Admin in loopback UAT `5177/8014` | Open Alert detail, follow “Create incident from this alert”, create an incident, verify alert association and audit | In `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`, Alert #2408 opened the form with ID prefilled; created Incident #2; detail showed Alert #2408; Audit Logs showed one `security.incident.create` success. Read-only DB recheck confirmed incident #2 → alert #2408 and exactly one success audit. | PASS — isolated test DB only |
| UI-INCIDENT-FROM-ALERT-BROWSER-RBAC | Viewer/role browser session in isolated UAT | Confirm roles without `incidents:manage` do not see the action and API continues to deny create | App permission wiring and frontend regression pass; no Viewer browser session was run in this follow-up. | NOT RUN |

## Wazuh source recovery and genuine FIM event — 2027-01-02 03:25 UTC

| Case | Command / evidence | Expected result | Actual result | Status |
|---|---|---|---|---|
| WZ-SFTP-MOUNT-01 | Owner-run pinned SSH: start `var-lib-cyberlab\x2dwazuh\x2dsftp-var-ossec-logs-alerts.mount`; `findmnt` on the SFTP alert directory | Source is visible through the approved read-only bind mount | Unit `active` (still `disabled` for boot); source is `/var/ossec/logs/alerts`; mount options include `ro`. The source file was not changed. | PASS |
| WZ-CURSOR-REBASELINE-01 | `backend\.venv\Scripts\python.exe -m app.tools.wazuh_cursor --rebaseline-after-gap`, then the same command with `--apply` | Read-only target/source checks pass; apply acquires Collector advisory lock and moves only the gap checkpoint to a stable EOF, preserving all alert/quarantine rows | Preflight `READY` on `cyberlab/public` as `cyberlab_app`; 9,067 alerts and 2 quarantine rows preserved. `--apply` returned `APPLIED`, skipping 51,943 existing source bytes; subsequent read-only check found healthy/no-gap at offset 51,943. No migration or history import. | PASS |
| WZ-COLLECTOR-RECOVERY-01 | `scripts/enable-production-wazuh-collector.ps1 -Enable`; guarded read-only cursor verifier | Production Collector is enabled and catches up from the approved EOF | Database target guard passed (`cyberlab/public`, `cyberlab_app`, loopback); helper returned `RESULT=PASS`, `COLLECTOR_FLAG=true`, backend health `ok`. Cursor returned healthy/no-gap at offset and source size 61,625. Alert rows rose from 9,067 to 9,077 after EOF; existing records remained intact. | PASS |
| WZ-AGENT-STATUS-01 | `logs/uat/read-wazuh-agent-status.py` | Manager and Windows Agent remain active after recovery | Manager `4.14.11`; registered Windows Agent `001` active on `4.14.11`. No key or credential was printed. | PASS |
| WZ-FIM-EVENT-02 | One approved benign marker `cyberlab-fim-acceptance-dd55966e3d344ccd9d85e8786ab5e067.txt`; guarded read-only production DB query | A real FIM event from the Windows Agent is stored as a real alert | Alert `9081`, Agent `cyberlab-windows-host` (`001`), rule `554`, level `5`; the stored source JSON matched the unique marker filename. Cursor was healthy/no-gap and reached source EOF; current count was 9,084 at event verification and 9,087 on the next read. | PASS — genuine source event |
| WZ-FIM-DOWNSTREAM-02 | UI Admin live và PostgreSQL linkage check chỉ đọc | Nếu tạo policy tạm, giới hạn vào Agent 001/rule 554 và một cửa sổ FIM đã duyệt; xác minh Dashboard/Notification/Incident/Audit/CSV | Admin đã xem Alert 9081 và CSV 42 dòng cùng export audit. Alert 9081 không có incident link, auto-incident hay notification liên quan. Không tạo policy/incident mới. Full chain Alert 8521 là riêng. | NOT RUN — guard EOF source chặn trước event mới/downstream workflow |

Bằng chứng ở đầu file cập nhật trạng thái production ngày 2027-01-02 và supersede các ghi chú cũ về source/phiên đăng nhập. Mục này không đánh dấu toàn bộ M07–M14 đã được owner nghiệm thu; tương quan mục tiêu qua hypervisor và các gate Browser/acceptance còn mở.

## PostgreSQL alert triage and notification refresh regression — 2027-01-03 01:09 +07

| Case | Command / evidence | Expected | Actual | Status |
|---|---|---|---|---|
| BUG-TRIAGE-LOCK-01 | `backend/.venv/Scripts/python.exe -B -m pytest tests/test_m07_security_postgres.py -q --tb=short` | Admin triage updates only the triage column, logs one audit, duplicate transition conflicts, runtime grant remains least privilege | 50 passed on disposable schema in `cyberlab_test`; one existing Starlette/httpx deprecation warning. Production data was not used for the test. | PASS |
| NOTIFICATION-REFRESH-RACE-01 | `npm.cmd test --prefix frontend` | A live invalidation during a pending REST read causes a follow-up reconciliation; cleanup prevents further refresh | 71/71 tests passed, including the new serialized-refresh race regression. | PASS |
| STATIC-BUILD-01 | `ruff check app/repositories/security.py tests/test_m07_security_postgres.py`; `mypy app`; `npm.cmd run lint --prefix frontend`; `npm.cmd run typecheck --prefix frontend`; `npm.cmd run build --prefix frontend` | Checks pass without schema/API contract weakening | All passed; Vite transformed 1,623 modules. | PASS |
| LIVE-TRIAGE-POSTFIX-01 | Production alert triage in browser | Valid user-selected triage returns 200 and writes audit | Source fix is ready, but a direct backend restart command was blocked by automatic command review before execution. No process or data changed; no action status was inferred from the earlier failed click. | BLOCKED — restart required |
| LIVE-NOTIFICATION-9141 | Read-only production DB and current panel | New incident notification appears only when an incident is created | Current alert had no incident link or direct notification; socket status was connected. Existing contract does not emit a notification for a standalone alert. No incident or notification was created. | PASS — behavior matches contract |
