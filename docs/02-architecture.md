# Architecture
> CyberLab Specification v2.0. This file owns the system architecture; repository layout is defined in `docs/architecture/project-structure.md`.

React/TypeScript/Vite/Tailwind -> REST /api/v1 and authenticated WebSocket -> FastAPI API endpoints -> services -> repositories -> SQLAlchemy 2/Psycopg 3/PostgreSQL. PostgreSQL is the primary application database and uses Alembic migrations, JSONB and UTC timestamps. SQLite is read-only input to the explicitly invoked legacy data importer. Services call typed VMware/VirtualBox/Wazuh integrations through adapters. Internal events coordinate post-commit notifications and realtime delivery. This is a modular monolith: one backend deployment with bounded workers; no external message broker. Blocking subprocess/SSH work stays outside the async event loop. Persist before broadcasting; reconnect fetches missed notifications through REST.
```mermaid
flowchart LR
 UI[React TypeScript UI] -->|REST /api/v1 and WebSocket| API[FastAPI endpoints]
 API --> S[Services]
 S --> R[Repositories]
 R --> M[SQLAlchemy models]
 M --> DB[(PostgreSQL via Psycopg 3)]
 S --> I[Typed integrations]
 I --> VM[VMware adapter]
 I --> VB[VirtualBox adapter]
 W[Wazuh Manager] -->|read-only source| C[Collector worker]
 C --> S
 S --> E[Internal events after commit]
 E --> N[Notification service]
 N --> API
```
## Actual environment
The previously surveyed host used an AMD Ryzen 5 6600H with 16 GB RAM and had approximately 132 GB free on its data drive. Hypervisor executable paths, VMX paths, VM UUIDs, and other machine-specific identifiers belong in ignored per-host configuration; they are intentionally omitted from shared documentation.
| VM | RAM | Network |
|---|---|---|
| Ubuntu 26.04 | 4GB | VMnet1 192.168.184.10; NAT |
| CentOS 8 EOL | 2GB | VMnet1 192.168.184.20; NAT disabled |
| Kali | 4GB | VBox host-only 192.168.250.10; NAT |
| Metasploitable2 | 512MB | isolated VMware LAN segment 192.168.200.10; no gateway |

**Unresolved topology conflict:** the supplied topology image and `infrastructure/network-topology.md` instead list Metasploitable2 at `192.168.184.30` on VMnet1. Keep the isolated-segment design as the security-preferred proposal, but obtain the user's decision before changing any VM configuration. Both values remain unverified inside the guest.

Windows host-only addresses .184.1 and .250.1. Kali cannot currently directly reach CentOS or Metasploitable2. For test use approved isolated shared network or VMware Kali on same LAN segment as dedicated target NIC; disable NAT during simulation, no IP forwarding; verify isolation. Never bridge vulnerable target to physical LAN. No automatic network changes. Wazuh OS compatibility and disk space unresolved; use supported LTS if needed. Run VM subsets; Kali freeze not conclusively resolved.
## Repository

The canonical target tree and ownership rules are in `docs/architecture/project-structure.md`. Backend migrations live in `backend/migrations/`; the database schema remains the one in `docs/03-database.md`. Backend and frontend maintain separate dependencies, environment samples, setup guides, and tests. Only add a target directory when an approved milestone needs it.

The current MVP still uses an earlier Python/JavaScript layout. It is not the target architecture and is migrated incrementally after milestone approval. The API contract remains in `docs/04-api.md`; this architecture update does not change endpoints or payloads.

Integration constraints remain: VMware inventory must distinguish not-running from unknown; a missing VM in `vmrun list` is not proof of power-off or suspension. VirtualBox uses machine-readable `showvminfo`. Use fixed approved executable paths, argv arrays, timeouts, bounded output, and per-VM locks. Host metrics come from psutil; VM allocation is not actual guest utilization.
