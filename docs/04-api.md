# REST and event contract
> CyberLab API contract. The route matrix includes implemented M03–M12 endpoints; remaining roadmap routes are specified separately.

Base path là `/api/v1`; dùng JSON và UTC ISO8601. Public `GET /health` chỉ trả `{"status":"ok"}`, không lộ host, mode, paths hoặc secrets. List response có dạng `{items,total,page,page_size}`, mặc định 20 và tối đa 100; sort/filter phải allowlist. Error có dạng `{code,message,request_id,details?}`; dùng 401 khi chưa xác thực, 403 khi thiếu quyền, 404 khi không tồn tại, 409 khi conflict, 422 khi validation lỗi và 503 khi dependency unavailable. Không để lộ paths/secrets trong lỗi. OpenAPI được sinh từ typed schemas.
| Route | Methods | Permission |
|---|---|---|
| /health | GET | public minimal |
| /auth/login | POST | public rate limited |
| /auth/logout,/auth/password | POST | authenticated |
| /auth/me | GET | authenticated |
| /users, /users/{id} | GET POST PATCH | admin |
| /users/{id}/reset-password | POST | admin |
| /roles,/permissions | GET | admin |
| /hypervisors | GET | read |
| /hypervisors/{id}/sync | POST | operator |
| /vms, /vms/{id} | GET POST PATCH DELETE | read/operator writes |
| /vms/{id}/start,/stop,/restart | POST | operator |
| /vms/{id}/status,/operations | GET | read |
| /operations/{id} | GET | read |
| /groups,/tags,/networks,/interfaces,/ip-addresses | GET POST PATCH DELETE | read/operator writes |
| /monitoring/host,/monitoring/history | GET | read |
| /security/agents | GET | read |
| /security/agents/{id} | PATCH | analyst |
| /security/alerts,/security/alerts/{id} | GET | read |
| /security/alerts/{id} | PATCH | analyst triage only |
  | /incidents | GET | Optional exact filter `incident_id` (positive signed 32-bit integer); `incidents:manage` receives the full incident page; `security:summary:read` receives only id, title, priority, status and timestamps |
| /incidents | POST | `incidents:manage` |
| /incidents/{id} | GET PATCH | `incidents:manage`; GET returns full detail, PATCH updates allowlisted metadata |
| /incidents/{id}/alerts,/comments,/transition | POST | analyst |
| /incidents/{id}/history | GET | read |
| /policies,/policies/{id} | GET POST PATCH DELETE | admin |
| /notifications | GET | `notifications:own`; stable pagination and unread count for current user only |
| /notifications/{id}/read,/notifications/read-all | POST | `notifications:own` + CSRF/Origin; own rows only; idempotent |
| /notification-preferences | GET PATCH | `notifications:own`; defaults `low` and sound off, applies to future notifications |
| /api/v1/scenarios,/api/v1/scenarios/{id} | GET POST PATCH | `security:summary:read`; changes require `simulations:manage` + CSRF |
| /api/v1/simulations,/api/v1/simulations/{id} | GET POST | read is summary-scoped/own-session; creation requires `simulations:manage` + CSRF |
| /api/v1/simulations/{id}/start,/finish,/cancel,/alerts | POST | `simulations:manage` + CSRF; metadata only, never invokes a VM or command |
| /audit-logs | GET | admin |
| /api/v1/reports/{kind}.csv | GET | `reports:export` plus report-specific read permission |
Admin inherits all. Viewer reads non-sensitive inventory and summaries; raw log access analyst/admin only. Operator cannot change security triage. Enforce ownership of notifications and sessions.
VM action returns 202 {operation_id,status:"pending"}; job status queried separately. Prevent concurrent action per VM; graceful stop only, timeout fails without forced poweroff. Register body {hypervisor_id,identifier,name,group_id?}; identifier validated against approved inventory. Incident transition {to_status,reason,resolution?}. Alert filters severity, agent_id, rule_id, from, to, triage_status, source_ip. WebSocket `/ws/events` requires the same-origin HttpOnly session cookie and allowed Origin; session and permission are revalidated at heartbeat and before every event. Event `{type:"notification.created",id,occurred_at,data:{notification_id,incident_id,alert_id,severity,message}}` contains sanitized text only. Connection counts and per-client queues are bounded. REST is the durable source of truth; the browser reconnects with backoff and reconciles paginated history/unread count. `read-all` updates only rows at or below its statement high-water mark. Use same-origin Vite WebSocket proxy in development.

`GET /api/v1/security/alerts` accepts exact allowlisted filters positive `alert_id`, `severity`, positive `agent_id`, `rule_id`, `source_ip`, `triage_status`, and inclusive `from`/`to` RFC3339 timestamps with an explicit UTC offset. Time filters apply to source `event_at`; records without a known event time do not match a time range. New clients should use `triage_status`; `status` remains a compatibility alias. Invalid IDs/IPs, naive timestamps, conflicting status aliases, and reversed time ranges return 422. `GET /api/v1/security/alerts/{id}` returns the same allowlisted safe alert schema as the list and requires `security:raw:read`; raw JSON/digests are never returned.

CSV export supports `assets` (`search`, `asset_type`), `alerts` (`severity`, `triage_status`, `from`, `to`) and `incidents` (`status`) only. Every export is capped at 5,000 rows, emits fixed allowlisted columns and uses a static timestamped filename. Spreadsheet formula prefixes, including control/space-prefix cases, are escaped. `alerts` additionally requires `security:raw:read`; `incidents` requires `security:summary:read`; all exports require `reports:export`. Successful exports append a sanitized `report.export` audit record. Raw Wazuh payloads and digest fields are excluded.

Simulation endpoints persist manual experiment metadata only. A planned session identifies two distinct inventory VMs; state transitions are audited and never dispatch VM jobs. Result values remain nullable/unknown unless recorded with an explicit evidence source. Alert association is manual and stores a reviewer reason; it does not infer causality. Session lists are owner-scoped except for `simulations:manage` roles. No endpoint or UI action runs an attack payload.

`PATCH /incidents/{id}` updates only the allowlisted metadata fields `title`, `description`, and `priority`; at least one field is required. It increments the incident version and appends audit/history. It cannot change status, actor, assignee, alert evidence, or delete an incident; those use their dedicated contracts.

The incident list has two permission-filtered response schemas. `security:summary:read` receives a safe summary only and cannot request detail, comments, assignment, history or alert associations. `incidents:manage` receives the full page and may use the analyst workflow. The frontend does not request assignees or incident detail for summary-only users.

## Implemented M03 routes

| Route | Methods | Access and behavior |
|---|---|---|
| `/api/v1/health` | GET | Public liveness only; `{"status":"ok"}` and no database connection. |
| `/api/v1/auth/login` | POST | Public, allowed Origin required, rate limited; sets HttpOnly/SameSite session cookie and returns CSRF token. |
| `/api/v1/auth/logout` | POST | Authenticated session + Origin + CSRF; revokes server session and clears cookie; 204. |
| `/api/v1/auth/me` | GET | Authenticated profile and effective permission codes. |
| `/api/v1/auth/password` | POST | Authenticated + CSRF; verifies current password, hashes new password, revokes sessions. |
| `/api/v1/dashboard` | GET | `inventory:read`; counts from PostgreSQL and measurements from this Windows host. Stored VM state may be stale. |
| `/api/v1/users` | GET, POST | `users:manage`; paginated read/create; password is never returned. |
| `/api/v1/users/{id}` | PATCH, DELETE | `users:manage` + CSRF; update profile/role/status; DELETE is soft-disable and revokes sessions. |
| `/api/v1/roles`, `/api/v1/permissions` | GET | `roles:read`; seeded role-permission matrix. |
| `/api/v1/roles/{id}` | PATCH | `roles:manage` + CSRF; update a non-admin role's permission codes; built-in admin role is immutable. |
| `/api/v1/audit-logs` | GET | `audit:read`; paginated audit records with exact `actor_id`, `action`, `entity_type`, and `result` filters plus inclusive timezone-aware RFC3339 `from`/`to` filters on `created_at`. |

## Implemented M04 routes

| Route | Methods | Access and behavior |
|---|---|---|
| `/api/v1/hypervisors` | GET | `inventory:read`; bounded provider detection and current read-only inventory. Returns availability, version, capabilities, timestamps, raw and normalized state, completeness, and sanitized error codes. It omits executable paths, VMX paths, and command output. |
| `/api/v1/hypervisors/{provider}/{external_id}/actions` | POST | `vm:operate` + Origin/CSRF; accepts `start`, `graceful_shutdown`, `suspend`, or `resume`. Targets only a fresh inventory identity, serializes operations per VM, and reports `accepted` separately from verified `completed`. Forced shutdown is unsupported. |

Provider errors use stable codes such as `provider_missing`, `provider_timeout`, `invalid_transition`, and `provider_action_failed`; public messages omit host paths and CLI output. VMware state rules are conservative: `vmrun list` confirms running; a validated VMX reference to an existing in-directory `.vmss` file confirms suspended; a complete validated listing plus a VM directory without `.lck` or suspend markers supports stopped. A lock, invalid/missing checkpoint, incomplete scan, invalid VMX identity, or unreadable directory remains unknown. These rules never classify a VM as stopped solely because it is absent from the running list. The local Workstation REST API is not configured, so paused remains unknown unless `vmrun` positively lists the VM as running. See [local provider configuration and smoke checks](10-operations.md#local-hypervisor-providers).

## Implemented M05 routes

| Route | Methods | Access and behavior |
|---|---|---|
| `/api/v1/inventory/vms` | GET | `inventory:read`; paginated VM records with allowlisted provider/state/stale/search/sort filters, `unlinked_only=true`, and linked asset summary. |
| `/api/v1/inventory/vms/{vm_id}` | GET | `inventory:read`; stored observation and managed metadata. |
| `/api/v1/inventory/vms/{vm_id}/metadata` | PATCH | `inventory:manage` + CSRF; only allowlisted display label, OS, criticality, resources and owner fields. |
| `/api/v1/inventory/sync` | POST | `inventory:sync` + CSRF; read-only adapter scan persisted as sync runs; incomplete providers never mark unseen VMs stale. |
| `/api/v1/inventory/assets` | GET, POST | Read uses `inventory:read`; manual create uses `inventory:manage` + CSRF and requires hostname or IP; supports paginated search by name/hostname/IP and IPv4/IPv6. |
| `/api/v1/inventory/assets/{asset_id}` | GET, PATCH, DELETE | GET uses `inventory:read`; updates/archive use `inventory:manage` + CSRF. GET includes the optional linked VM summary; DELETE soft-archives and retains the row. |
| `/api/v1/inventory/vms/{vm_id}/asset` | POST | `inventory:manage` + CSRF; creates and links an asset atomically. VM name is the default asset name; unknown guest hostname/IP remain null. |
| `/api/v1/inventory/vms/{vm_id}/asset/{asset_id}` | POST | `inventory:manage` + CSRF; explicit one-to-one link, no hostname auto-match. |
| `/api/v1/inventory/vms/{vm_id}/asset` | DELETE | `inventory:manage` + CSRF; unlink junction only; VM and asset remain. |
| `/api/v1/jobs` | GET | `jobs:read`; paginated durable job history with allowlisted status and `vm_id` filters. |
| `/api/v1/jobs/{job_id}` | GET | `jobs:read`; state and sanitized result. |
| `/api/v1/jobs/vms/{vm_id}` | POST | `vm:operate` + CSRF; requires a fresh compatible observation/capability, persists job, returns 202; optional `Idempotency-Key`. |
| `/api/v1/jobs/{job_id}/cancel` | POST | `vm:operate` + CSRF; queued jobs only; cancellation before dispatch. |
| `/api/v1/audit-logs` | GET | `audit:read`; page, exact `actor_id`, action, entity type and result filters; inclusive RFC3339 `from`/`to` filters require a UTC offset and apply to `created_at`. Naive timestamps, reversed ranges and invalid actor IDs return 422. No credential, raw command output or host path fields are returned. |
| `/api/v1/dashboard` | GET | `inventory:read`; counts persisted M05 VM observations, stale/unknown counts, existing alert totals, and current Windows host measurements. |
| `/api/v1/monitoring/host` | GET | `inventory:read`; current host CPU/memory/storage measurements plus the same PostgreSQL VM inventory used by Overview and Virtual machines. Null configured resources remain unknown; configured allocation is separate from running allocation and actual host utilization. |

`AssetDetailRead.linked_vm` carries provider availability, stable provider identifier, observed state/freshness, capabilities, known OS and configured CPU/RAM/storage. It contains no guest data unless the provider or operator has reliably supplied it. The VM-to-Asset relationship is always explicit; no hostname/IP matching is performed. Asset lifecycle buttons use `POST /api/v1/jobs/vms/{vm_id}` and the existing authorization, confirmation, durable-job, freshness, concurrency and audit path. No asset association is required for an otherwise authorized VM lifecycle operation.

Migration `20261218_01` supports VM-derived assets with unknown hostname/IP. The project owner separately approved it; after passing isolated PostgreSQL tests and a verified local backup, it was applied to `cyberlab` and verified at Alembic head. Existing application table row counts were preserved and runtime privileges were rechecked. Real SQLite import remains separate and unapproved.

Job states are `queued`, `running`, `succeeded`, `failed`, `cancelled` and `uncertain`. After the final read-only provider discovery and executable resolution, the worker validates the actor's active status and current `vm:operate` permission, job claim/lease, and fresh persisted/provider state immediately before the CLI runner. No database session is held across provider I/O. Each job is dispatched at most once. Expired leases and post-dispatch ambiguity become `uncertain`; no automatic replay or forced power-off occurs. Job worker and periodic inventory reconciliation remain disabled unless explicitly enabled in local environment after the application migration is approved and applied.

The React routes added in M06 call these APIs; no automatic demo records are inserted. Validation errors return a safe `{code,message,request_id,details}` envelope without echoing credentials or rejected values. Other endpoint families in the contract table are planned and must not be represented as implemented. The legacy `/api/vms/{id}/actions` route remains separate from the new durable job API.
