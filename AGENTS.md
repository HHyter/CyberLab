# CyberLab Manager — Coding Agent Rules

These rules apply to every agent working in this repository. The user’s milestone approval and the documents below define the active scope.

## Source of truth

- Read `README.md`, `PROMPT.md`, `TASKS.md`, `PROGRESS.md`, and all Markdown specifications under `docs/` before changing files.
- `docs/01-product.md` owns business requirements; `docs/03-database.md` owns the database schema; `docs/04-api.md` owns REST and WebSocket contracts; `docs/06-security.md` owns security controls; `docs/09-roadmap.md` owns milestone order and exit criteria.
- `docs/architecture/project-structure.md` is the canonical repository and layer structure. `docs/02-architecture.md` is the canonical system architecture.
- If two canonical specifications disagree about business behavior, API, schema, or actual infrastructure, record the conflict and ask the user before changing either requirement.

## Approved technology and deployment

- Monorepo; modular monolith deployment.
- Backend: Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic, PostgreSQL, Psycopg 3.
- Frontend: React, TypeScript, Vite, Tailwind CSS. Recharts is used for charts where required by the approved UI specification.
- Backend architecture: technical layers with API endpoints, schemas, services, repositories, models/database, integrations, events, realtime, workers, middleware, core, and utilities.
- Frontend architecture: shared technical directories plus domain features; route pages compose features.
- Use REST under `/api/v1` and the documented WebSocket contract. Do not add microservices, Kubernetes, Kafka, RabbitMQ, cloud dependencies, Wazuh Indexer, or Proxmox to the MVP without approval.
- Prefer installed Python 3.14 only after dependency compatibility is verified; otherwise report the need for Python 3.12 or 3.13. Do not install dependencies or system software without explicit approval.

## Architecture and implementation rules

- Follow `docs/architecture/project-structure.md`; create a directory when an approved milestone first needs it. Do not generate empty scaffolding or placeholder implementations.
- Endpoints handle HTTP, schemas validate and serialize, services coordinate business rules, repositories own database access, integrations implement typed adapters, and workers/events/realtime have separate responsibilities.
- Use dependency injection and fake adapters in automated tests. Keep database access out of endpoints and feature business logic out of generic UI pages.
- Keep SQLAlchemy models and Pydantic schemas separate. Use Alembic migrations in `backend/migrations/`; never silently change `docs/03-database.md`.
- PostgreSQL is the primary application database. Use `DATABASE_URL` and Psycopg 3; bind database connections to loopback for the local MVP. SQLite is legacy migration input only and must be opened read-only by migration tooling.
- Never run application migrations or legacy imports against a real/local dataset without explicit user approval. Automated PostgreSQL tests use a dedicated test database and must refuse any database not explicitly identified as a test database.
- Runtime connections use a dedicated non-superuser role with table-scoped DML grants; it cannot create databases/schemas or update/delete audit records. Explicit app migrations use the separate `MIGRATION_DATABASE_URL` role. Each Alembic revision grants only the runtime DML needed for its tables; do not add broad default grants. Automated tests use only `TEST_DATABASE_URL`. Never place real database credentials in source, samples, process output, or Git history.
- Use typed interfaces, UTC timestamps, validated inputs, pagination, allowlisted filters/sorts, and centralized safe errors. Protected routes enforce server-side RBAC.
- Never invent VM status, alerts, metrics, or test results. Test/demo fixtures must be labeled and isolated from live records.

## Security and infrastructure boundaries

- Never hardcode credentials or commit `.env`, keys, local databases, local VM inventories, or machine-specific paths. Review all staged files before commit or push.
- Do not accept arbitrary commands, use `shell=True`, trust user-supplied executable paths, or expose VM disk operations. Use fixed approved executables, argument arrays, timeouts, bounded output, and per-VM locking.
- Do not expose the backend to guest networks. The target Wazuh collector is host-initiated and read-only with verified SSH host keys and least privilege.
- Do not change host networking, firewall, VM configuration, or operate real VMs; do not run attack/security simulations without explicit user approval. Never bridge a vulnerable VM to the physical network.
- Do not push to or rewrite GitHub history when local and remote histories differ. Keep each milestone on its named feature branch; merge to `main` only after user acceptance.

## Frontend and language

- Application UI and source identifiers use English. Explain work and write project documentation in Vietnamese unless the user asks otherwise.
- Keep the UI accessible, responsive, and explicit about loading, errors, empty states, permissions, stale data, and demo data. Do not show fake live KPIs or inferred attack paths.

## Milestone workflow

1. Read the active milestone requirements and inspect repository state, dependencies, and relevant code.
2. Before implementation, list scope, files, tasks, and measurable acceptance criteria in Vietnamese.
3. From M03 onward, deliver product milestones as end-to-end vertical slices. Connect each required workflow across database schema/migration, SQLAlchemy model, repository, service, REST API, frontend page/components, real API client, validation/error handling, authorization, automated tests, and run/test instructions. Do not mark a slice complete while a required layer is a placeholder or disconnected.
4. Add persistence layers when a feature needs stored data; otherwise state why they do not apply. Test PostgreSQL-dependent behavior on PostgreSQL, never a SQLite substitute.
5. Use fixtures only inside isolated automated tests. Never present fixture/demo data as a completed live workflow or report a test as PASS without running it.
6. Implement only the user-approved milestone. Preserve existing working source and user changes.
7. Run applicable tests, lint, type checks, and build. Clearly mark each as PASS, FAIL, BLOCKED, or NOT RUN with its command and result. Do not install missing tools unless approved.
8. Review the change for secrets, unsafe paths/commands, API/schema drift, and scope creep.
9. Update `TASKS.md`, `PROGRESS.md`, and `CHANGELOG.md` with verified facts.
10. Report files, behavior, checks, blockers, and manual review steps. Stop and wait for user acceptance before the next milestone.

## Git workflow

- Default branch: `main`. Use the milestone branch names in `PROMPT.md` and `TASKS.md`; do all milestone work on its named feature branch.
- Before each milestone, inspect `git status`, current branch, `origin`, remote refs/history, and GitHub authentication. If the remote already has history and the local milestone branch is unborn, base that branch on the existing remote history while preserving the working tree. Stop if reconciliation would overwrite files or require rewriting history.
- Configure `user.name` and `user.email` in this repository only. If the email is missing, ask the user for an address; do not infer or publish it in project documentation.
- If GitHub CLI is needed and absent, install it only with the user's authorization. Use `gh auth login --web` for authentication; never ask the user to paste a password, access token, or device code into chat. The user completes the browser flow.
- After applicable checks pass, review all candidate files, run `git diff --check` and `git diff --cached --check`, stage only intended files, and inspect the complete staged diff for secrets, local paths, databases, VM inventory, generated output, API/schema drift, and scope creep.
- Commit each completed milestone using an English Conventional Commit message that describes the actual change. Push the named feature branch to `origin` for review; this does not authorize a merge.
- Never force-push or rewrite remote history. Merge to `main` only after user acceptance. If authentication, identity, history, or workspace permissions block Git writes, stop the Git operation and report the exact blocker; do not bypass it through another API.

# CyberLab Autonomous Development and Recovery Policy

## Primary objective

Deliver a complete, secure, stable, maintainable and demonstrably working CyberLab system within a compressed development timeline.

Prioritize working functionality and verified integration over superficial ticket completion.

## Autonomous execution

- Work autonomously within the approved project scope.
- Do not ask the human operator routine implementation questions.
- Inspect the repository before making assumptions.
- Resolve reasonable technical decisions using existing architecture and project conventions.
- Proactively identify missing dependencies, configuration errors, integration gaps and regressions.
- Complete related fixes necessary for the assigned ticket.
- Continue independent work when another task is blocked.

## Silent error recovery

Automatically diagnose and safely resolve recoverable errors, including errors caused by previous human configuration or operational mistakes.

Examples:
- Incorrect working directories.
- Incorrect executable paths.
- Wrong virtual environment selection.
- Missing project dependencies.
- Incorrect imports.
- Configuration inconsistencies.
- Invalid non-sensitive environment settings.
- Migration validation defects.
- API contract mismatches.
- Frontend integration errors.
- Build failures.
- Test failures.
- Service startup failures.

Do not interrupt the human operator for routine recoverable errors.

Record resolved errors in the technical execution log without requiring separate human intervention.

Never conceal material failures, security incidents, data loss or unresolved defects.

## Recovery workflow

When an error occurs:

1. Capture and inspect the error.
2. Identify the root cause.
3. Inspect related source code and configuration.
4. Determine the safest corrective action.
5. Implement the correction.
6. Run targeted verification.
7. Run relevant regression tests.
8. Review security and compatibility implications.
9. Record the resolution.
10. Resume the original ticket.

Do not repeatedly execute the same failing command without changing the diagnostic approach.

## Proactive quality assurance

- Inspect adjacent functionality for related defects.
- Add missing validation and error handling.
- Test edge cases and failure conditions.
- Verify compatibility with previously completed milestones.
- Check database permissions and migration safety.
- Check frontend and backend contract consistency.
- Verify that implemented functionality actually works.

Never remove functionality, weaken security, skip required tests or fabricate results merely to complete a ticket.

## Human intervention policy

Request human intervention only when necessary for:

- Administrator credentials.
- Missing secrets or access permissions.
- Destructive or irreversible operations.
- Existing application database changes requiring approval.
- Real virtual machine power-state changes.
- Major architectural changes outside approved scope.
- Unresolved critical security risks.
- External services requiring human authentication.

When intervention is required, document the blocker and continue independent safe work.

## Scope and safety

- Preserve existing application data.
- Preserve existing user changes.
- Preserve security boundaries.
- Do not bypass approval controls.
- Do not expose credentials.
- Do not disable security mechanisms.
- Do not modify unrelated host resources.
- Do not expand project scope without justification.

## Definition of Done

A ticket is complete only when:

- Implementation is functional.
- Required tests have actually passed.
- Relevant regressions have been checked.
- Security requirements are satisfied.
- Error handling is implemented.
- Documentation reflects actual behavior.
- Integration with dependent components is verified.
- Remaining limitations are explicitly documented.

## Continuous execution

Continue through the approved backlog without waiting for human confirmation after each ticket.

Automatically proceed to the next eligible ticket when its dependencies and acceptance gates are satisfied.

Maintain persistent progress reports so interrupted sessions can resume without repeating completed work.

Optimize for verified delivery speed, not merely the number of completed tickets.