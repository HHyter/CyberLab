# Dependency map

M03 gate → M04 → M04 gate → M05 → M05 gate → M06 → M06 gate → final regression.

Ranges such as M04-001..009 mean every ticket in that range.

- M04-001: M03
- M04-002: M04-001
- M04-003: M04-002
- M04-004: M04-001,M04-002,M04-003
- M04-005: M04-001,M04-002,M04-003
- M04-006: M04-004,M04-005
- M04-007: M04-003,M04-004,M04-005,M04-006
- M04-008: M04-004,M04-005,M04-006
- M04-009: M04-007,M04-008
- M04-010: M04-001..009
- M05-001: M04 gate
- M05-002: M05-001
- M05-003: M05-002,M04-007
- M05-004: M05-003
- M05-005: M05-002
- M05-006: M05-002
- M05-007: M05-006,M04-008
- M05-008: M05-003,M05-007
- M05-009: M05-004,M05-005
- M05-010: M05-004..009
- M05-011: M05-006,M05-007,M05-008
- M05-012: M05-001..011
- M06-001: M05 gate
- M06-002: M06-001
- M06-003: M06-001
- M06-004: M06-003,M03
- M06-005: M06-004
- M06-006: M06-002,M06-003,M06-005
- M06-007: M06-003,M06-005,M05-007
- M06-008: M06-003,M06-005,M05-005
- M06-009: M06-003,M06-005,M05-010
- M06-010: M06-001..009

## Supplemental enhancements

- ENH-M05-M06-001 builds on M05-005 (Asset CRUD), M05-009 (explicit one-to-one links), M05-012 (PostgreSQL inventory gate), M06-007 (VM interface) and M06-008 (Asset interface). Isolated `20261218_01`, PostgreSQL/browser flows are verified. Applying it to `cyberlab` remains a separate approval gate.
- ENH-M04-M06-002 builds on all existing M04–M06 slices and adds cross-module inventory checks, read-only uncertain-job observation refresh, and UI/data provenance review. Safe implementation and regressions are complete; the owner accepted M04–M06 on 2026-12-18. This acceptance does not authorize M07, real VM lifecycle or real SQLite import.
