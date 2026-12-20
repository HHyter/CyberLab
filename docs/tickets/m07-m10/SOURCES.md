# Source of truth and reconciliation

Reviewed from the project Library (revision 1, modified 2026-12-16):
- 01-product.md — role catalog; alerts, incidents, policies, notifications; incident lifecycle and one incident per qualifying alert.
- 02-architecture.md — single-process FastAPI, React, adapters, bounded workers; known Windows host and VM topology.
- 03-database.md — agent/alert/incident/policy/notification models and checkpoint.
- 04-api.md — REST /api/v1, roles, pagination, alert/agent/incident/policy endpoints.
- 05-ui.md — English UI; actual status and no fake live KPIs.
- 06-security.md — server-side RBAC, least privilege, strict SSH trust, local service exposure and lab isolation.
- 07-detection.md — manager-only proposal, alert JSON, collector polling, rotation/dedup/checkpoint, real alert, policy/notification transactions.
- 08-testing.md — T13–T16, T19, T22–T24, L02–L04 and actual evidence.
- 09-roadmap.md — day 7 feasibility; day 8 agent/lab and real alert; day 9 collector; day 10 incidents/policies; M11 notifications delivery and M12 UI integration not in scope.
- 10-operations.md — local configuration, single worker, safe local operations.

Historical drafts mention SQLite, but the approved runtime uses PostgreSQL/Alembic. The migrations `20261217_03` and `20261218_01` were approved and applied; current M07–M10 reports verify `cyberlab` at `20261218_01` with no M07–M10 security tables. PostgreSQL is authoritative; do not reintroduce SQLite operational storage. SQLite import is excluded. Where historical models mention `vm_id`, reconcile with the actual M05 VM–Asset mapping; never create duplicate inventory. The project owner accepted M03 on 2026-12-17 and M04–M06 on 2026-12-18. The user separately authorized autonomous M07–M10 software work; live changes remain under their own approval gates.

Official Wazuh checks (reviewed 2026-12-18; verify again before installation):
- [Wazuh 5.0.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) — 5.0.0 was released 2026-12-15 and changes manager/indexer integration and on-disk paths; 4.14 is the documented migration source.
- [Wazuh 5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) — the Manager requires Indexer credentials/certificates to start; published minimum per Manager node is 8 GiB RAM, 4 CPU cores and at least 20 GB disk guidance.
- [Wazuh 5.0 Quickstart](https://documentation.wazuh.com/current/quickstart.html) — all-in-one Manager+Indexer+Dashboard for 1–25 endpoints calls for 4 vCPU, 8 GiB RAM and 120 GB storage for 90-day retention.
- [Wazuh 4.x release list](https://documentation.wazuh.com/current/release-notes/index-4x.html) — lists 4.14.11 (2026-11-25) as the latest 4.x release at review time; release listing alone does not establish a maintenance/security-support end date.
- [Wazuh 4.14 Manager package installation](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html) — documents `wazuh-manager=4.14.11-1` as a separate package; Filebeat installation is a separate step/package.
- [Wazuh 4.14 Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html) — `<indexer><enabled>no</enabled></indexer>` is documented; the connector defaults to enabled.
- [Wazuh 4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html) — the 4 vCPU/8 GiB/50 GB guidance for 1–25 agents covers Manager+Indexer+Dashboard; it is not a measured Manager-only floor.
- [Wazuh 4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html) — default local JSON alert output and paths are version-specific.
- [Wazuh 5.0 migration guide](https://documentation.wazuh.com/current/migration-guide/index.html) — supports migration from Wazuh 4.14; it does not by itself establish how long 4.14 receives security maintenance.

Owner preference is to avoid a heavy all-in-one install and use a lighter supported option. The 4.14.11 Manager-only/no-Indexer/no-Dashboard/no-Filebeat arrangement is a version-compatible candidate for the existing 4.x adapter and local alert-file reader. It is not proven to fit the current host/guest: official 4.14 docs publish no tested Manager-only resource floor, and the reviewed sources do not establish 4.14's maintenance duration. Do not describe it as low-resource or supported for a defined term until verified. Do not mix 4.x and 5.x instructions, install an unsupported release, or install before the exact guest OS/architecture, resource headroom, isolation, repository/signatures, and scoped live approval are verified. If no supported Manager-only fit exists, record the resource tradeoff and request approval before changing architecture or provisioning.
