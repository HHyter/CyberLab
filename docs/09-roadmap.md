# Official implementation roadmap — Milestones 00–14
> CyberLab Specification v2.0.


Milestones run sequentially. M00 is architecture/documentation preparation before the original 14-day execution window. One milestone is active at a time. After its exit criteria and review are reported, stop and wait for user acceptance before starting the next milestone.

| Milestone | Name | Scope | Exit criteria |
|---|---|---|---|
| 00 | Architecture Standardization | Synchronize specifications, target structure, coding standards, milestone plan, and Git workflow. | All Markdown reviewed and consistent; layered backend and hybrid feature frontend are specified; business requirements/API/schema/infrastructure facts preserved; no application behavior or infrastructure changed. |
| 01 | Infrastructure | Record hypervisor/VM inventory, IP evidence, resource limits, and network isolation status. | Observations have source and verification status; unknown guest facts remain labeled unknown; no network or VM configuration changed. |
| 02 | Project Bootstrap | Establish local repository workflow, separate backend/frontend environment and dependency guidance, startup commands, and public Health API. Check Wazuh compatibility early using read-only sources. | Fresh local setup is documented; API starts on loopback; `GET /api/v1/health` passes; environment contains no committed secret; compatibility/disk questions are recorded. |
| 03 | Database and Authentication | SQLAlchemy/Alembic persistence, schema migration, interactive admin bootstrap, sessions, password hashing, RBAC, CSRF, and login limits. | Migration succeeds on temporary SQLite; no default password; valid/invalid/disabled login, 401/403, CSRF, and RBAC tests pass; user data is not overwritten. |
| 04 | Hypervisor Integration | Typed VMware and VirtualBox adapters, inventory discovery, provider injection, bounded process calls, and fake adapters. | Fake tests cover results/errors/timeouts; no arbitrary command/path; unknown state is represented accurately; real inventory is read only after approval. |
| 05 | VM and Asset Management | VM registration and metadata, lifecycle jobs, groups, tags, ownership/criticality, and audit. | Lifecycle actions return jobs and observed state; conflicts and invalid input are handled; unregister never deletes disks; RBAC and audit tests pass. |
| 06 | Frontend Foundation | React/TypeScript/Vite/Tailwind shell, routes, shared UI, API client, login, VM and user views. | Type check/build and UI tests pass; views use actual API responses; permissions and loading/error/empty states are clear; responsive/accessibility checks pass. |
| 07 | Wazuh Deployment | Verify manager/agent compatibility, supported OS, resource/disk fit, and deploy only the approved Wazuh Manager plan. No Indexer/Dashboard in MVP. | Compatibility evidence cites release/source/date; disk and resources are measured; supported deployment works or a replacement OS is approved; no backend exposure to guest networks. |
| 08 | Security Agent and Lab | Enroll approved agents, verify heartbeat and isolation, and perform an approved benign lab event. | Agent status is confirmed from the manager/API; scope and isolation are verified; one authorized real event is evidenced; no attack automation or external target. |
| 09 | Security Alert Management | Host-initiated read-only collector, normalization, checkpoint, deduplication, alert list/filter/detail, and triage. | Fixture tests cover partial lines, rotation, reconnect, and duplicates; real alert ingestion has evidence; pagination/permissions work; fixtures never mix with live records. |
| 10 | Incident and Policy Management | Incident creation/link/assignment/comments/transitions/history and severity policies. | Valid transition workflow and RBAC tests pass; resolution/close rules are enforced; one qualifying alert creates at most one automatic incident; audit is recorded. |
| 11 | Real-time Notifications | Per-user notification persistence, read state/preferences, authenticated WebSocket, reconnect, and event delivery. | Only the owning user can access notifications; commit precedes broadcast; reconnect reconciles unread events; latency is measured rather than assumed. |
| 12 | System Integration | Integrate overview, monitoring, alerts, incidents, agents, simulations, audit, notifications, CSV reporting, and full user workflows. | UI uses real API data; end-to-end workflows pass using fake integrations by default; approved live workflow evidence is clearly separated; exports are formula-safe. |
| 13 | Testing and Optimization | Regression, security review, error handling, performance sampling, and demo evidence. | Relevant unit/integration/UI/build tests pass or failures are listed; performance includes sample size and measured results; no unverified live test is marked complete. |
| 14 | Final Delivery | Operations guide, report, demo plan, backup/restore, sanitized GitHub update, and handover. | A new operator can follow setup; backup/restore is verified; secrets and local machine identifiers are excluded from public files; user accepts the deliverable. |

## Dependencies and critical path

- M00 precedes all implementation. M01 captures infrastructure facts without changing them. M02 establishes the repeatable local application baseline.
- Start read-only Wazuh OS/version compatibility research during M02 so M07 does not block the critical path. Actual installation/deployment remains in M07 and requires approval for VM changes.
- M03 precedes data-backed features. M04 precedes real VM lifecycle jobs in M05. M06 can develop against documented contracts and test fixtures, but no fixture may be presented as live data.
- M07 and M08 precede the real collector/evidence path in M09. The real alert workflow then feeds M10 policies/incidents and M11 notifications before M12 end-to-end integration.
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
