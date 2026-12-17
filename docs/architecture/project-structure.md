# CyberLab Manager — Project Structure

**Specification:** v2.0

**Status:** Target architecture for review. The current MVP has not yet been migrated to this structure.

This document is the canonical source for repository layout and layer responsibilities. It aligns with the user-approved technology choices: Python, FastAPI, SQLAlchemy 2, Pydantic, Alembic, PostgreSQL with Psycopg 3, React, TypeScript, Vite, and Tailwind CSS. It does not change the API contract in `docs/04-api.md` or the business requirements. SQLite is a read-only legacy migration source, not the application database.

## Target repository tree

Directories and files are introduced only when their milestone needs them. M00 creates this document; it does not create empty application scaffolding.

```text
CyberLab/
├── .editorconfig
├── .gitattributes
├── .gitignore
├── AGENTS.md
├── CHANGELOG.md
├── PROMPT.md
├── README.md
├── TASKS.md
├── PROGRESS.md
├── backend/
│   ├── .env.example
│   ├── README.md
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── migrations/
│   ├── tests/
│   └── app/
│       ├── main.py
│       ├── lifespan.py
│       ├── api/
│       │   └── v1/
│       │       └── endpoints/
│       ├── core/
│       ├── database/
│       ├── models/
│       ├── schemas/
│       ├── repositories/
│       ├── services/
│       ├── integrations/
│       ├── middleware/
│       ├── events/
│       ├── realtime/
│       ├── workers/
│       └── utils/
├── frontend/
│   ├── .env.example
│   ├── README.md
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── public/
│   ├── tests/
│   └── src/
│       ├── App.tsx
│       ├── main.tsx
│       ├── assets/
│       ├── components/
│       ├── features/
│       ├── pages/
│       ├── layouts/
│       ├── routes/
│       ├── hooks/
│       ├── context/
│       ├── store/
│       ├── services/
│       ├── providers/
│       ├── utils/
│       ├── types/
│       ├── constants/
│       ├── styles/
│       └── config/
├── config/
├── docs/
│   └── architecture/
│       └── project-structure.md
├── infrastructure/
└── scripts/
```

Backend and frontend own separate dependencies, environment samples, local setup instructions, and test suites. Backend secrets stay in backend-local environment files and are never exposed through Vite variables. Frontend environment variables may contain public build-time settings only; never credentials.

## Backend layers

| Path | Responsibility | Must not do |
|---|---|---|
| `app/api/v1/endpoints/` | Parse HTTP input, apply request-level dependencies, call services, map results to documented responses. | Contain SQL, provider command execution, or domain workflows. |
| `app/schemas/` | Pydantic request/response validation and serialization. | Define ORM persistence or access the database. |
| `app/services/` | Coordinate use cases, authorization decisions that require domain context, transactions, policies, and internal events. | Know FastAPI request objects or implement SQL queries. |
| `app/repositories/` | Encapsulate SQLAlchemy queries and persistence behind small interfaces. | Call hypervisor CLIs, Wazuh, or WebSocket clients. |
| `app/models/` | Define SQLAlchemy entities and relationships from `docs/03-database.md`. | Duplicate API response schemas. |
| `app/database/` | Engine, session lifecycle, connection settings, and database dependencies. | Contain business rules or migration history. |
| `migrations/` | Alembic configuration and versioned schema migrations. | Be edited as an alternative source of schema truth. |
| `app/integrations/` | VMware, VirtualBox, Wazuh, and host metric adapters behind typed interfaces. | Accept arbitrary executable paths or unvalidated user commands. |
| `app/core/` | Validated settings, security primitives, shared errors, and structured logging setup. | Hold feature-specific workflows. |
| `app/middleware/` | Cross-cutting HTTP behavior such as request IDs and security headers. | Replace endpoint authorization or business validation. |
| `app/events/` | Typed internal event definitions and in-process dispatch contracts. | Become a separate broker service in the MVP. |
| `app/realtime/` | Authenticated WebSocket transport and connection lifecycle. | Broadcast before database commit or send raw log payloads. |
| `app/workers/` | Bounded background work such as the single collector worker. | Launch duplicate unbounded schedulers or shell commands. |
| `app/utils/` | Small technical helpers with no domain ownership. | Become a general store for business logic. |
| `app/lifespan.py` | Startup/shutdown wiring for database, workers, and internal resources. | Hide feature behavior inside import-time side effects. |
| `app/main.py` | Construct the FastAPI application and mount middleware and routers. | Contain feature workflows or persistence logic. |
| `tests/` | Backend unit/integration tests using a dedicated PostgreSQL test database and fake integrations by default. | Operate real VMs or connect to the application database in the default automated suite. |

### Dependency direction

```text
HTTP endpoint → service → repository interface → database/model
                       └→ integration interface → provider adapter
                       └→ internal event → notification/realtime worker
```

Repositories and adapters are supplied to services through dependency injection. Services own use-case ordering and transaction boundaries. Event listeners publish realtime messages only after persistence commits. The deployment remains one modular FastAPI process with bounded workers; no microservices or external message broker are introduced for the MVP.

## Frontend hybrid feature structure

The top-level `src/` directories contain shared technical building blocks. Each business feature owns its domain-specific presentation and client behavior under `src/features/<feature>/`; route-level pages compose features and do not become feature implementations.

| Path | Responsibility |
|---|---|
| `src/features/` | Domain modules such as auth, users, hypervisors, VMs, assets, networks, monitoring, agents, alerts, incidents, policies, notifications, audit, reports, and simulations. Add a feature directory only when implemented. |
| `src/pages/` | Route-level composition of feature components and shared layout. |
| `src/components/` | Reusable domain-neutral controls, tables, dialogs, form fields, status badges, and feedback states. |
| `src/layouts/` | Application shell, navigation, and responsive page frames. |
| `src/routes/` | Route definitions, guards, and route metadata. |
| `src/services/` | Central REST client and a single shared WebSocket connection manager. |
| `src/providers/` | Application-wide provider composition, including TanStack Query. |
| `src/hooks/` | Shared hooks that do not belong to one business feature. |
| `src/context/` | Narrow React context for cross-tree UI concerns. |
| `src/store/` | Small client-only state using Zustand when component/provider state is insufficient. |
| `src/types/`, `src/config/`, `src/constants/`, `src/utils/` | Shared types and technical configuration, constants, and helpers. |
| `src/assets/`, `src/styles/`, `public/` | Bundled assets, global/theme styles, and static public files. |
| `tests/` | Vitest and React Testing Library tests; browser tests may be added when justified. |

TanStack Query owns server state and cache invalidation. Local component state owns short-lived form and view state. Zustand is reserved for client-only state that must be shared. Do not mirror API records in several stores. UI text is English; error, loading, empty, and permission states must be explicit.

## Domain mapping

This mapping organizes the existing requirements without changing their behavior, API payloads, or schema.

| Business domain | API contract | Backend service/repository/model scope | Frontend feature/page scope |
|---|---|---|---|
| Auth, users, roles, permissions | `/api/v1/auth`, `/api/v1/users`, `/api/v1/roles`, `/api/v1/permissions` | Session and identity services; user/role/permission repositories and models. | `features/auth`, `features/users`, `features/roles`; Login, Users, and Roles pages. |
| Hypervisors and VMs | `/api/v1/hypervisors`, `/api/v1/vms`, `/api/v1/operations` | Inventory and lifecycle services; hypervisor/VM repositories; VMware and VirtualBox adapters. | `features/hypervisors`, `features/vms`; Hypervisors, VM list, and VM detail pages. |
| Assets and network inventory | `/api/v1/groups`, `/api/v1/tags`, `/api/v1/networks`, `/api/v1/interfaces`, `/api/v1/ip-addresses` | Asset/network validation services and repositories. | `features/assets`, `features/networks`; Assets and Networks pages. |
| Monitoring and agents | `/api/v1/monitoring`, `/api/v1/security/agents` | Host metrics and agent status services; approved read-only integrations. | `features/monitoring`, `features/agents`; Overview, Monitoring, and Agents pages. |
| Alerts and incidents | `/api/v1/security/alerts`, `/api/v1/incidents` | Alert normalization/triage and incident workflow services; transaction-aware repositories. | `features/alerts`, `features/incidents`; Alerts and Incidents pages. |
| Policies and notifications | `/api/v1/policies`, `/api/v1/notifications`, `/api/v1/notification-preferences`, `/ws/events` | Policy evaluation, notification persistence, internal events, and WebSocket delivery. | `features/policies`, `features/notifications`; Policies and Notifications views. |
| Audit, reports, simulations | `/api/v1/audit-logs`, `/api/v1/reports`, `/api/v1/scenarios`, `/api/v1/simulations` | Append-only audit writes, filtered CSV export, and manually authorized simulation tracking. | `features/audit`, `features/reports`, `features/simulations`; corresponding pages. |

Endpoint names, permissions, HTTP methods, response shapes, and WebSocket events remain governed by `docs/04-api.md`. Entity fields, constraints, and relationships remain governed by `docs/03-database.md`.

## Naming and coding conventions

- Python modules and functions use `snake_case`; classes use `PascalCase`; constants use `UPPER_SNAKE_CASE`; add type annotations to public service, repository, adapter, and schema interfaces.
- React components and page modules use `PascalCase.tsx`; hooks use `useCamelCase`; variables and functions use `camelCase`; TypeScript types use `PascalCase`.
- API and database names keep the snake_case fields already defined by the API and schema specifications. The frontend API client performs any explicit transport mapping; components do not silently rename fields.
- Keep imports pointed inward toward domain/application contracts. Feature code must not import another feature's private implementation; share a component or service only through an explicit public entry point.
- Keep one domain rule in one service/feature. Use dependency injection for integrations and test doubles. Avoid generic frameworks and empty files that do not support a current milestone.

## Standardization decisions and unresolved items

- `docs/02-architecture.md` is the system architecture source; this document is the repository layout source. The legacy MVP diagram is reference material, not a second target architecture.
- The canonical migration directory is `backend/migrations/`. PostgreSQL is the primary database; SQLite is retained as read-only migration input. The schema is specified in `docs/03-database.md`.
- The current source uses JavaScript and a route-oriented MVP layout. Migration to TypeScript and the target layers/features happens only in approved implementation milestones.
- The old `POST /api/alerts/ingest` push guide describes current MVP behavior. It is marked legacy because the target Wazuh design in `docs/02-architecture.md`, `docs/06-security.md`, and `docs/07-detection.md` uses host-initiated read-only collection and forbids exposing the backend to guest networks. No API or network setting is changed here.
- Metasploitable2 is listed as `192.168.200.10` on an isolated VMware segment in `docs/02-architecture.md`, while the supplied topology/config lists `192.168.184.30` on VMnet1. This remains an explicit infrastructure decision for the user; M00 does not alter either value.
- The local workspace originally had no Git history. The GitHub remote has its own README commit, so it cannot be safely pushed from an unrelated local history. See `TASKS.md` and `PROGRESS.md`; no history is rewritten.
