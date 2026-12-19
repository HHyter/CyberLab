# Chỉ mục bằng chứng M07–M10

| ID | Phạm vi | Bằng chứng |
|---|---|---|
| EV-01 | Root cause, scope, dependencies, owner approvals | `docs/tickets/goals/GOAL-M07-M10.md`, `docs/tickets/m07-m10/README.md`, `AUTONOMOUS-V3.md`, `DEPENDENCIES.md`, `OWNER-APPROVAL.md` |
| EV-02 | 35 ticket definitions and status/assertion tables | `docs/tickets/M07/`, `M08/`, `M09/`, `M10/` and `docs/tickets/m07-m10/BACKLOG.md` |
| EV-03 | Final automated commands/counts, local host, DB and Git checks | `docs/reports/m07-m10/TEST-RESULTS.md` |
| EV-04 | M07 host/resource/version compatibility evidence | `docs/reports/m07-m10/M07-PROVISIONING-GATE.md`, `M07-ACCEPTANCE.md` |
| EV-05 | Agent and lab gates | `M08-ACCEPTANCE.md`, `OWNER-APPROVAL.md`, `OWNER-UAT.md` |
| EV-06 | Collector, source reader and alert regressions | `M09-ACCEPTANCE.md`, `backend/tests/test_wazuh_parser.py`, `backend/tests/test_m07_security_postgres.py` |
| EV-07 | Incident/policy RBAC, workflow and notification intent | `M10-ACCEPTANCE.md`, `backend/tests/test_m07_security_postgres.py`, `frontend/src/features/security/` |
| EV-08 | Recovery history | `RECOVERY-LOG.md` |
| EV-09 | Exact blockers and required remaining human procedures | `BLOCKERS.md`, `OWNER-UAT.md`, `OWNER-APPROVAL.md` |
| EV-10 | Ticket-level PASS/BLOCKED counts and milestone summaries | `PROGRESS.md`, `TEST-RESULTS.md`, `OVERNIGHT-HANDOVER.md` |

Sensitive credentials, raw alerts, full database URLs, private VM inventory and database dumps are intentionally not attached to this index.
