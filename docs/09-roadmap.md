# Official implementation roadmap — Milestones 00–14
> CyberLab Specification v2.0.


Milestones run sequentially. M00 is architecture/documentation preparation before the original 14-day execution window. From M03 onward, each product milestone is a vertical slice that delivers a usable workflow across persistence, backend, frontend, validation, authorization, tests, and operating instructions. Do not complete only a backend, UI, or specification layer. Add database layers when a feature persists data; otherwise state why they do not apply. PostgreSQL-dependent behavior is tested on PostgreSQL, never on a SQLite substitute. One milestone is active at a time. After its exit criteria and review are reported, stop and wait for user acceptance before starting the next milestone.

| Milestone | Name | Scope | Exit criteria |
|---|---|---|---|
| 00 | Architecture Standardization | Synchronize specifications, target structure, coding standards, milestone plan, and Git workflow. | All Markdown reviewed and consistent; layered backend and hybrid feature frontend are specified; business requirements/API/schema/infrastructure facts preserved; no application behavior or infrastructure changed. |
| 01 | Infrastructure | Record hypervisor/VM inventory, IP evidence, resource limits, and network isolation status. | Observations have source and verification status; unknown guest facts remain labeled unknown; no network or VM configuration changed. |
| 02 | Project Bootstrap | Establish local repository workflow, separate backend/frontend environment and dependency guidance, startup commands, and public Health API. Check Wazuh compatibility early using read-only sources. | Fresh local setup is documented; API starts on loopback; `GET /api/v1/health` passes; environment contains no committed secret; compatibility/disk questions are recorded. |
| 03 | PostgreSQL, Authentication and Access Management | End-to-end PostgreSQL auth slice: schema/migrations, SQLAlchemy repositories/services, login/logout/profile, protected dashboard, user CRUD, role permissions/RBAC, audit, and real React API integration. A read-only SQLite importer preserves legacy rows without modifying the source. | Dedicated PostgreSQL test DB verifies migration, valid/invalid/disabled login, sessions, 401/403, CSRF, user CRUD, role assignment, and audit; browser flow uses PostgreSQL only; original SQLite remains untouched; no default password or simulated VM action. |
| 04 | Hypervisor Integration | End-to-end read-only provider slice: typed VMware/VirtualBox adapters, inventory discovery API, observation provenance, and a protected frontend connection/inventory status view. | Fake provider tests cover results/errors/timeouts; no arbitrary command/path; unknown state remains unknown; API/UI distinguish stored from observed status; real inventory is read only after approval. |
| 05 | VM and Asset Management | End-to-end VM registration/edit/unregister and lifecycle job workflows across PostgreSQL, repository/service, REST API, protected React pages, provider adapters, and audit. | Lifecycle actions return jobs with verified observed state; conflicts and invalid input are handled; unregister never deletes disks; RBAC/API/UI tests pass. |
| 06 | Product UI Integration and Accessibility | Complete shared UI integration for delivered vertical slices: typed API contracts, accessible shared components, responsive behavior, and actionable loading/error/empty states. Do not defer pages required by an earlier milestone. | Production build and component/flow tests pass; views use actual APIs; permissions and keyboard/mobile checks are recorded. |
| 07 | Wazuh Deployment | Deliver an approved host-initiated Wazuh connection/status slice, including persisted configuration where needed, health API, protected status view, and operating instructions. Deploy only the approved Manager plan; no Indexer/Dashboard in MVP. | Compatibility evidence cites release/source/date; disk/resources are measured; displayed deployment status comes from an actual probe; backend is not exposed to guest networks. |
| 08 | Security Agent and Lab | End-to-end agent inventory/configuration slice with persisted enrollment metadata where needed, least-privilege services/API, protected agent status and lab pages, and audit. Perform a benign lab event only after approval. | Agent status comes from a manager/API probe; schema/API/UI and RBAC tests pass; scope and isolation are verified; one authorized real event is evidenced; no attack automation or external target. |
| 09 | Security Alert Management | End-to-end read-only collector, normalization/checkpoint/deduplication, PostgreSQL persistence, protected APIs, alert list/filter/detail/triage UI, and audit. | Fixture tests cover partial lines, rotation, reconnect, and duplicates; real alert ingestion has evidence; pagination/permissions work; fixtures never mix with live records. |
| 10 | Incident and Policy Management | End-to-end incident/policy schema, services, APIs, authenticated UI, linked alerts, assignment, comments, transitions/history, and audit. | Valid transition workflow and RBAC/API/UI tests pass; resolution/close rules are enforced; one qualifying alert creates at most one automatic incident; audit is recorded. |
| 11 | Real-time Notifications | End-to-end per-user persistence/API/UI, read state/preferences, authenticated WebSocket, reconnect, and event delivery. | Only the owning user can access notifications; commit precedes broadcast; reconnect reconciles unread events; API/UI tests pass and latency is measured. |
| 12 | System Integration | Integrate persisted overview, monitoring, alerts, incidents, agents, simulations, audit, notifications, CSV reporting, and user workflows. | UI uses real API data; fake adapters appear only in isolated tests; approved live evidence is separate; exports are formula-safe. |
| 13 | Testing and Optimization | Regression, security review, error handling, performance sampling, and demo evidence. | Relevant unit/integration/UI/build tests pass or failures are listed; performance includes sample size and measured results; no unverified live test is marked complete. |
| 14 | Final Delivery | Operations guide, report, demo plan, backup/restore, sanitized GitHub update, and handover. | A new operator can follow setup; backup/restore is verified; secrets and local machine identifiers are excluded from public files; user accepts the deliverable. |

## Dependencies and critical path

- M00 precedes all implementation. M01 captures infrastructure facts without changing them. M02 establishes the repeatable local application baseline.
- Start read-only Wazuh OS/version compatibility research during M02 so M07 does not block the critical path. Actual installation/deployment remains in M07 and requires approval for VM changes.
- M03 establishes PostgreSQL and authentication before data-backed features. The SQLite importer is tested only on a copy/test database; importing the real local SQLite data requires separate approval. M04 precedes real VM lifecycle jobs in M05. M06 can develop against documented contracts and test fixtures, but no fixture may be presented as live data.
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
