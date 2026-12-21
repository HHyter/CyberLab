# Evidence index — M11–M14

All paths are relative to the repository root. Files in the local `logs/` directory are ignored by Git and are not part of the source diff. Fixture/test evidence is explicitly not live security evidence.

| Evidence ID | Ticket/test | UTC | Environment | Artifact / evidence | Integrity/check |
|---|---|---|---|---|---|
| E-BE-FULL | M11-008..009, M12, M13, M14-002..003 | 2026-12-19 | Workspace and extracted r5; `cyberlab_test` only | `TEST-RESULTS.md` (`BE-WS-153`, `BE-FINAL-R5`) | 153 tests + 13 subtests on each; exit 0. Extracted URLs were constrained to distinct loopback test roles. |
| E-BE-STATIC | M13-002 | 2026-12-19 | Local Python 3.14 venv | `TEST-RESULTS.md` (`BE-RUFF`, `BE-MYPY`, `BE-COMPILE`, `BE-PIP`) | 103 typed source files; external bytecode cache |
| E-FE-SIM-UTC | M12-008, M12-011 | 2026-12-19 | Workspace frontend after correction | `TEST-RESULTS.md` (`FE-SIM-UTC-R10`) | 51/51 tests; UTC formatter, invalid/unknown fallback and match method display checks; typecheck/lint/build PASS; browser review remains separate |
| E-FE-RELEASE | M11-008, M12-002..004, M13-002, M14-003 | 2026-12-19 | Workspace + extracted candidate r5 | `TEST-RESULTS.md` (`FE-FINAL-R5`, `FE-M12-DETAIL-NAV`, `FE-AUDIT-R2`) | Clean lockfile install; 50/50 tests, typecheck, lint, 1,617-module build and 0 dependency vulnerabilities; browser acceptance separate |
| E-PKG | M14-003 | 2026-12-19 | Local ignored release area | Clean-tested r5 source candidate, fully tested r6, final r12 report archive and sidecars under `logs/releases/`; final path in `HANDOVER.md` | Per-file SHA-256 manifest; archive path/exclusions and backend identity plus frontend delta validated; final r12 SHA-256 sidecar matched after build |
| E-PREVIEW | M14-003 | 2026-12-19 | Extracted frontend, loopback port 4173 | `TEST-RESULTS.md` (`PKG-PREVIEW`) | HTTP 200/title; process stopped; listener absent |
| E-DB-BACKUP | M13-003, M14-002 | 2026-12-19 | Local PostgreSQL custom-format backup, Git-ignored | `logs/backups/cyberlab_pre_m11_m12_20261219_0529.dump` | 105,321 bytes; `pg_restore --list`: 280 entries; SHA-256 `d0748e90b0b400b2e9979516d4bb11b1d20eb408edb1c5affa2b17dfcb57906f` |
| E-DB-HEAD | M13-003 | 2026-12-19 | PostgreSQL 18, local | `TEST-RESULTS.md` (`DB-HEAD`, `DB-PRESERVE`, `DB-PRIV`) | Head `20261219_02`; 27 prior table counts preserved; least privilege checked |
| E-LATENCY | M11-009, M12-009, M13-005 | 2026-12-19 | Isolated test DB and WebSocket TestClient | `TEST-RESULTS.md` (`LAT-ALERT-30`, `LAT-NOTIFY-10`) | Bounded sample count/percentiles; fixture source labeled |
| E-APP-RUNTIME | M11/M12 integration | 2026-12-19 | Local runtime; read-only DB state and GET probes | `TEST-RESULTS.md` (`APP-RUNTIME-REFRESH`) | Exact tracked restart resolved stale OpenAPI; health/UI/API contract and loopback listeners pass; VM job counts unchanged |
| E-HOST | M07, M13-007 | 2026-12-19 | Read-only Windows host | `TEST-RESULTS.md` (`HOST-READONLY`, `APP-LOOPBACK`) | Both hypervisor CLIs present; 0 running VMs; Wazuh service absent; loopback endpoints pass |
| E-SECURITY | M13-004, M14-003 | 2026-12-19 | Non-ignored project paths | `TEST-RESULTS.md` (`SECRET-SCAN`, `FE-AUDIT`, `DB-PRIV`) | 0 high-confidence secret matches; 0 npm audit vulnerabilities |
| E-TICKETS | M11–M14 | 2026-12-19 | Source/ticket documentation | `../../tickets/m11-m14/BACKLOG.md`; individual `../../tickets/M11/`…`M14/` tickets | 37 ticket statuses; 29 VERIFIED / 4 IMPLEMENTED / 4 BLOCKED; 112 rows reconcile as 97 PASS / 15 BLOCKED |
| E-OWNER | M07–M14 | 2026-12-19 | Owner-controlled UAT/live actions | `OWNER-UAT.md`, `OWNER-APPROVAL.md`, `BLOCKERS.md` | Prerequisites and exact steps recorded; implementation decision O-09 resolved by owner direction; acceptance and publication remain PENDING |
| E-BROWSER | M12-012, M14-004 | 2026-12-19 | Computer Use read-only attempt | `TEST-RESULTS.md` (`BROWSER-CDP`, `BROWSER-CUA`); `RECOVERY-LOG.md` (`R14-10`, `R14-14`) | Chrome window enumerated; activation failed twice; no UI input or screenshot |
| E-GIT | M07–M14 | 2026-12-19 | Local Git worktree | `../m07-m10/GIT-CHECKPOINT.md`; `HANDOVER.md` | Exact current path inventory, ancestry, zero staged files and pending publish boundary; no staging/commit/push |
