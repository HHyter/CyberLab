# M11–M14 backlog — Autonomous V3
37 tickets reconciled against implementation and execution evidence as of 2026-12-19. Software, live and owner states are independent; see each linked ticket and `docs/reports/m11-m14/TEST-RESULTS.md` for evidence. No owner acceptance is inferred.

| ID | Title | Priority | Dependencies | Gate | Software | Live | Owner |
|---|---|---|---|---|---|---|---|
| [M11-001](../M11/M11-001.md) | Notification boundary and checkpoint reconciliation | P0 | M10-007 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-002](../M11/M11-002.md) | Notification and preferences persistence | P0 | M11-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-003](../M11/M11-003.md) | Own notification query and unread count | P0 | M11-002 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-004](../M11/M11-004.md) | Read actions and preference API | P0 | M11-003 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-005](../M11/M11-005.md) | Authenticated WebSocket entry and connection lifecycle | P0 | M11-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-006](../M11/M11-006.md) | Post-commit dispatch and reconnect durability | P0 | M11-002, M11-005 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-007](../M11/M11-007.md) | Frontend WebSocket and reconciliation | P0 | M11-003, M11-004, M11-006 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-008](../M11/M11-008.md) | Notification center and accessible toast UX | P0 | M11-004, M11-007 | Isolated software | IMPLEMENTED | BLOCKED | PENDING |
| [M11-009](../M11/M11-009.md) | Isolated notification E2E and migration regression | P0 | M11-006, M11-007, M11-008 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M11-010](../M11/M11-010.md) | Live notification evidence and M11 exit gate | P0 | M11-009, M09-011, M10-009 | Live only; prepare checklist while blocked | BLOCKED | BLOCKED | PENDING |
| [M12-001](../M12/M12-001.md) | UI inventory and integration plan | P0 | M11-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-002](../M12/M12-002.md) | Agent and alert pages integration | P0 | M12-001, M09-008, M09-010 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-003](../M12/M12-003.md) | Incident workflow UI completion | P0 | M12-001, M10-003, M10-004, M10-008 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-004](../M12/M12-004.md) | Policy and audit UI integration | P0 | M12-001, M10-005 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-005](../M12/M12-005.md) | Simulation schema and scenario catalog | P0 | M12-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-006](../M12/M12-006.md) | Simulation session lifecycle and API | P0 | M12-005 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-007](../M12/M12-007.md) | Evidence-based simulation correlation | P0 | M12-006, M09-008 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-008](../M12/M12-008.md) | Simulation result and evidence timeline UI | P0 | M12-006, M12-007 | Isolated software | IMPLEMENTED | NOT RUN | PENDING |
| [M12-009](../M12/M12-009.md) | Dashboard and resource/security metrics | P0 | M12-001, M12-002, M12-003 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-010](../M12/M12-010.md) | Filtered CSV export service | P0 | M12-001, M12-002, M12-003 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M12-011](../M12/M12-011.md) | Reports download and integrated navigation | P0 | M12-010, M12-004 | Isolated software | IMPLEMENTED | NOT RUN | PENDING |
| [M12-012](../M12/M12-012.md) | UI integration and accessibility gate | P0 | M12-002, M12-003, M12-004, M12-008, M12-009, M12-011, M11-008 | Isolated software | BLOCKED | BLOCKED | PENDING |
| [M13-001](../M13/M13-001.md) | Acceptance traceability and defect triage | P0 | M11-009, M12-012 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M13-002](../M13/M13-002.md) | Clean full-stack regression and repair | P0 | M13-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M13-003](../M13/M13-003.md) | Migration and recovery rehearsal | P0 | M13-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M13-004](../M13/M13-004.md) | Security and data integrity regression | P0 | M13-001, M13-002 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M13-005](../M13/M13-005.md) | Resource and performance measurement | P0 | M13-002 | Isolated software | VERIFIED | BLOCKED | PENDING |
| [M13-006](../M13/M13-006.md) | Unified live gate and owner approval runbook | P0 | M13-001, M13-003 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M13-007](../M13/M13-007.md) | Authorized live vertical slice and evidence | P0 | M13-006, M07-007, M08-006, M09-011, M10-009, M11-010 | Live only; preparation permitted | BLOCKED | BLOCKED | PENDING |
| [M13-008](../M13/M13-008.md) | Regression exit review and handover | P0 | M13-002, M13-003, M13-004, M13-005, M13-006 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-001](../M14/M14-001.md) | Operational README and configuration guide | P0 | M13-008 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-002](../M14/M14-002.md) | Backup, restore and rollback runbook | P0 | M13-003, M13-006 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-003](../M14/M14-003.md) | Release packaging and integrity manifest | P0 | M13-008, M14-001 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-004](../M14/M14-004.md) | Internship report and demo script | P0 | M13-008, M14-001 | Isolated software | IMPLEMENTED | NOT RUN | PENDING |
| [M14-005](../M14/M14-005.md) | Production synchronization and acceptance plan | P0 | M14-002, M14-003, M13-006 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-006](../M14/M14-006.md) | Final release candidate review and sign-off packet | P0 | M14-001, M14-002, M14-003, M14-004, M14-005 | Isolated software | VERIFIED | NOT RUN | PENDING |
| [M14-007](../M14/M14-007.md) | Live delivery, verification and project closure | P0 | M14-006, M13-007, M11-010 | Live/owner only; finalization blocked until approved | VERIFIED | BLOCKED | PENDING |
