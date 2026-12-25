# Backlog

| Ticket | Title | Dependencies | Status |
|---|---|---|---|
| [M04-001](M04/M04-001.md) | Adapter contract | M03 | VERIFIED |
| [M04-002](M04/M04-002.md) | Secure command runner | M04-001 | VERIFIED |
| [M04-003](M04/M04-003.md) | Provider detection | M04-002 | VERIFIED |
| [M04-004](M04/M04-004.md) | VMware adapter | M04-001,M04-002,M04-003 | VERIFIED |
| [M04-005](M04/M04-005.md) | VirtualBox adapter | M04-001,M04-002,M04-003 | VERIFIED |
| [M04-006](M04/M04-006.md) | State normalization | M04-004,M04-005 | VERIFIED |
| [M04-007](M04/M04-007.md) | Discovery service | M04-003,M04-004,M04-005,M04-006 | VERIFIED |
| [M04-008](M04/M04-008.md) | Lifecycle service | M04-004,M04-005,M04-006 | VERIFIED |
| [M04-009](M04/M04-009.md) | Audit and errors | M04-007,M04-008 | VERIFIED |
| [M04-010](M04/M04-010.md) | Integration and gate | M04-001..009 | VERIFIED |
| [M05-001](M05/M05-001.md) | Persistence models | M04 gate | VERIFIED |
| [M05-002](M05/M05-002.md) | Migration and grants | M05-001 | VERIFIED |
| [M05-003](M05/M05-003.md) | Inventory synchronization | M05-002,M04-007 | VERIFIED |
| [M05-004](M05/M05-004.md) | VM API | M05-003 | VERIFIED |
| [M05-005](M05/M05-005.md) | Asset API | M05-002 | VERIFIED |
| [M05-006](M05/M05-006.md) | Persistent job engine | M05-002 | VERIFIED |
| [M05-007](M05/M05-007.md) | VM action jobs | M05-006,M04-008 | VERIFIED |
| [M05-008](M05/M05-008.md) | State reconciliation | M05-003,M05-007 | VERIFIED |
| [M05-009](M05/M05-009.md) | VM asset mapping | M05-004,M05-005 | VERIFIED |
| [M05-010](M05/M05-010.md) | RBAC and audit | M05-004..009 | VERIFIED |
| [M05-011](M05/M05-011.md) | Concurrency and recovery | M05-006,M05-007,M05-008 | VERIFIED |
| [M05-012](M05/M05-012.md) | Integration and gate | M05-001..011 | VERIFIED |
| [M06-001](M06/M06-001.md) | Frontend foundation | M05 gate | VERIFIED |
| [M06-002](M06/M06-002.md) | Layout and navigation | M06-001 | VERIFIED |
| [M06-003](M06/M06-003.md) | Typed API client | M06-001 | VERIFIED |
| [M06-004](M06/M06-004.md) | Authentication session | M06-003,M03 | VERIFIED |
| [M06-005](M06/M06-005.md) | RBAC routes | M06-004 | VERIFIED |
| [M06-006](M06/M06-006.md) | Dashboard | M06-002,M06-003,M06-005 | VERIFIED |
| [M06-007](M06/M06-007.md) | VM UI | M06-003,M06-005,M05-007 | VERIFIED |
| [M06-008](M06/M06-008.md) | Asset UI | M06-003,M06-005,M05-005 | VERIFIED |
| [M06-009](M06/M06-009.md) | Jobs and audit UI | M06-003,M06-005,M05-010 | VERIFIED |
| [M06-010](M06/M06-010.md) | Frontend integration gate | M06-001..009 | VERIFIED |

## Regression follow-up

| Bug | Title | Status |
|---|---|---|
| [BUG-M04-002](bugs/BUG-M04-002.md) | VMware state detection blocks lifecycle actions | FIXED — M04 subsequently accepted by owner |
| [BUG-M12-001](bugs/BUG-M12-001.md) | Notification WebSocket retained PostgreSQL read transaction | FIXED — PostgreSQL regression and isolated UAT verified |

## Supplemental M04–M06 enhancements

| Ticket | Title | Dependencies | Status |
|---|---|---|---|
| [ENH-M05-M06-001](enhancements/ENH-M05-M06-001.md) | Improve VM and Asset Management Integration | M05-005, M05-009, M05-012, M06-007, M06-008 | IMPLEMENTED — migration `20261218_01` applied and verified after owner approval |
| [ENH-M04-M06-002](enhancements/ENH-M04-M06-002.md) | System-wide Integration, Data Consistency and UX Review | M04–M06 software gates | IMPLEMENTED — safe software evidence complete; M04–M06 accepted by owner |

`VERIFIED` describes the software gate only where noted in the ticket/report; it does not imply human acceptance.

The supplemental enhancements do not reopen accepted M03. Migration `20261218_01` was separately approved and applied to the existing `cyberlab` database; see its ticket and the M05 acceptance report for evidence. See each ticket for remaining NOT RUN boundaries and procedures.

**Current execution evidence (2026-12-18):** The project owner accepted M04–M06; the 32 original tickets remain VERIFIED (ticket status is separate from milestone acceptance), 0 FAIL. The two supplemental enhancements are IMPLEMENTED. Across the 165 original verification-matrix rows: 163 PASS, 0 FAIL, 0 BLOCKED, 2 NOT RUN; supplemental verification is tracked separately. Backend full suite: 100 passed/13 subtests; focused migration and PostgreSQL regressions after final code: 33 passed. Frontend 26 passed; Ruff/Mypy/compileall, full-source lint/typecheck/build pass. The separately approved `20261218_01` migration is applied to `cyberlab`; repeat-upgrade, head, row-count and runtime privilege verification passed. Spoken screen-reader audio, real VM lifecycle and production SQLite import remain NOT RUN for documented capability/approval reasons. M07 remains stopped.
