# Completion gates

| Gate | Software requirement | Separate live requirement | Owner |
|---|---|---|---|
| Entrance | Read M03–M06 acceptance and latest enhancement results; relevant baseline tests; fix critical prior defects affecting this work | Existing database revision and local health read-only; unresolved previous owner tests recorded | M03 accepted 2026-12-17; M04–M06 accepted 2026-12-18 |
| M07 | Source config/transport and safe provisioning plan tested; release-dependent deployment feasibility documented | Exact supported maintained manager runs, storage/headroom adequate, authenticated read-only source works | Explicit deployment approval and review |
| M08 | Agent model/source sync/mapping/RBAC tests; safe lab procedure | Approved isolated connectivity, actual agent confirmed, actual alert with evidence; original Kali scenario separately pending if only FIM demonstrated | Explicit action/target permission |
| M09 | T13–T15, dedup/checkpoint/rotation/crash/permissions; isolated PostgreSQL and alerts API | Actual approved alert source read and ingested once into authorized DB, source identity and timestamps; restart proof | Migration and ingestion permission |
| M10 | T16/T19, policy/incident/history + transaction/RBAC tests; regression; durable notification intent contract | If approved, one genuine alert→policy→incident→analyst workflow and audit; no M11 delivery claim | Manual UAT and final decision |

Use statuses: TODO, IN_PROGRESS, IMPLEMENTED, VERIFIED, BLOCKED, DEFERRED; live NOT RUN/PASS/FAIL/BLOCKED/NA; owner PENDING/ACCEPTED/REJECTED. An isolated contract can support downstream software development even if live gate pending. If essential prior software contract fails, block dependent work, take next independent task. Mark P1 minimal UI DEFERRED only with equivalent owner API verification and justification; do not claim 100% ticket completion if deferred. No automatic owner acceptance. Do not hide live requirements just because time is short.

## Deadline focus
1. First 45–75 minutes: preflight/compatibility/disk/network + one consolidated approval request if necessary; get source fixture contract.
2. Next 60–90 minutes: agent persistence, status and authorized real proof if prerequisites ready.
3. Next 120 minutes: transactional collector, parser, reset/rotation, API.
4. Next 90–120 minutes: incidents/policies and durable intent, focused workflow.
5. Final 45–60 minutes: full tests, independent evidence review, handover.
Time estimates only; adjust to time remaining and hardware. If live infrastructure needs additional OS/provisioning or approvals, do not sacrifice safety or report it complete.
