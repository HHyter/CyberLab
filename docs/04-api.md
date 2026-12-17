# REST and event contract
> CyberLab API target contract. Product endpoints outside the active vertical slice remain planned; the M03 surface below describes implemented routes only.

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
| /incidents,/incidents/{id} | GET POST PATCH | read/analyst writes |
| /incidents/{id}/alerts,/comments,/transition | POST | analyst |
| /incidents/{id}/history | GET | read |
| /policies,/policies/{id} | GET POST PATCH DELETE | admin |
| /notifications | GET | own |
| /notifications/{id}/read,/notifications/read-all | POST | own |
| /notification-preferences | GET PATCH | own |
| /scenarios,/scenarios/{id} | GET POST PATCH | read/analyst writes |
| /simulations,/simulations/{id} | GET POST | read/analyst writes |
| /simulations/{id}/start,/finish,/cancel,/alerts | POST | analyst |
| /audit-logs | GET | admin |
| /reports/{kind}.csv | GET | admin/operator/analyst |
Admin inherits all. Viewer reads non-sensitive inventory and summaries; raw log access analyst/admin only. Operator cannot change security triage. Enforce ownership of notifications and sessions.
VM action returns 202 {operation_id,status:"pending"}; job status queried separately. Prevent concurrent action per VM; graceful stop only, timeout fails without forced poweroff. Register body {hypervisor_id,identifier,name,group_id?}; identifier validated against approved inventory. Incident transition {to_status,reason,resolution?}. Alert filters severity, agent_id, rule_id, from, to, triage_status, source_ip. WebSocket /ws/events authenticated via same-origin HttpOnly session cookie; validate Origin; event {type:"notification.created",id,occurred_at,data:{notification_id,alert_id,severity,message}}. No raw log broadcast. Reconnect with backoff and REST reconciliation. Use same-origin Vite proxy in dev.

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
| `/api/v1/audit-logs` | GET | `audit:read`; paginated authentication, user, and role audit records. |

The new React routes call these APIs; no automatic demo records are inserted. Validation errors return a safe `{code,message,request_id,details}` envelope without echoing credentials or rejected values. Other endpoint families in the contract table are planned and must not be represented as implemented. The legacy `/api/vms/{id}/actions` route is authenticated but returns 501 in M03; it does not invoke a hypervisor or simulate a VM state change.
