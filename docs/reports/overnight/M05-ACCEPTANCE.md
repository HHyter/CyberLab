# M05 — VM and Asset Management acceptance report

**Software gate:** VERIFIED in isolated PostgreSQL test schemas. **Application database deployment:** PASS — migrations `20261217_03` and `20261218_01` are applied and verified. **Milestone acceptance:** ACCEPTED by the project owner on 2026-12-18.

## Scope and outcome

M05 adds persistent hypervisor observations and managed VM metadata, asset CRUD/archive, explicit one-to-one VM–asset links, audited APIs, durable VM action jobs, and bounded inventory/job recovery. After explicit owner approvals and verified local backups, migrations `20261217_03` and `20261218_01` were applied to `cyberlab` using the separate migration role. No SQLite legacy import or real VM action occurred.

| Requirement ID | Test Case ID | Expected result | Actual result / evidence | Status |
|---|---|---|---|---|
| M05-R01 | M05-T01 | Fresh and M03 upgrade paths reach Alembic head; legacy rows survive; repeat upgrade is idempotent. | `test_m05_upgrade_from_m03_preserves_legacy_rows_and_is_idempotent`; isolated `--target test`; approved app migration `20261217_02 -> 20261217_03`; repeated `--target app` was a no-op at head. Existing users/roles/sessions/audit and legacy row counts were preserved. | PASS |
| M05-R02 | M05-T02 | Migration owner remains separate; runtime role cannot perform DDL or modify audit/Alembic history. | `test_m05_runtime_role_has_only_required_grants` and negative SQL operations in `backend/tests/test_m05_inventory_postgres.py`; distinct test roles and random schema. | PASS |
| M05-R03 | M05-T03 | Synchronization upserts stable provider identity, preserves user metadata, and does not mark stale on incomplete scans. | `test_m05_sync_preserves_managed_metadata_and_partial_state`; concurrent sync test verifies a single provider identity. Live UI provider discovery persisted 2 providers and one fresh stopped VM without changing VM power state. | PASS |
| M05-R04 | M05-T04 | VM listing/detail are persisted, paginated, filtered, validated and permission-protected. | `test_m05_vm_api_pagination_filters_and_authentication` covers pagination, empty results, invalid filter/page, 401 and missing VM. | PASS |
| M05-R05 | M05-T05 | Asset create/edit/archive validates IPv4/IPv6, duplicates and references; archive retains data. | Asset API test covers IPv4, IPv6, malformed IP, duplicate identity, validation, owner lookup, archive retention, audit, link and unlink. | PASS |
| M05-R06 | M05-T06 | Jobs persist across requests; transitions, cancellation, claims and bounded worker behavior are explicit. | PostgreSQL-backed job tests exercise durable job state, worker claims, cancellation, lease expiry, stale observation and bounded reconciler delay. | PASS |
| M05-R07 | M05-T07 | Lifecycle jobs authorize again at dispatch, serialize per VM, verify final state, and never replay uncertain actions. | PostgreSQL test blocks the final provider discovery, changes the actor to a read-only role, then verifies `authorization_revoked`, a failed completion audit, and zero adapter actions. Other job tests cover duplicate/conflicting submissions, provider timeout, post-dispatch DB failure and no replay. Fake adapters only. | PASS |
| M05-R08 | M05-T08 | Reconciliation preserves last observation, distinguishes incomplete data, and recovers without changing VM power state. | Partial/incomplete provider tests and expired-worker-lease recovery assert VM is stale, audit is recorded, and no second provider action occurs. | PASS |
| M05-R09 | M05-T09 | VM–asset association is explicit, one-to-one and removable without deleting either entity. | Asset CRUD test covers conflicting link, missing target, archive while linked, unlink, and retained VM/asset rows. | PASS |
| M05-R10 | M05-T10 | Server enforces RBAC and audited actions; runtime database role has least privilege. | Viewer denial, permission checks at job dispatch, audit assertions, and migration/runtime privilege tests passed. | PASS |
| M05-R11 | M05-T11 | Concurrent requests, expired leases and ambiguous provider outcomes recover safely without action replay. | Simultaneous job submission, concurrent inventory sync, worker lease expiry, provider timeout, and DB failure after dispatch were exercised. | PASS |
| M05-R12 | M05-T12 | Full M03/M04 regression and PostgreSQL integration pass; live migration boundary is documented. | Full backend suite and application/test schema separation verified. Approved application migration and post-migration runtime grant/data checks passed. | PASS |
| M05-R13 | M05-T07-RACE | Permission revoked while provider discovery is awaiting must prevent the lifecycle command and record the denial. | `test_m05_worker_rechecks_authorization_after_provider_discovery` uses `BlockingDiscoveryProvider` and an isolated PostgreSQL schema; actor role changes before the service callback. The persisted job is failed with `authorization_revoked`, audit details match, and provider `execute` was never called. | PASS |

## PostgreSQL and data safety

- PostgreSQL 18 Windows service was observed Running and listening on `127.0.0.1`/`::1` port `5432` only. The service `pg_hba.conf` contains no active temporary `trust` rule.
- Read-only catalog inspection confirmed PostgreSQL **18.7**, `listen_addresses=127.0.0.1,::1`, port `5432`, and the application DB at revision `20261217_03` with the expected M05 tables.
- `cyberlab_app` and `cyberlab_migrator` remain non-superuser roles with separate runtime/migration connections; no runtime role is used for Alembic changes.
- Production `cyberlab_app` has no database/schema CREATE, role memberships or owned public objects, and cannot update/delete audit rows. The separate non-superuser migrator owns migration objects; its catalog privileges do not grant those rights to the runtime role.
- M05 migration and tests ran under disposable schemas in `cyberlab_test`; fresh, upgrade, data-preservation, repeat-upgrade and privilege scenarios are automated. The approved app migration was run and repeated idempotently.
- A local ignored custom-format pre-migration backup was verified with `pg_restore --list` and SHA-256 `4FF9D40F239FA4CCA9592869E05908CD2376575D896EC5D6423A27E029C06977`; no restore rehearsal was performed. No dump was added to Git.
- Before/after migration counts remained users 3, roles 4, sessions 3, audit_logs 15 and all legacy tables 0. Migration intentionally added 3 permission rows and 5 role-permission rows. After the later operator refresh, read-only verification found 2 providers, 3 VMware observations (`unknown`), 1 stopped VirtualBox observation and 8 sync runs. These are real local observations, not fixtures; assets/links/jobs remain empty.
- The SQLite file was neither modified nor imported.
- No live VM command was sent. Automated job tests use an isolated fake provider and verify no automatic replay of ambiguous results.

## Verification results

- Targeted suite: from `backend/`, run `.venv\Scripts\python.exe -B -m pytest tests/test_m04_hypervisors.py tests/test_m05_inventory_postgres.py -q --tb=short` — **PASS**, latest run 59 passed, one Starlette/httpx deprecation warning. The M05 module contributes 18 passing cases.
- Latest full suite: from `backend/`, run `.venv\Scripts\python.exe -B -m pytest -q --tb=short` — **PASS**, latest run 92 passed, zero failures/skips, 13 passing subtests, one Starlette/httpx deprecation warning. Five importer tests used only copied SQLite data and temporary `cyberlab_test` schemas; the existing SQLite database was not imported.
- Isolated migration command `python -B -m app.tools.db_migrate --target test` — **PASS**, reached `20261217_03` in a test-only schema. The separately approved application migration is evidenced above.
- Runtime privilege checks — **PASS**: test runtime role cannot create tables, update audit rows, update `alembic_version`, or own schema objects.
- HTTP smoke — **PASS** against the running isolated test-schema server: health, auth/session/logout, dashboard, users, roles, VM inventory, hypervisors, assets, jobs and audit endpoints returned expected responses. Asset create/edit/archive used PostgreSQL-backed test data.
- Read-only provider discovery/inventory is verified on the host. Real VM lifecycle and SQLite import — **NOT RUN** under the explicit safety boundary.
- Application migration `python -B -m app.tools.db_migrate --target app` — **PASS** after approval; `--verify-head` confirmed `20261217_03`; repeated upgrade succeeded at head.
- Post-migration effective grant inspection — **PASS**: distinct roles; exact table allowlist; no PUBLIC grants; sequence `USAGE` only; no runtime database/schema DDL or ownership.
- Current loopback smoke — **PASS**: UI HTTP 200; `/api/v1/health` HTTP 200; protected hypervisor/assets/jobs routes returned 401 without a session; runtime role could read each new table.

## Security findings and known issues

- Runtime and migration role separation is covered by PostgreSQL assertions, including ownership, inherited memberships, DDL, job deletion, audit mutation and Alembic-history mutation.
- The review found and fixed a dispatch-time authorization race: provider discovery and executable resolution awaited after the worker's earlier permission check. The adapters now invoke a worker callback after validation/resolution and immediately before the CLI runner; it rechecks actor activity/permission, job claim token and lease, and persisted observation freshness/state. The regression proves role revocation during provider discovery prevents adapter execution and writes a denial audit. No SQLAlchemy session is held during provider I/O.
- Once a command is dispatched, an external VM action cannot be retracted; ambiguous outcomes remain `uncertain` and are never replayed. A role change after the final synchronous dispatch check cannot cancel a command already being handed to the local CLI.
- No unresolved critical M05 security defect was found after this correction. Fake-adapter results do not establish live provider lifecycle behavior.
- The application schema is deployed. Latest read-only provider verification found four real observations: three VMware entries (`unknown`) and one stopped VirtualBox VM. Assets, links and jobs are empty because no records or lifecycle actions were entered. No demo data was added.
- No legacy SQLite import was approved or performed. Real provider lifecycle behavior is not established by fake-adapter tests.

## Application migration and rollback boundary

The approved migration used a pre-migration custom-format backup and the non-superuser migration role, not `cyberlab_app`. Alembic head and effective runtime grants were verified afterward. No downgrade was run or is prescribed for the live application database; recovery should use a reviewed forward migration or restore a verified backup. The archive was list-verified but not restore-rehearsed.

M05 has passed its software gate and is deployed to the local application database. The project owner accepted M04–M06 on 2026-12-18. Real VM lifecycle and SQLite import remain outside executed scope.

## Supplemental VM–Asset integration update — 2026-12-18

- ENH-M05-M06-001 create-from-VM, existing Asset link/unlink, Asset details, VM details, nullable guest fields, audit, one-to-one concurrency and migration preservation all pass isolated PostgreSQL regression coverage. Full backend suite: 100 passed, 0 failed/skipped, 13 subtests; one Starlette/httpx warning.
- Browser flow in a disposable `cyberlab_test` schema created an Asset from a discovered VM without inventing hostname/IP/OS, rendered the provider/state and unknown resource data, listed the linked Asset, showed dashboard counts/audit, and confirmed unlink cancellation retained the association. Temporary schema/listeners were removed.
- At this checkpoint, new additive migration `20261218_01` was verified only in `cyberlab_test`; live application and owner acceptance were still pending. The later approved migration and acceptance are recorded below.
- Bulk registration remains deferred; the exact design reason is recorded in ENH-M05-M06-001.

## Owner acceptance and additive migration — 2026-12-18

The project owner accepted M05 and explicitly approved applying `20261218_01` to the existing `cyberlab` database. Before migration, `cyberlab` was at `20261217_03`; a fresh ignored custom-format backup was created at `logs/backups/cyberlab_pre_20261218_01_20261218_165101.dump` and verified with `pg_restore --list` (149 archive items; 59,457 bytes; SHA-256 `4db38b3d5a9825e6fcf06fbefc302c3613e54fa3112f3aee2f0f86b078e7e5fb`). The archive remains local and Git-ignored; no restore rehearsal was performed.

- `python -B -m app.tools.db_migrate --target test` — PASS; isolated `cyberlab_test` schema reached `20261218_01`.
- `pytest tests/test_m05_inventory_postgres.py tests/test_m03_db_migrate_regression.py -q --tb=short` — PASS, 33 tests; one pre-existing Starlette/httpx deprecation warning.
- `python -B -m app.tools.db_migrate --target app` — PASS; advanced `cyberlab` from `20261217_03` to `20261218_01` using `cyberlab_migrator`. A repeated run was idempotent; `--verify-head` confirmed the supported head.
- Pre/post counts matched for all 16 application tables: assets 0, audit_logs 27, hypervisors 2, inventory_sync_runs 14, legacy tables 0, permissions 20, role_permissions 41, roles 4, sessions 4, users 3, virtual_machines 4, vm_assets 0 and vm_jobs 2.
- The new column is non-null `varchar` with default `manual`; expected registration and network-identity constraints exist. Runtime role `cyberlab_app` can SELECT/INSERT/UPDATE the table/column and cannot DELETE/TRUNCATE or CREATE in the schema. Runtime/migration roles remain separate non-superusers.
- No SQLite import, Asset creation, downgrade, or real VM lifecycle operation was performed.

## Latest regression follow-up (2026-12-18)

The latest full backend regression passed 92 tests plus 13 subtests; targeted M04/M05 passed 59. Ruff and Mypy passed. A PostgreSQL race regression confirms permission changes during awaited discovery are rechecked immediately before CLI dispatch. Read-only service smoke returned HTTP 200 for UI and health. The existing `cyberlab` database was not modified during this continuation. SQLite importer regression tests used copied fixtures and disposable test schemas only; no legacy production data was imported. Direct VMware/VirtualBox inventory checks were read-only; no VM power state changed. Post-fix host smoke now distinguishes two clean VMware stopped records from one lock-ambiguous unknown record; the authenticated app snapshot remains pre-fix until a provider refresh is run.
