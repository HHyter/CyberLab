# CyberLab Manager — Architecture Overview

The canonical system design is `docs/02-architecture.md`; the canonical repository and layer design is `docs/architecture/project-structure.md`. This file summarizes those specifications and the observed local lab context. It does not define a separate architecture.

## Target application

CyberLab Manager is a modular monolith. React/TypeScript/Vite/Tailwind communicates with FastAPI through REST under `/api/v1` and an authenticated WebSocket. FastAPI endpoints call services; services coordinate repositories, integrations, transactions, and internal events. SQLAlchemy 2 with Psycopg 3 persists to PostgreSQL through Alembic migrations. SQLite is a read-only legacy migration source. A bounded in-process worker handles collection. VMware, VirtualBox, and Wazuh integrations are behind typed adapters.

Backend technical layers and frontend feature ownership are specified in `docs/architecture/project-structure.md`. No application directory scaffolding is created before its approved milestone needs it.

## Business modules

The complete scope remains in `docs/01-product.md` and `docs/05-ui.md`:

1. Dashboard and host resource monitoring.
2. User management, login, and server-enforced RBAC.
3. VMware and VirtualBox inventory and VM lifecycle management.
4. Asset management, groups, tags, and network inventory/topology.
5. Wazuh agents, security alerts, and alert triage.
6. Incident workflow, assignment, comments, history, and security policies.
7. Per-user real-time notifications.
8. Manually authorized simulation tracking with evidence correlation.
9. Append-only audit logging and CSV reporting.

Do not represent a VM as powered off when its state is unknown. Do not call every alert an attack. Registered VM removal affects inventory only and never deletes VM disks.

## Security integration direction

The target Wazuh flow is host-initiated, authenticated, read-only collection with SSH host-key verification and a least-privilege account. Persist normalized alerts and checkpoints transactionally before notifying clients. Do not expose the backend to guest networks, grant broad root access, or make automatic destructive responses.

The current MVP includes an inbound bearer-token push endpoint. It is a legacy implementation detail, not the target integration contract. `docs/wazuh-ingest.md` is labeled accordingly; its network exposure instructions are not approved for use. The API contract remains defined by `docs/04-api.md`.

## Lab network facts and unresolved topology

The supplied topology records Windows Host-only networks at `192.168.250.1/24` and `192.168.184.1/24`. Kali is shown at `192.168.250.10`; Ubuntu/Wazuh at `192.168.184.10`; CentOS at `192.168.184.20`. Guest addresses are diagram/config values unless verified directly in a guest.

Metasploitable2 is inconsistent across the supplied documents: `docs/02-architecture.md` specifies an isolated segment at `192.168.200.10` with no gateway, while the image and `infrastructure/network-topology.md` show VMnet1 at `192.168.184.30`. This requires a user decision before lab setup. No route, adapter, NAT, firewall, or VM configuration is changed by this documentation.

Internet/Wi-Fi is the Windows Host uplink. Never bridge a vulnerable guest to the physical network. The two host-only networks have no direct route in the observed design. Kali-to-target connectivity requires an explicitly approved, isolated plan and verified no-forwarding boundary.

## Observed local implementation

The repository currently contains an earlier MVP using FastAPI/Python and React/Vite JavaScript. It has not yet been migrated to the target architecture. `PROGRESS.md` records environment versions, implemented behavior, test limitations, and unresolved issues. Treat observed implementation details as status, not as an alternate target design.
