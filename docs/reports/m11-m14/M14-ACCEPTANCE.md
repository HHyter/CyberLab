# M14 — Release, documentation and handover acceptance record

**Overall:** software packaging and operational documentation are prepared and verified. **Owner:** PENDING. **M14 is not accepted or deployed.**

| Ticket | Software | Live | Owner | Evidence | Remaining gate |
|---|---|---|---|---|---|
| M14-001 | VERIFIED | NOT RUN | PENDING | Operational README, environment guide and loopback URL checks; see `TEST-RESULTS.md` | Owner walkthrough remains pending. |
| M14-002 | VERIFIED | NOT RUN | PENDING | Backup/restore runbook plus disposable PostgreSQL dump/restore/API-read test in `test_m14_backup_restore.py` | Any future live restore or rollback requires a separately scoped target and backup. |
| M14-003 | VERIFIED | NOT RUN | PENDING | Candidate r5 clean frontend install/tests/build/audit passed; candidate r6 full backend regression passed on `cyberlab_test`; report-complete r12 includes final results and passed manifest/path/hash/exclusion checks; backend matches tested r6 and frontend UTC changes passed current regression checks. | Candidate remains local only; no publication or deployment occurred. Final artifact path and SHA-256 sidecar are in `HANDOVER.md`. |
| M14-004 | IMPLEMENTED | NOT RUN | PENDING | Vietnamese demo script and factual handover/report references | Owner presentation and explanation are not performed. |
| M14-005 | VERIFIED | NOT RUN | PENDING | Production synchronization, preconditions, exact targets, responsibilities and rollback steps in `OWNER-UAT.md` / `OWNER-APPROVAL.md` | No production sync, VM operation or Wazuh deployment occurred. |
| M14-006 | VERIFIED | NOT RUN | PENDING | Candidate identity, reconciled status counts, and O-01..O-09 request dates with explicit pending/resolved decision-date states; see `TEST-RESULTS.md` | Owner decisions/signature remain pending; no approval is implied. |
| M14-007 | VERIFIED | BLOCKED | PENDING | Four final-integration reports complete; see `docs/reports/final-integration/` | Requires source/runtime synchronization, live gates, owner acceptance, and separately reviewed Git publication. |

## Gate recommendation

- **Software package:** verified for local review on the current branch.
- **Live delivery:** BLOCKED; no Wazuh source or guest facts, no owner browser/accessibility review, and no live security event were produced.
- **Owner acceptance:** PENDING. Do not mark M07–M14 accepted, publish a release, merge `main`, create a tag, or begin M15 based on this report.

The local M14 package is an inspection candidate, not a release published to GitHub. The archive excludes ignored credentials, databases/dumps, logs, VM files and generated `node_modules`/build outputs. See the hash sidecar and checksum manifest named in `HANDOVER.md`.
