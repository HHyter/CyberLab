# CyberLab Manager

**Design and Implementation of a Multi-Hypervisor Management System with Integrated Security Monitoring and Attack Detection.**

CyberLab Manager is a monorepo project for managing a VMware Workstation and VirtualBox lab, monitoring security with Wazuh, and tracking alerts, incidents, assets, notifications, audit records, simulations, and reports. Operational data must come from the actual approved integrations; test fixtures are labeled and isolated.

## Architecture

The approved target is a modular monolith with a layered FastAPI backend and a React/TypeScript hybrid feature-based frontend. It uses SQLAlchemy 2, Pydantic, Alembic, PostgreSQL with Psycopg 3, Vite, and Tailwind CSS, with REST under /api/v1 and the documented WebSocket channel. PostgreSQL is the primary application database; SQLite is retained only as a read-only legacy migration source. The canonical directory responsibilities are in docs/architecture/project-structure.md; system architecture is in docs/02-architecture.md.

The repository includes the legacy MVP, the owner-accepted M03 authentication baseline, and M04–M06 hypervisor, inventory, asset, job and UI slices. The project owner accepted M04–M06 on 2026-12-18. PostgreSQL runtime uses a restricted `cyberlab_app` role and a separate `cyberlab_migrator` role for explicit Alembic changes; the previous SQLite file is retained as read-only migration input. Revisions `20261217_03` and `20261218_01` were separately approved and applied to `cyberlab`. Existing SQLite records are not imported automatically, and sample fixtures are used only inside isolated tests. M07 has not started.

## Working rules

1. Read AGENTS.md, PROMPT.md, TASKS.md, PROGRESS.md and the relevant docs before a milestone.
2. From M03 onward, implement approved user workflows end-to-end across persistence, backend, frontend, security, tests and operating instructions. State scope, changed files, tasks and acceptance criteria first.
3. Do not alter agreed business requirements, API contracts, database schema or real infrastructure without explicit approval.
4. Run applicable checks and report actual PASS, FAIL, and NOT RUN results.
5. Update TASKS.md, PROGRESS.md and CHANGELOG.md; stop for user acceptance before the next milestone.
6. Use the milestone branch names in PROMPT.md. Merge to main only after user acceptance; never rewrite remote history.

## Documentation

- docs/architecture/project-structure.md — repository tree and layer responsibilities.
- docs/01-product.md — business scope and workflows.
- docs/02-architecture.md — target system architecture and observed infrastructure.
- docs/03-database.md — approved database schema.
- docs/04-api.md — REST and WebSocket contract.
- docs/05-ui.md — UI pages and behavior.
- docs/06-security.md — threat model and controls.
- docs/07-detection.md — Wazuh, collector, and authorized lab workflows.
- docs/08-testing.md — acceptance and regression plan.
- docs/09-roadmap.md — Milestones 00–14 and exit criteria.
- docs/10-operations.md — local setup and operations.

## Local development

Làm theo hướng dẫn Windows riêng tại [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md) và [docs/10-operations.md](docs/10-operations.md). Migration trên test DB phải pass trước; migration vào `cyberlab` cần phê duyệt riêng. Bootstrap Admin sau migration app, rồi chạy `scripts/start.ps1`; frontend/API chỉ bind loopback. Worker M05 mặc định tắt. Dừng bằng `scripts/stop.ps1`. Credential local nằm trong `backend/.env` ignored. Không mở API local ra guest network hoặc bridge VM dễ tổn thương ra mạng vật lý.

## GitHub

Project remote: https://github.com/HHyter/CyberLab.git. Keep secrets, local databases, VM inventories, machine paths, and private credentials out of staged files. Remote and local history must be reconciled without force push. See PROMPT.md for branch and commit conventions.
