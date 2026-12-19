# Milestone gates
| Gate | Isolated software exit | Live/owner exit |
|---|---|---|
| Entry | Review branch, baseline and exact diff; preserve prior evidence; request checkpoint approval | No unapproved Git action |
| M11 | M11-001–009 verified or exact blockers; durable notification, ownership/WS/reconnect | M11-010 genuine notification, owner-approved recipient and approved live alert/workflow |
| M12 | M12-001–012 UI, simulation metadata/correlation, metrics and CSV verified | Real pages/data/write UAT only after inherited approvals |
| M13 | M13-001–006/008 regression, security, performance, migration rehearsal, runbook | M13-007 genuine live slice and scoped approval/owner review |
| M14 | M14-001–006 candidate, README, backup rehearsal, report/demo, deployment/decision packet | M14-007 approved synchronization and final acceptance |
Owner acceptance cannot be inferred; explicitly preserve M07–M10 blocks until exact actions are performed. Any unverified mandatory gate prevents declaring complete live release. Independent software can be verified even when live exit pending.
