# Product requirements
> CyberLab Specification v2.0. This file remains the source of truth for business scope and acceptance; M00 preserves its requirements.

Actors: Admin (all), Operator (VM lifecycle/assets), Analyst (alerts/incidents/simulations), Viewer (read only). Admin manages accounts and roles; no public signup.
## Modules and priority
| Module | MVP | Later |
|---|---|---|
| Auth | login/logout, me, change password | refresh rotation, session UI |
| Users | create/list/edit/disable/reset | advanced filters |
| RBAC | four seeded roles, server permissions | custom roles |
| Hypervisors | list, health, inventory sync | edit approved paths |
| VMs | register/list/edit/unregister, start/stop/restart/status | snapshots/suspend |
| Assets | groups CRUD, criticality, owner, tags | catalogs |
| Network | inventory CRUD, IP validation, topology | live network changes excluded |
| Monitoring | host CPU/RAM/disk, history | thresholds/network metrics |
| Agents | sync/list/link/status | group administration |
| Alerts | ingest/list/filter/detail/ack/false positive | advanced correlation |
| Incidents | create/link/assign/comment/transition | attachments |
| Policies | severity threshold, enabled flag | compound rules |
| Notifications | unread/read, WebSocket toast | email/Telegram |
| Audit | append-only list/filter | export advanced |
| Reports | CSV assets/alerts/incidents | PDF |
| Simulations | scenario catalog, start/end session, link alerts, latency | Suricata and web lab |
## Workflows
VM registration stores inventory only; unregister never deletes physical VM. Operator requests action; job pending/running/succeeded/failed; refresh observed state; audit. Alerts immutable source payload, triage status new/acknowledged/false_positive. Incident open -> investigating -> resolved -> closed; resolved/closed -> open with reason; assignment to active analyst/admin; resolve requires resolution; close requires resolved. Link multiple alerts; no duplicate link. Policy creates at most one automatic incident per qualifying alert. Simulation planned -> running -> completed/cancelled; one active session per target for MVP; match evidence by time, target and source when available, manual review if ambiguous. Do not label all alerts as attacks.

Automatic incident-created notifications are persisted only for active Admin and Analyst accounts, the roles responsible for incident triage and management. Each recipient's minimum-severity preference applies independently. Operator and Viewer accounts do not receive incident-triage notifications; notification APIs and realtime events remain scoped to the authenticated recipient and contain sanitized text only.
## Acceptance
Two hypervisors, four registered VMs, real start/stop on both platforms, real Wazuh alert from authorized Kali test, persistent notification and incident, RBAC enforcement, audit, CSV. Target notification <=15s after Wazuh alert, normal API <2s; measure, not promise.
