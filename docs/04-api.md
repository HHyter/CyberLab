# REST and event contract
> CyberLab Specification v2.0. This is the authoritative API contract and is unchanged by M00.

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
