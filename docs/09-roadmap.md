# Official implementation roadmap — Milestones 00–14
> CyberLab Specification v2.0.


Milestones run sequentially. M00 is architecture/documentation preparation before the original 14-day execution window. From M03 onward, each product milestone is a vertical slice that delivers a usable workflow across persistence, backend, frontend, validation, authorization, tests, and operating instructions. Do not complete only a backend, UI, or specification layer. Add database layers when a feature persists data; otherwise state why they do not apply. PostgreSQL-dependent behavior is tested on PostgreSQL, never on a SQLite substitute. One milestone is active at a time. After its exit criteria and review are reported, stop and wait for user acceptance before starting the next milestone.

| Milestone | Name | Scope | Exit criteria |
|---|---|---|---|
| 00 | Architecture Standardization | Synchronize specifications, target structure, coding standards, milestone plan, and Git workflow. | All Markdown reviewed and consistent; layered backend and hybrid feature frontend are specified; business requirements/API/schema/infrastructure facts preserved; no application behavior or infrastructure changed. |
| 01 | Infrastructure | Record hypervisor/VM inventory, IP evidence, resource limits, and network isolation status. | Observations have source and verification status; unknown guest facts remain labeled unknown; no network or VM configuration changed. |
| 02 | Project Bootstrap | Establish local repository workflow, separate backend/frontend environment and dependency guidance, startup commands, and public Health API. Check Wazuh compatibility early using read-only sources. | Fresh local setup is documented; API starts on loopback; `GET /api/v1/health` passes; environment contains no committed secret; compatibility/disk questions are recorded. |
| 03 | PostgreSQL, Authentication and Access Management | End-to-end PostgreSQL auth slice: schema/migrations, SQLAlchemy repositories/services, login/logout/profile, protected dashboard, user CRUD, role permissions/RBAC, audit, and real React API integration. A read-only SQLite importer preserves legacy rows without modifying the source. | Dedicated PostgreSQL test DB verifies migration, valid/invalid/disabled login, sessions, 401/403, CSRF, user CRUD, role assignment, and audit; browser flow uses PostgreSQL only; original SQLite remains untouched; no default password or simulated VM action. |
| 04 | Hypervisor Integration | Typed VMware/VirtualBox adapters, inventory discovery API, observation provenance, and protected provider/lifecycle views. | Fake provider tests cover results/errors/timeouts; no arbitrary command/path; VMware state is inferred only from validated provider and VMX evidence, ambiguity remains unknown; API/UI distinguish stored from observed status; real inventory is read-only. Real lifecycle requires separate explicit approval. |
| 05 | VM and Asset Management | End-to-end PostgreSQL inventory synchronization, stable provider identity, VM managed metadata, asset CRUD/archive, explicit one-to-one VM–Asset mapping, audit, durable lifecycle jobs, worker recovery, and least-privilege permissions. | Isolated PostgreSQL fresh/M03 upgrades pass; partial scans preserve records; assets archive without deletion; links are explicit; lifecycle requests are durable, authorized again at dispatch, never replayed when uncertain; real adapters remain clearly separated from fake tests. |
| 06 | Product UI Integration and Accessibility | Complete the delivered inventory/job/asset and existing auth/dashboard/audit UI with real API clients, protected routes, pagination/filtering, responsive and keyboard-accessible controls, and explicit loading/error/empty/stale/permission states. | Production build, API-client tests/typecheck, lint and backend regression pass; browser acceptance is recorded from the running approved database/provider environment; no fixtures are presented as live data. |
| 07 | Wazuh Deployment | Deliver an approved host-initiated Wazuh connection/status slice, including persisted configuration where needed, health API, protected status view, and operating instructions. Deploy only the approved Manager plan; no Indexer/Dashboard in MVP. | Compatibility evidence cites release/source/date; disk/resources are measured; displayed deployment status comes from an actual probe; backend is not exposed to guest networks. |
| 08 | Security Agent and Lab | End-to-end agent inventory/configuration slice with persisted enrollment metadata where needed, least-privilege services/API, protected agent status and lab pages, and audit. Perform a benign lab event only after approval. | Agent status comes from a manager/API probe; schema/API/UI and RBAC tests pass; scope and isolation are verified; one authorized real event is evidenced; no attack automation or external target. |
| 09 | Security Alert Management | End-to-end read-only collector, normalization/checkpoint/deduplication, PostgreSQL persistence, protected APIs, alert list/filter/detail/triage UI, and audit. | Fixture tests cover partial lines, rotation, reconnect, and duplicates; real alert ingestion has evidence; pagination/permissions work; fixtures never mix with live records. |
| 10 | Incident and Policy Management | End-to-end incident/policy schema, services, APIs, authenticated UI, linked alerts, assignment, comments, transitions/history, and audit. | Valid transition workflow and RBAC/API/UI tests pass; resolution/close rules are enforced; one qualifying alert creates at most one automatic incident; audit is recorded. |
| 11 | Real-time Notifications | End-to-end per-user persistence/API/UI, read state/preferences, authenticated WebSocket, reconnect, and event delivery. | Only the owning user can access notifications; commit precedes broadcast; reconnect reconciles unread events; API/UI tests pass and latency is measured. |
| 12 | System Integration | Integrate persisted overview, monitoring, alerts, incidents, agents, simulations, audit, notifications, CSV reporting, and user workflows. | UI uses real API data; fake adapters appear only in isolated tests; approved live evidence is separate; exports are formula-safe. |
| 12A | Prometheus & Grafana Observability (proposed) | Assess Prometheus/Grafana OSS for the 16 GB Windows host and expose bounded Prometheus-compatible metrics for host resources, Linux VMs, FastAPI, PostgreSQL, hypervisor availability, VM jobs, and Wazuh collector health. CyberLab remains the central management interface. | Provider/run-state sample (2026-12-18 15:14:13 UTC): 12 logical CPUs; 78.7% average CPU over five 1-second samples; 15.19 GiB visible RAM, 2.16 GiB free; disk last measured at 15:03 UTC: C: 20.69 GiB and D: 131.71 GiB free; no VMs running. Resource-only sample after sequential frontend tests at 15:43:02 UTC: 1.68 GiB free, CPU mean 84.5% over three one-second samples; provider/service/disk state was not refreshed. Defer intensive workloads below 2 GiB and treat co-location as NO-GO pending representative load/headroom testing. Define series rate, scrape interval and retention before sizing Prometheus storage; keep services/data local, restrict access, exclude credentials/raw logs from labels, and reuse instrumentation before adding exporters. Proposal only; no service installation is implied. |
| 13 | Testing and Optimization | Regression, security review, error handling, performance sampling, and demo evidence. | Relevant unit/integration/UI/build tests pass or failures are listed; performance includes sample size and measured results; no unverified live test is marked complete. |
| 14 | Final Delivery | Operations guide, report, demo plan, backup/restore, sanitized GitHub update, and handover. | A new operator can follow setup; backup/restore is verified; secrets and local machine identifiers are excluded from public files; user accepts the deliverable. |

## Historical execution checkpoint — 2026-12-17

M04 adapter software gate and M05 isolated PostgreSQL software gate are VERIFIED; M06 API-backed UI code and automated checks are implemented. These are implementation states only, not human acceptance. PostgreSQL revision `20261217_03` has not been applied to the existing `cyberlab` database; real host provider verification is blocked because neither VMware nor VirtualBox CLI is configured; M06 browser visual/accessibility acceptance is NOT RUN. See `docs/reports/overnight/OVERNIGHT-HANDOVER.md` for all 32 ticket statuses and exact evidence. Do not start M07 until operator acceptance and deployment/review gates are resolved.

## Accepted M04–M06 checkpoint — 2026-12-18 (before the explicit M07–M10 goal)

M03 remains ACCEPTED. The project owner accepted M04–M06 on 2026-12-18. Migrations `20261217_03` and `20261218_01` are applied to `cyberlab` after separate approval and verified custom-format backups. The latter migration passed on `cyberlab_test` before application, upgraded `cyberlab` from `20261217_03` to `20261218_01`, and is idempotent. All 16 application table row counts were unchanged; the new asset column, constraints and least-privilege runtime grants were verified. No real VM power state was changed and no SQLite data was imported. Real VM lifecycle and SQLite import remain outside this accepted scope. At this checkpoint M07 had not started; the owner later explicitly authorized the combined M07–M10 goal below.

The supplemental enhancements ENH-M05-M06-001 (VM/Asset integration) and ENH-M04-M06-002 (cross-module consistency and UX) are implemented and included in the accepted M04–M06 scope. Migration `20261218_01` is now deployed on `cyberlab`; its live use no longer has a schema prerequisite. See acceptance reports for remaining NOT RUN cases and their exact boundaries.

## Historical execution checkpoint — M07–M10 (updated 2026-12-19)

M03–M06 remain owner-accepted. The owner authorized the combined M07–M10 goal and autonomous recovery of its in-scope blockers. Additive migrations `20261218_02` and `20261218_03` were applied to `cyberlab` after a verified backup; the original rows were preserved, and the M07–M10 security/incident tables had no live data at that checkpoint. The M07–M10 backend/frontend software suites and static checks passed. The remaining live gates require an authenticated VMware guest session to verify OS/resources/routes/isolation, then a genuine Wazuh Manager/Agent source and authenticated owner UAT. No real alert was fabricated. M07–M10 remain unaccepted. The later M11–M14 goal is tracked below. Proposed M12A remains documentation-only; Prometheus, Grafana and exporters are not installed.

The following 2026-12-18 resource and live-state notes are historical snapshots; the current database/application state is described above and in `docs/reports/m07-m10/TEST-RESULTS.md`.


Live gates remain BLOCKED: the provider/run-state sample (2026-12-18 15:14:13 UTC) had 2.16 GiB free RAM and 78.7% CPU; post-test resource-only sample at 15:43:02 UTC had 1.68 GiB free and 84.5% mean CPU across three one-second samples, below the 2 GiB intensive-work threshold. Disk was last measured at 15:03. No Manager/Agent service or supported target guest is selected. Official Wazuh 4.14 documentation supports a Manager-only candidate with Indexer connector disabled, but does not state a tested Manager-only sizing floor; no live deployment/network/VM change approval is recorded, no real benign event has been approved, and no approval exists to write real alert evidence to `cyberlab`. Therefore M07–M10 are not owner-accepted and are not declared end-to-end against a real Wazuh source. At this 2026-12-18 checkpoint M11 had not started; the owner later authorized M11–M14 and its current checkpoint is recorded below. M12A is a documentation proposal after M12 and before M13; no Prometheus, Grafana or exporter installation was performed during this goal.

Resource-only resume update at 15:52:33 UTC: 2.18 GiB free and 88.1% mean CPU across three one-second samples. This is only 0.18 GiB above the defer floor after the prior 1.68 GiB low point; it did not refresh provider/service/disk state and does not establish stable headroom. Keep intensive checks deferred.

Sequential verification update at 22:16–22:18 UTC: backend pytest passed 144 tests + 13 subtests after a 4.90 GiB free-RAM preflight. Post-run RAM was 5.42 GiB, but CPU remained at 100% for three brief samples. Provider/service/disk state was not rechecked; defer further CPU-heavy validation until utilization eases.

Read-only follow-up at 22:23:58–22:24:39 UTC measured 6.29 GiB free RAM and 100% total CPU; `MsMpEng` led the process counter. This did not refresh hypervisor/provider/service state. No security service or user process was stopped; defer CPU-intensive work.

Resource-only follow-up at 22:27:36 UTC measured 6.32 GiB free RAM and 100% mean total CPU over three one-second samples. No provider/service/disk state was refreshed and no process attribution was made; defer CPU-intensive work while CPU remains saturated.

## Current execution checkpoint — M11–M14 (2026-12-19)

The owner authorized the combined M11–M14 goal. M00 and M03–M06 remain accepted; M07–M10 remain unaccepted and retain their guest/source/live blockers. Software work did not waive these inherited gates.

After a verified custom-format backup and the owner's latest instruction to fix blockers without routine confirmation, the documented migration utility upgraded `cyberlab` from `20261218_03` to `20261219_02`. Read-only before/after counts for the 27 existing tables matched exactly. The migration added a default manual-review scenario catalog entry; no real alert, notification, incident or simulation session was written. Runtime and migration roles remain separate with restricted grants. SQLite was not imported.

M11–M14 ticket status is 29 VERIFIED, 4 IMPLEMENTED and 4 BLOCKED; direct reconciliation of 112 assertions gives 97 PASS, 15 BLOCKED, 0 FAIL and 0 NOT RUN; no owner acceptance is inferred. Workspace and extracted r5/r6 backend suites passed 153 tests + 13 subtests each. Extracted frontend r5 passed clean `npm ci`, 50 tests, JS/JSX typecheck, lint, a 1,617-module build and `npm audit` with 0 vulnerabilities. Final report-complete r7 packages these results and passed an independent manifest/path/hash and source identity check. Exact notification IDs and summary-only viewer behavior are tested; M14-006 packet date/state check passed all nine rows. Local API/UI/Health previously returned 200; browser acceptance is not inferred.

Measured isolated `cyberlab_test` performance: 30 PostgreSQL-backed `GET /api/v1/security/alerts` requests p50 11.33 ms, p95 12.00 ms, max 83.23 ms; 10 fixture notification commits to WebSocket TestClient p50 13.25 ms, p95/max 54.35 ms. These fixture measurements are not live Wazuh evidence. Latest read-only host check found PostgreSQL 18 running on loopback, no Windows Wazuh service and zero running VMware/VirtualBox VMs; no power command ran.

Remaining gates: authenticated guest OS/routes/isolation and approved Wazuh source, genuine event through notification toast, browser UI/accessibility and actual screen-reader verification, M07–M10 and M11–M14 owner UAT, and reviewed Git publication. No Git files are staged; no commit/push/merge/tag or M15 work occurred. See `docs/reports/m11-m14/HANDOVER.md`. M12A remains a proposal; no Prometheus/Grafana/exporter was installed.

Read-only host refresh at 22:34:21 UTC found no running VMware/VirtualBox VMs, PostgreSQL 18 Running, no Wazuh Windows service, and C:/D: free 25.97/129.72 GiB. CPU cross-check at 22:35:58–22:36:00 UTC showed 10.9–11.4% total; clean frontend and backend regressions were then rerun sequentially and passed. Post-suite at 22:40:04 UTC showed 6.96 GiB free and 2.0% CPU mean. No guest was selected or started; live approvals remain pending.

## Dependencies and critical path

- M00 precedes all implementation. M01 captures infrastructure facts without changing them. M02 establishes the repeatable local application baseline.
- Start read-only Wazuh OS/version compatibility research during M02 so M07 does not block the critical path. Actual installation/deployment remains in M07 and requires approval for VM changes.
- M03 establishes PostgreSQL and authentication before data-backed features. The SQLite importer is tested only on a copy/test database; importing the real local SQLite data requires separate approval. M04 precedes real VM lifecycle jobs in M05. M06 can develop against documented contracts and test fixtures, but no fixture may be presented as live data.
- M07 and M08 precede the real collector/evidence path in M09. The real alert workflow then feeds M10 policies/incidents and M11 notifications before M12 end-to-end integration.
- Proposed M12A follows M12 and precedes M13 final system testing. It is not part of the current M07–M10 scope; deployment remains subject to host-capacity review and explicit approval.
- If the schedule slips, defer custom roles, network editing, tags, advanced metrics, attachments, Suricata, external messaging, and PDF. Keep the agreed MVP workflows, RBAC, real alert evidence, notifications, incidents, and audit. Do not replace real detection with fabricated data.

## Required controls for every milestone

1. Before work: inspect Git status/branch, requirements, relevant specifications, and preserve existing files.
2. State tasks, changed files, acceptance criteria, prerequisites, and excluded scope.
3. Use only the named milestone branch. Never force-push or merge to `main` before user acceptance.
4. Run relevant tests, lint, type checks, and builds. Record each as PASS, FAIL, or NOT RUN with the actual command/output.
5. Review staged files and diff for secrets, local inventory, machine paths, unsafe commands, API/schema drift, and out-of-scope changes.
6. Update `TASKS.md`, `PROGRESS.md`, and `CHANGELOG.md`; report manual verification steps and stop for acceptance.

## Live acceptance cases

The following tests require a separately approved isolated lab and must not run in the default automated suite:

- L01: approved VM start/stop on each hypervisor with observed state.
- L02: bounded benign Kali-to-authorized-target event, real Wazuh alert, collector record, and notification.
- L03: analyst incident workflow through resolution/closure with audit history.
- L04: verified isolation/no unintended route to physical networks.

Record actual date, environment, expected and observed result, pass/fail, and evidence path. Target normal API response below two seconds and notification within 15 seconds of a Wazuh alert; measure and report sample count rather than promising these values.
