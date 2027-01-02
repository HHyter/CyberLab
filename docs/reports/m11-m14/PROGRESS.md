# Tiến độ ticket M11–M14

Số ticket bên dưới vẫn được đối chiếu từ từng file; bằng chứng live được cập nhật thêm ngày 2027-01-02 trong `../final-integration/LIVE-INTEGRATION-RESULTS.md`. Cột software, live và owner độc lập nhau; software PASS không đồng nghĩa toàn bộ live workflow đã đạt hoặc owner đã nghiệm thu.

**37 tickets:** 30 VERIFIED, 4 IMPLEMENTED, 3 BLOCKED. **112 assertion rows:** 97 PASS, 0 FAIL, 15 BLOCKED, 0 NOT RUN, reconciled directly from ticket files. M14-007 software handover is now VERIFIED because the four final-integration reports were produced; its live gate remains BLOCKED and owner PENDING.

Git checkpoint review packet: [`GIT-CHECKPOINT.md`](../m07-m10/GIT-CHECKPOINT.md) records the branch ancestry and exact combined M07–M14 working-tree inventory. The candidate includes shared files, so an M07–M10-only publish would require patch-level separation. No paths are staged; the active goal does not authorize Git publication.

| Ticket | Software | Live | Owner | Changed paths | Evidence | Next |
|---|---|---|---|---|---|---|
| [M11-001](../../tickets/M11/M11-001.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-002](../../tickets/M11/M11-002.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-003](../../tickets/M11/M11-003.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-004](../../tickets/M11/M11-004.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-005](../../tickets/M11/M11-005.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-006](../../tickets/M11/M11-006.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-007](../../tickets/M11/M11-007.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-008](../../tickets/M11/M11-008.md) | IMPLEMENTED | BLOCKED | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | See exact prerequisite in [BLOCKERS](BLOCKERS.md) and [OWNER-UAT](OWNER-UAT.md). |
| [M11-009](../../tickets/M11/M11-009.md) | VERIFIED | NOT RUN | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M11-010](../../tickets/M11/M11-010.md) | BLOCKED | BLOCKED | PENDING | backend/app/{api/v1/notifications.py,repositories/notifications.py,services/notifications.py,realtime/}; frontend/src/features/notifications/ | [TEST-RESULTS](TEST-RESULTS.md) | See exact prerequisite in [BLOCKERS](BLOCKERS.md) and [OWNER-UAT](OWNER-UAT.md). |
| [M12-001](../../tickets/M12/M12-001.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-002](../../tickets/M12/M12-002.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/security.py; backend/app/repositories/security.py; frontend/src/features/alerts/AlertsPage.jsx; tests/test_m07_security_postgres.py | [TEST-RESULTS](TEST-RESULTS.md) | Software filters/detail/RBAC verified; browser visual acceptance remains separate. |
| [M12-003](../../tickets/M12/M12-003.md) | VERIFIED | NOT RUN | PENDING | frontend/src/features/security/IncidentsPage.jsx; backend/app/api/v1/security.py; tests/test_m07_security_postgres.py | [TEST-RESULTS](TEST-RESULTS.md) | Timeline actor/UTC and exact linked-alert navigation verified; browser review remains separate. |
| [M12-004](../../tickets/M12/M12-004.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/auth.py; backend/app/repositories/auth.py; frontend/src/features/audit/AuditLogsPage.jsx; docs/04-api.md | [TEST-RESULTS](TEST-RESULTS.md) | Actor/action/entity/result and inclusive UTC time filters verified on isolated PostgreSQL. |
| [M12-005](../../tickets/M12/M12-005.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-006](../../tickets/M12/M12-006.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-007](../../tickets/M12/M12-007.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-008](../../tickets/M12/M12-008.md) | IMPLEMENTED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Owner/browser review remains; do not infer acceptance. |
| [M12-009](../../tickets/M12/M12-009.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-010](../../tickets/M12/M12-010.md) | VERIFIED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M12-011](../../tickets/M12/M12-011.md) | IMPLEMENTED | NOT RUN | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md) | Owner/browser review remains; do not infer acceptance. |
| [M12-012](../../tickets/M12/M12-012.md) | BLOCKED | BLOCKED | PENDING | backend/app/api/v1/{security.py,simulations.py,reports.py}; frontend/src/features/{security,reports}/ | [TEST-RESULTS](TEST-RESULTS.md), [BROWSER-UAT](BROWSER-UAT.md) | Browser UAT PARTIAL; all four roles, 390 CSS px, duplicate-submit, disable/enable and all-route keyboard traversal verified. Actual spoken screen-reader evidence remains pending; owner acceptance stays separate. |
| [M13-001](../../tickets/M13/M13-001.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M13-002](../../tickets/M13/M13-002.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M13-003](../../tickets/M13/M13-003.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M13-004](../../tickets/M13/M13-004.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M13-005](../../tickets/M13/M13-005.md) | VERIFIED | BLOCKED | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | See exact prerequisite in [BLOCKERS](BLOCKERS.md) and [OWNER-UAT](OWNER-UAT.md). |
| [M13-006](../../tickets/M13/M13-006.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M13-007](../../tickets/M13/M13-007.md) | BLOCKED | BLOCKED | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | See exact prerequisite in [BLOCKERS](BLOCKERS.md) and [OWNER-UAT](OWNER-UAT.md). |
| [M13-008](../../tickets/M13/M13-008.md) | VERIFIED | NOT RUN | PENDING | backend/tests/; migrations/env.py; docs/reports/m11-m14/ | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M14-001](../../tickets/M14/M14-001.md) | VERIFIED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M14-002](../../tickets/M14/M14-002.md) | VERIFIED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M14-003](../../tickets/M14/M14-003.md) | VERIFIED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M14-004](../../tickets/M14/M14-004.md) | IMPLEMENTED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Owner/browser review remains; do not infer acceptance. |
| [M14-005](../../tickets/M14/M14-005.md) | VERIFIED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Software evidence verified; owner/live gate remains separate. |
| [M14-006](../../tickets/M14/M14-006.md) | VERIFIED | NOT RUN | PENDING | docs/reports/m11-m14/; scripts and operational docs | [TEST-RESULTS](TEST-RESULTS.md) | Packet fields verified; owner decisions remain PENDING. |
| [M14-007](../../tickets/M14/M14-007.md) | VERIFIED | BLOCKED | PENDING | docs/reports/final-integration/; scripts and operational docs | [Final acceptance](../final-integration/FINAL-ACCEPTANCE-REPORT.md) | See exact prerequisite in [live results](../final-integration/LIVE-INTEGRATION-RESULTS.md) and [resume](../final-integration/RESUME.md). |

## Verified execution summary

- Current workspace and refreshed extracted backend candidate each passed 153 tests plus 13 subtests after the M12 API/UI fixes; the only warning was upstream Starlette/httpx TestClient deprecation. Both ran against isolated schemas in `cyberlab_test`.
- Ruff, mypy over 103 app/test/migration files, external-cache compileall and pip check passed. The two typing errors found by expanding mypy coverage were corrected; affected tests passed.
- Earlier workspace frontend passed 50/50 Node tests, whole-source JS/JSX typecheck, lint, and a 1,617-module production build; after the UTC timeline correction the latest workspace passed 51/51 and a 1,618-module build. Extracted candidate r5 passed clean `npm ci` (180 packages), 50/50 tests, typecheck, lint, 1,617-module build and `npm audit` (0 vulnerabilities). The full extracted backend suite passed 153 tests + 13 subtests on `cyberlab_test`, with runtime/migration URLs loaded from ignored local config and constrained to distinct loopback test roles.
- Earlier r4 is stale after the notification ID fix. R5 frontend clean install and R5 frontend/backend suites passed; R6 includes the final fixture cleanup and also passed the full backend suite against loopback `cyberlab_test`. Final report-complete r12 includes the completed evidence and passed manifest/path/hash/exclusion checks, with backend identity to tested r6 and the reviewed frontend delta verified separately.
- The app DB remains at `20261219_02`; 27 preexisting table counts are unchanged. Runtime/migration roles and table-scoped grants remain separated. Test writes stayed in disposable schemas under `cyberlab_test`.
- The M12-008 simulation timeline now formats session/event/link timestamps in explicit UTC, shows manual match method/reason, preserves Unknown, and labels recorded source/target without implying an attack path. Regression tests cover UTC and invalid/unknown timestamps.
- Browser UAT is PARTIAL, not an owner acceptance: Incognito verified Admin/Analyst/Operator/Viewer login and sampled RBAC, role matrix, CSV download, notification empty state, Analyst session persistence, simulation metadata workflow, Admin last-account safeguard, empty-form validation, duplicate-submit, disable/enable and exactly 390 CSS px in a disposable `cyberlab_test` schema. A stale VM route was corrected to `/api/v1/inventory/vms`. Frontend regression after the fix: 51/51 tests, lint/typecheck/build PASS; the latest rerun again passed tests/lint/typecheck. Automated Tab order matched all 282 visible/enabled controls across 16 routes. Actual spoken screen-reader evidence remains NOT RUN; see `BROWSER-UAT.md`.
- PostgreSQL service is Running and binds to loopback. After a safe restart of the exact tracked local services (read-only queue count showed no queued/running VM jobs), Health/OpenAPI/UI returned successfully; the running API now exposes the exact incident filter implemented in source. VMware and VirtualBox read-only inventory each returned zero running VMs; Wazuh Windows service count is zero.

## Remaining prerequisites

Remaining BLOCKED rows require actual guest access/Wazuh provenance, owner-operated browser/screen-reader review or owner acceptance. `NOT RUN` is reserved for checks that truly were not executed; no code acceptance assertion remains NOT RUN. Fixture latency does not satisfy live alert timing. See [BLOCKERS](BLOCKERS.md), [OWNER-UAT](OWNER-UAT.md), and [OWNER-APPROVAL](OWNER-APPROVAL.md).

M03–M06 remain accepted. M07–M10 and M11–M14 remain unaccepted. No M15 work started.

## Live integration checkpoint — 2026-12-22 17:05 UTC

- Production `cyberlab.public` is verified at `20261221_03`; no DB write or migration occurred. Current UAT `5175/8012` is HTTP 200 and production `5173/8000` is not listening. Production Collector remains disabled.
- Wazuh Manager 4.14.11-1 and gateway are active on Ubuntu 24.04.5. Host-only 1514/1515 pass, guest-NAT probes fail, and NAT egress remains. Guest has about 3.1 GiB available and 46.5 GB free on `/var/ossec`; host RAM available is 3.28 GiB.
- Windows Agent route issue is fixed and targeted checks pass; MSI was not invoked by the failed attempt and WazuhSvc remains absent. Owner rerun from elevated PowerShell is still required.
- Notification keyboard/focus UAT PASS. Actual Narrator speech remains NOT RUN because system-audio capture is unavailable to this model session. Production event and VM lifecycle were not performed.
- Branch/head unchanged; 54 candidate paths, zero staged. No publication or owner acceptance is claimed.

## Live integration checkpoint — 2026-12-22 17:16 UTC

- **PASS — isolated UAT:** read-only role-separated checks confirm `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, loopback binding and non-superuser runtime. Runtime denial on Alembic metadata is expected least privilege. Current-source Dashboard rendered with no browser console errors/warnings; no UI data changed.
- **PASS — Agent prerequisites:** staged public CA matches pin and CA constraints; 4.14.11-1 MSI Authenticode/SHA-512 pass. `WazuhSvc` and install directory remain absent. Elevated install command in `OWNER-UAT.md` will reuse the staged public CA.
- Windows Agent install/heartbeat still needs owner Administrator execution. Production ingest, Narrator speech, a named real VM lifecycle action and owner acceptance remain open.

## Windows Agent recovery — 2026-12-22 17:30 UTC

- The owner ran the approved MSI. The MSI log confirms Wazuh Agent 4.14.11 installation success (exit 0). Post-install script failed on an invalid assumption about separate daemon executables; Windows package inventory confirms only the `wazuh-agent.exe` service binary.
- Read-only state: `WazuhSvc` is Stopped; `client.keys` is empty. No service heartbeat or FIM event is claimed. Direct reading of protected `ossec.conf` was denied to the non-elevated assistant process.
- Updated guarded recovery reuses the verified install and refuses config drift or an enrolled client. Targeted regression and PowerShell parsing pass. Elevated recovery run remains necessary to verify the config baseline, apply the narrow scope, start the service and confirm heartbeat.


## Runtime and source evidence refresh — 2026-12-22 17:47 UTC

Current-source UAT remains available only on loopback `5175/8012`: UI and `/api/v1/health` return 200, OpenAPI has 78 paths. A fresh read-only transaction confirms `cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a` at revision `20261221_03` with distinct non-superuser runtime/migration roles. The runtime is correctly denied access to `alembic_version`. The schema contains historical alert records and an old healthy checkpoint, but current SFTP reports an empty alert directory; this is not fresh event evidence. Production services remain stopped because `.env` enables job and metrics workers. Windows Agent recovery, fresh production event, approved live VM action, Narrator speech and owner acceptance remain open.

## Continuation checkpoint — 2026-12-23 05:42 UTC

- Guarded no-action preflight rechecked the exact approved `dedicated Wazuh VM` VM and sampled 6.43/6.43/6.45 GiB host-available RAM. The helper made no change; VMAuthdService is Stopped and VMware reports zero running guests. VM startup still requires elevated Windows execution.
- Current isolated UAT health on loopback port 8012 returned HTTP 200; ports 8000 and 8011 are not listening. This does not establish production service parity or repeat the database target guard.
- Wazuh parser regression: 30 passed. Targeted frontend API/route regression: 13 passed. No live Agent start, config edit, production write, FIM event, VM lifecycle operation or Git action occurred.
- Owner ACL output confirms SYSTEM and BUILTIN\Administrators Full Control on the Agent config. ACL is not the remaining explanation for `(1226)`; live XML hash/parse and filtered Agent logs still require the elevated read-only diagnostic. Agent heartbeat, genuine production ingestion, live lifecycle, spoken Narrator and final owner acceptance remain open.

## UAT target correction and lock-screen gate — 2026-12-23 06:05 UTC

- Read-only inspection found the prior `8012` API process used `cyberlab_test/public` rather than the named disposable schema. Its task-owned UAT listeners `8012/5175` were stopped after confirming their project command identities; both ports now refuse connections.
- New loopback UAT API/UI `8013/5176` have an explicit `PGOPTIONS` search path to `m12_test_164f760d21a644baa506437ee4b6ab8a` at revision `20261221_03`. The live backend environment confirms test DB target, schema selection and disabled job/Collector/metrics workers. HTTP UI/proxy health return 200; OpenAPI exposes 78 paths.
- Computer Use found Windows locked at the owner PIN screen. No input was sent. Interactive acceptance remains blocked until unlock; no login or DB/application write occurred.

## Production Wazuh event attempt — 2026-12-23 17:33 UTC

- **PASS:** owner-authorized guarded helper enabled the production read-only Collector; backend health and the healthy PostgreSQL checkpoint pass. The DB remains on revision `20261221_03`; no migration ran.
- **PASS:** one global level-5 auto-incident policy was created, audited, then disabled. One benign FIM marker was created and retained. Windows Agent service/enrollment/FIM config and required standalone Manager daemons were verified by owner-run diagnostics.
- **FAIL:** the genuine marker did not produce a Manager `alerts.json` source record after about eight minutes; production alert, incident and notification counts remain zero.
- **NOT RUN:** downstream dashboard/notification/incident/CSV acceptance, Narrator listening, and a real app-mediated VM lifecycle action. No synthetic event or Git publication occurred.

## Incremental checkpoint — 2027-01-02 02:48 UTC

- **Software PASS:** Alert detail now offers direct incident creation only with `incidents:manage`; the validated existing alert ID is submitted to the current PostgreSQL API contract and saved with the incident/audit transaction. No schema or production data change.
- **Tests PASS:** targeted PostgreSQL M07 workflow 1/1 on `cyberlab_test`; frontend suite 67/67; ESLint, strict typecheck, and Vite production build (1,622 modules) pass. Local Vite serves the changed component.
- **Git:** `feature/final-live-integration` at `56b063f75194d868156297b5440a25d524e65965`, pushed and equal to origin feature; no merge to main.
- **Browser PASS:** Admin used the current-source isolated UAT, created Incident #2 from Alert #2408, saw the exact association and the `security.incident.create` audit. Read-only database verification confirmed `cyberlab_test` and one audit. No production DB write.
- **Still open:** Viewer/role browser gate for this new action, exact Narrator speech, safe Kali-to-target shared isolated network and genuine target event, and owner acceptance. M03–M06 remain ACCEPTED; M07–M14 remain pending acceptance; M15 is not started.

## Production event-chain checkpoint — 2027-01-02 21:36 +07

- **PASS:** owner restored the approved SFTP read-only mount; guarded cursor rebaseline skipped prior history and preserved existing alert/quarantine rows. Production Collector is enabled and the Dashboard reports a healthy source.
- **PASS:** one approved genuine FIM marker became Alert 9095 (Agent `cyberlab-windows-host`, rule 554, level 5); auto-incident #3, unread Admin notification and successful audit are linked to it.
- **PASS:** production Dashboard, Alert details, Incident detail, notification center and filtered alerts/incident CSV were inspected. Alert CSV contains 9095 (43 rows, no `raw_json`); Incident CSV contains #3. Policy is disabled again.
- **Open:** safe Kali-to-target network isolation and target-side live Simulation evidence, exact Narrator spoken strings, and owner acceptance. No migration or Wazuh upgrade. M03–M06 accepted; M07–M14 not accepted; M15 unopened. See `E-PROD-FIM-CHAIN-2027-01-02.md`.
