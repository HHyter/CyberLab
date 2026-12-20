# M07–M10 backlog — V3 Rapid Delivery

35 proposed tickets. Reconcile with actual IDs and approved repository scope. Software, live and owner statuses are separate.

| ID | Title | Priority | Dependencies | Software | Live | Owner |
|---|---|---|---|---|---|---|
| [M07-001](../M07/M07-001.md) | Baseline and roadmap reconciliation | P0 | START | VERIFIED | PASS | PENDING |
| [M07-002](../M07/M07-002.md) | Capacity and topology feasibility | P0 | M07-001 | BLOCKED | BLOCKED | PENDING |
| [M07-003](../M07/M07-003.md) | Version and deployment decision | P0 | M07-002 | BLOCKED | BLOCKED | PENDING |
| [M07-004](../M07/M07-004.md) | Connection settings and secrets | P0 | M07-003 | VERIFIED | NA | PENDING |
| [M07-005](../M07/M07-005.md) | Secure live source access and health | P0 | M07-004 | VERIFIED | BLOCKED | PENDING |
| [M07-006](../M07/M07-006.md) | Manager provisioning runbook and approval bundle | P0 | M07-003,M07-005 | BLOCKED | BLOCKED | PENDING |
| [M07-007](../M07/M07-007.md) | Manager live verification and milestone gate | P0 | M07-006 | BLOCKED | BLOCKED | PENDING |
| [M08-001](../M08/M08-001.md) | Authorized lab and network safety plan | P0 | M07-002,M07-003 | BLOCKED | BLOCKED | PENDING |
| [M08-002](../M08/M08-002.md) | Agent installation and enrollment plan | P0 | M07-006,M08-001 | BLOCKED | BLOCKED | PENDING |
| [M08-003](../M08/M08-003.md) | Agent inventory persistence and migration | P0 | M07-004 | VERIFIED | NA | PENDING |
| [M08-004](../M08/M08-004.md) | Agent status synchronization | P0 | M08-003,M07-005 | VERIFIED | BLOCKED | PENDING |
| [M08-005](../M08/M08-005.md) | Agent API and asset mapping | P0 | M08-003,M08-004 | VERIFIED | BLOCKED | PENDING |
| [M08-006](../M08/M08-006.md) | Benign real alert proof and timestamp evidence | P0 | M07-007,M08-001,M08-002 | BLOCKED | BLOCKED | PENDING |
| [M08-007](../M08/M08-007.md) | Minimal agent status UI and milestone gate | P1 | M08-005,M08-006 | IMPLEMENTED | BLOCKED | PENDING |
| [M09-001](../M09/M09-001.md) | Collector data model and additive migration | P0 | M08-003,M07-004 | VERIFIED | NA | PENDING |
| [M09-002](../M09/M09-002.md) | Versioned alert reader abstraction | P0 | M09-001,M07-005 | VERIFIED | BLOCKED | PENDING |
| [M09-003](../M09/M09-003.md) | Streaming parser and malformed input handling | P0 | M09-002 | VERIFIED | NA | PENDING |
| [M09-004](../M09/M09-004.md) | Alert normalization and provenance | P0 | M09-003 | VERIFIED | NA | PENDING |
| [M09-005](../M09/M09-005.md) | Durable deduplication and idempotency | P0 | M09-001,M09-004 | VERIFIED | NA | PENDING |
| [M09-006](../M09/M09-006.md) | Checkpoint transaction and rotation recovery | P0 | M09-002,M09-003,M09-005 | VERIFIED | NA | PENDING |
| [M09-007](../M09/M09-007.md) | Bounded worker scheduling and health | P0 | M09-006 | VERIFIED | NA | PENDING |
| [M09-008](../M09/M09-008.md) | Alerts REST API and triage | P0 | M09-004,M09-005,M08-005 | VERIFIED | BLOCKED | PENDING |
| [M09-009](../M09/M09-009.md) | Collector transaction extension for policy and notifications | P0 | M09-005,M09-006,M09-008 | VERIFIED | BLOCKED | PENDING |
| [M09-010](../M09/M09-010.md) | Minimal Security Alerts view and source health | P1 | M09-007,M09-008 | VERIFIED | BLOCKED | PENDING |
| [M09-011](../M09/M09-011.md) | Collector integration and milestone gate | P0 | M09-007,M09-008,M09-009,M09-010,M08-006 | BLOCKED | BLOCKED | PENDING |
| [M10-001](../M10/M10-001.md) | Incident and policy domain schema | P0 | M09-001,M09-009 | VERIFIED | NA | PENDING |
| [M10-002](../M10/M10-002.md) | Incident state machine and history | P0 | M10-001 | VERIFIED | NA | PENDING |
| [M10-003](../M10/M10-003.md) | Incident CRUD and assignment | P0 | M10-002 | VERIFIED | BLOCKED | PENDING |
| [M10-004](../M10/M10-004.md) | Alert association and analyst comments | P0 | M10-003,M09-008 | VERIFIED | NA | PENDING |
| [M10-005](../M10/M10-005.md) | Policy CRUD and validation | P0 | M10-001,M09-004 | VERIFIED | NA | PENDING |
| [M10-006](../M10/M10-006.md) | Automatic incident evaluation and idempotent effects | P0 | M10-002,M10-004,M10-005,M09-009 | VERIFIED | BLOCKED | PENDING |
| [M10-007](../M10/M10-007.md) | Durable incident-related notification contract | P0 | M10-006 | IMPLEMENTED | BLOCKED | PENDING |
| [M10-008](../M10/M10-008.md) | Minimal incident and policy operator workflow | P1 | M10-003,M10-004,M10-005,M10-006 | IMPLEMENTED | BLOCKED | PENDING |
| [M10-009](../M10/M10-009.md) | Integrated security workflow, regression and performance | P0 | M10-006,M10-007,M10-008,M09-011 | BLOCKED | BLOCKED | PENDING |
| [M10-010](../M10/M10-010.md) | Final acceptance and handover | P0 | M10-009 | BLOCKED | BLOCKED | PENDING |

`Software` reflects the ticket's verified implementation gate; `Live` describes real-source, real-database, or owner-facing checks and is never inferred from fixtures. `Owner` remains PENDING until explicit acceptance. `NA` means the ticket has no separate live action. Full evidence and exact blockers are in `docs/reports/m07-m10/`.
