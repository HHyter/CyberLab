# M12 — System integration acceptance record

**Overall:** API/backend software slice verified; several integrated pages need browser acceptance. **Owner:** PENDING. M12 is not owner-accepted.

| Requirement | Test case | Expected | Actual / evidence | Status |
|---|---|---|---|---|
| M12-001 | M12-001-T01..T03 | Reuse canonical clients/routes/permissions and map actual UI coverage | `M12-UI-COVERAGE.md` maps eight routes to APIs/roles/tests; navigation/client path checks pass | PASS |
| M12-002 | M12-002-T01..T03 | Agent/alert filters, safe detail, source provenance, triage RBAC | PostgreSQL tests verify filters, detail allowlist/404, viewer 403 and raw JSON/digest exclusion; frontend dialog/query contract checks pass. Browser visual review remains separate. | PASS — SOFTWARE |
| M12-003 | M12-003-T01..T03 | Incident workflow, validation, viewer boundary and audit | PostgreSQL tests cover transitions, comments, links, assignment, actor/timezone and exact linked-alert filtering; frontend source checks cover navigation and guarded updates. Browser review remains separate. | PASS — SOFTWARE |
| M12-004 | M12-004-T01..T03 | Policy/audit APIs, permission and threshold behavior | Added actor and inclusive UTC range filters without migration; isolated PostgreSQL tests verify matching records and invalid actor/naive/reversed time rejection. Frontend submits times as UTC. | PASS — SOFTWARE |
| M12-005 | M12-005-T01..T03 | Additive scenario catalog with constraints and no executor | Revisions `20261219_01/02` pass fresh/upgrade tests; API validates disabled scenarios; no shell/VM executor exists | PASS |
| M12-006 | M12-006-T01..T03 | Session lifecycle/concurrency and metadata-only behavior | Concurrent active-target exclusion, invalid transitions, RBAC and no VM-job execution covered in PostgreSQL tests | PASS |
| M12-007 | M12-007-T01..T03 | Correlate only validated evidence; require manual reason if ambiguous | Unrelated/ambiguous cases, duplicate association and permission/reason checks pass; raw evidence remains unchanged | PASS |
| M12-008 | M12-008-T01..T03 | Simulation/evidence UI accurately shows unknowns; no execution | API/UI now show recorded source/target separately, UTC session and alert times, match method/reason, and preserve unknown values. No VM/exploit action. Frontend regression passes; fixture-browser workflow remains unexercised | IMPLEMENTED; T01 BLOCKED |
| M12-009 | M12-009-T01..T03 | Truthful dashboard/metrics, bounded series and measured response | Existing PostgreSQL dashboard tests plus 30-request alert API measurement (p50 11.33 ms, p95 12.00 ms, max 83.23 ms); frontend cancellation tests pass | PASS |
| M12-010 | M12-010-T01..T03 | Filtered, role-scoped, bounded formula-safe CSV | API integration covers assets/alerts/incidents, denial, cap, Unicode/quotes/multiline and formula prefixes; sanitized audit verified | PASS |
| M12-011 | M12-011-T01..T03 | Download and integrated keyboard navigation | Role-scoped filters, cookie-authenticated download, fixed filename, safe query values, timeout/abort and 401 session handling are implemented and source-regression checked. Actual browser file save/navigation/keyboard remain untested | IMPLEMENTED; T01/T03 BLOCKED |
| M12-012 | M12-012-T01..T03 | Browser role matrix, responsive/accessibility and no unintended writes | Backend/frontend regressions pass. Chrome/Node were available, but the execution platform rejected the isolated headless CDP launch before process creation; no browser test ran. Owner manual acceptance remains outstanding | BLOCKED |

## Test evidence

- Latest workspace `backend\.venv\Scripts\python.exe -m pytest -q` — 153 passed plus 13 subtests; one dependency deprecation warning; exit 0.
- Latest workspace frontend after the M12-008 UTC/match-method correction: 51/51 `npm test`, full typecheck, lint, and production build (1,618 modules) PASS. Earlier clean extracted r5 `npm ci` and frontend suite passed 50/50 with a 1,617-module build. The M12-012 authenticated visual, keyboard and screen-reader gates remain separate.
- `npm audit --prefix frontend --no-fund` — 0 vulnerabilities (dependency lock unchanged).
- `backend/tests/test_m07_security_postgres.py::test_report_exports_are_filtered_bounded_role_scoped_and_formula_safe` — pass under `cyberlab_test`; no export/audit row was created in `cyberlab`.

## Remaining procedure

Use `OWNER-UAT.md` to sign in as separate approved roles on the running local app. Test route visibility, CSV save/cancel, focus order, keyboard-only operation, accessible names, dialog focus/cancel, responsive widths and screen-reader announcements. Use a disposable UI test schema/account for write workflows; do not create synthetic live alerts or incidents.
