# Architecture
> CyberLab Specification v2.0. This file owns the system architecture; repository layout is defined in `docs/architecture/project-structure.md`.

React/TypeScript/Vite/Tailwind -> REST /api/v1 and authenticated WebSocket -> FastAPI API endpoints -> services -> repositories -> SQLAlchemy 2/Psycopg 3/PostgreSQL. PostgreSQL is the primary application database and uses Alembic migrations, JSONB and UTC timestamps. SQLite is read-only input to the explicitly invoked legacy data importer. Services call typed VMware/VirtualBox/Wazuh integrations through adapters. Local hypervisor adapters use a bounded shell-free command runner; discovery exposes sanitized observations and treats unconfirmed VMware state as unknown. Lifecycle requests are permission checked and audited. Internal events coordinate post-commit notifications and realtime delivery. This is a modular monolith: one backend deployment with bounded workers; no external message broker. Blocking subprocess/SSH work stays outside the async event loop. Persist before broadcasting; reconnect fetches missed notifications through REST.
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
## Historical and declared environment values
The following values came from earlier host survey and user-supplied topology documents. They are historical or declared inputs, not live measurements, and have not all been rechecked. Hypervisor executable paths, VMX paths, VM UUIDs, and other machine-specific identifiers belong in ignored per-host configuration; they are intentionally omitted from shared documentation.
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

The current MVP still uses an earlier Python/JavaScript layout. It is not the target architecture and is migrated incrementally after milestone approval. M04–M06 have added the inventory, asset association, host measurement, dashboard and durable-job API routes documented in `docs/04-api.md`.

Integration constraints: VMware `vmrun list` is authoritative for listed running VMs but omits enough information to classify every other VM by itself. The adapter validates the complete provider listing, canonical VMX path and identity before using local state artifacts: a referenced, existing `.vmss` checkpoint indicates suspended; any `.lck`, unreferenced checkpoint or probe ambiguity remains unknown; absence of suspend/lock artifacts in a validated VM directory supports stopped. VMware Workstation's REST API can report explicit power states, but the local REST service is not configured or enabled here. Paused state remains unknown unless a provider query confirms it. VirtualBox uses machine-readable `showvminfo`. Use fixed approved executable paths, argv arrays, timeouts, bounded output, and per-VM locks. Start/resume requests use the provider's GUI mode so the VM window is available to the interactive operator. Host metrics come from psutil; VM allocation is not actual guest utilization.

M04–M06 add connected slices on this architecture: provider adapters and the discovery API; PostgreSQL-backed hypervisor inventory, managed assets, explicit VM links, sync history and durable VM jobs; then React pages that call the real inventory/job APIs. The inventory reconciler is read-only, and the bounded job worker rechecks RBAC, claim/lease and state after final provider discovery and executable resolution, immediately before the local command runner. It does not hold a database session across provider I/O. Both workers are off by default and require an explicit local setting after migration. They do not use a message broker or create data when an adapter reports unavailable.

The current frontend remains an incremental JavaScript/JSX codebase. Its TypeScript compiler gate uses `allowJs`, `checkJs` and `strict` across all production `.js`/`.jsx` source, declarations and Vite configuration; test files run through the frontend test suite. This provides full-source static checking without claiming that application files have been converted to `.tsx`.
