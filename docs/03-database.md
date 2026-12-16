# Database specification
> CyberLab Specification v2.0. The schema and constraints in this file are unchanged by M00 and remain authoritative.

SQLite foreign_keys ON, WAL, migrations Alembic, UTC timestamps, integer PK unless stated. All mutable entities created_at/updated_at. Index FK, status and timestamps. U=unique, FK=foreign key. Use transactions for incident/notification creation. MVP schema below; later tables explicitly deferred.
| Table | Fields (in addition to id/timestamps) |
|---|---|
| users | username U, password_hash, display_name, role_id FK, active |
| roles | name U |
| permissions | code U |
| role_permissions | role_id FK, permission_id FK, composite U |
| sessions | user_id FK, token_hash U, expires_at, revoked_at |
| hypervisors | name U, kind, executable_path, enabled |
| vm_groups | name U, description |
| virtual_machines | hypervisor_id FK, identifier, name, group_id FK nullable, owner_id FK nullable, os_type, criticality, ram_mb, cpu_cores, disk_gb, observed_status, observed_at; U(hypervisor_id,identifier) |
| tags | name U |
| vm_tags | vm_id FK, tag_id FK, composite U |
| vm_operations | vm_id FK, user_id FK, action, status, error, started_at, finished_at |
| networks | name U, cidr, kind, gateway nullable |
| network_interfaces | vm_id FK, network_id FK, name |
| ip_addresses | interface_id FK, network_id FK, address; U(network_id,address) |
| resource_metrics | sampled_at, cpu_pct, ram_pct, disk_pct, disk_path |
| security_agents | manager_key, external_id, vm_id FK nullable, name, status, last_seen; U(manager_key,external_id) |
| security_alerts | manager_key, external_id, agent_id FK nullable, rule_id, rule_level, severity, description, source_ip nullable, target_ip nullable, event_at, ingested_at, raw_json, triage_status; U(manager_key,external_id) |
| incidents | title, description, priority, status, assignee_id FK nullable, creator_id FK nullable, auto_alert_id FK nullable U, resolution, resolved_at, closed_at |
| incident_alerts | incident_id FK, alert_id FK, composite U |
| incident_comments | incident_id FK, user_id FK, body |
| incident_history | incident_id FK, actor_id FK nullable, from_status, to_status, reason |
| security_policies | name U, min_rule_level, enabled, auto_incident |
| notifications | user_id FK, alert_id FK nullable, incident_id FK nullable, kind, message, read_at nullable |
| audit_logs | actor_id FK nullable, action, entity_type, entity_id, result, details_json, request_id |
| system_settings | key U, value_json (no secrets) |
| attack_scenarios | code U, title, description, expected_signal, enabled |
| simulation_sessions | scenario_id FK, user_id FK, source_vm_id FK, target_vm_id FK, status, started_at, ended_at |
| simulation_alerts | session_id FK, alert_id FK, match_method, composite U |
| simulation_results | session_id FK U, detected, detection_latency_ms nullable, notification_latency_ms nullable, notes |
| notification_preferences | user_id FK U, min_severity, sound_enabled |
Deferred: incident_evidence attachments, multi-role user_roles (MVP one role). Collector checkpoint in system_settings, commit with ingested batch. Restrict deletes for audit references; disable users and archive referenced assets. Raw alerts immutable, only triage editable. Retention configurable; no silent deletion.
```mermaid
erDiagram
 ROLES ||--o{ USERS : grants
 HYPERVISORS ||--o{ VIRTUAL_MACHINES : manages
 VM_GROUPS ||--o{ VIRTUAL_MACHINES : groups
 VIRTUAL_MACHINES ||--o{ VM_OPERATIONS : records
 VIRTUAL_MACHINES ||--o{ SECURITY_AGENTS : monitors
 SECURITY_AGENTS ||--o{ SECURITY_ALERTS : generates
 INCIDENTS ||--o{ INCIDENT_ALERTS : links
 SECURITY_ALERTS ||--o{ INCIDENT_ALERTS : links
 INCIDENTS ||--o{ INCIDENT_COMMENTS : contains
 ATTACK_SCENARIOS ||--o{ SIMULATION_SESSIONS : defines
 SIMULATION_SESSIONS ||--o{ SIMULATION_ALERTS : correlates
 SECURITY_ALERTS ||--o{ SIMULATION_ALERTS : evidence
 USERS ||--o{ NOTIFICATIONS : receives
```
