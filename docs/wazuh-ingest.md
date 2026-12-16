# Wazuh Ingestion — Legacy MVP Reference

> **Status: legacy and not an approved deployment guide.** This page records the existing MVP push endpoint and its payload only. Do not bind the backend to `0.0.0.0`, add a guest-network firewall rule, or execute the old VM setup instructions. `docs/06-security.md` forbids exposing the backend to guest networks. The target is a host-initiated, authenticated, read-only collector described in `docs/02-architecture.md` and `docs/07-detection.md`.

## Existing MVP endpoint

`POST /api/alerts/ingest` stores an event idempotently by `event_id`. The endpoint requires `Authorization: Bearer <CYBERLAB_INGEST_TOKEN>` and JSON content type. This is a description of current MVP behavior, not a change to the API contract or the approved target ingestion design.

Example payload:

```json
{
  "event_id": "wazuh-event-unique-id",
  "agent": "centos-web-01",
  "rule_id": "5710",
  "level": 10,
  "description": "Multiple authentication failures",
  "source_ip": "192.168.56.20",
  "timestamp": "2026-12-16T06:10:00Z"
}
```

The current endpoint requires `event_id`, `level`, and `description`. It rejects requests if the token is unset. The canonical future API contract remains `docs/04-api.md`; a migration from this legacy endpoint belongs to its approved alert-management milestone.

## Target integration

The backend collector initiates a read-only connection to the Wazuh alert source, verifies the SSH host key, and uses a dedicated least-privilege account. Do not grant broad root access, expose the backend to guest networks, or change Wazuh/VM/network configuration without explicit approval. Collector behavior is specified in `docs/07-detection.md`.
