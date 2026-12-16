# CyberLab Manager

**Design and Implementation of a Multi-Hypervisor Management System with Integrated Security Monitoring and Attack Detection.**

CyberLab Manager is a monorepo project for managing a VMware Workstation and VirtualBox lab, monitoring security with Wazuh, and tracking alerts, incidents, assets, notifications, audit records, simulations, and reports. Operational data must come from the actual approved integrations; test fixtures are labeled and isolated.

## Architecture

The approved target is a modular monolith with a layered FastAPI backend and a React/TypeScript hybrid feature-based frontend. It uses SQLAlchemy, Pydantic, Alembic, SQLite, Vite, and Tailwind CSS, with REST under /api/v1 and the documented WebSocket channel. The canonical directory responsibilities are in docs/architecture/project-structure.md; system architecture is in docs/02-architecture.md.

The current repository contains an earlier MVP. Documentation standardization does not migrate source code or create empty target directories. Source changes happen one approved milestone at a time.

## Working rules

1. Read AGENTS.md, PROMPT.md, TASKS.md, PROGRESS.md and the relevant docs before a milestone.
2. Implement only the milestone the user approved. State scope, changed files, tasks and acceptance criteria first.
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

Làm theo hướng dẫn Windows riêng tại [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md) và phần tổng quan ở [docs/10-operations.md](docs/10-operations.md). Cấu hình backend đặt trong `backend/.env`; frontend gọi API cùng origin qua Vite proxy tới `127.0.0.1`. Operator phải chủ động cài dependency. Không mở API local ra guest network hoặc bridge VM dễ tổn thương ra mạng vật lý.

## GitHub

Project remote: https://github.com/HHyter/CyberLab.git. Keep secrets, local databases, VM inventories, machine paths, and private credentials out of staged files. Remote and local history must be reconciled without force push. See PROMPT.md for branch and commit conventions.
