# Demo script — CyberLab M11–M14 software review

## Purpose and safety

Demonstrate the implemented local software and distinguish it from live Wazuh evidence. The local UI uses the owner's `cyberlab` database. Do not create a notification, alert, incident, simulation session, VM job, asset, policy or report export during this walkthrough; several of those actions write application or audit data. Do not start or stop a real VM.

## Before the demo

1. Confirm PostgreSQL 18 is running on loopback and `cyberlab` is at Alembic revision `20261219_02`.
2. Start the local app with `powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1` if it is stopped.
3. Open `http://127.0.0.1:5173`. Sign in locally; never place credentials in slides, screenshots, logs or chat.
4. Keep `http://127.0.0.1:8000/docs` and `http://127.0.0.1:8000/api/v1/health` available for API/readiness reference.

## Walkthrough

1. **Dashboard:** explain that values come from the PostgreSQL-backed API. Empty security counts mean no live alerts were ingested; Unknown/stale values stay Unknown.
2. **Security pages:** show Agents, Alerts, Incidents, Policies and Audit navigation. The alert detail view uses the safe allowlisted endpoint; incident history shows actor and UTC time, and linked alerts navigate to the exact alert filter. Audit supports actor/action/result/time filters. Explain role checks are enforced by the server. Current production security-event tables remain empty; do not imply Wazuh is connected.
3. **Notifications:** show the center/preferences only if an existing account has rows. The application currently has no production notification rows. Describe the bounded authenticated WebSocket and REST reconciliation, and state that the measured 10-event latency is an isolated fixture result, not a Wazuh SLA.
4. **Simulations:** show the fixed “Manual evidence review” catalog entry. A simulation session is only an operator-recorded metadata workflow; it does not execute commands, attack a guest or change VM state. Do not create a session in `cyberlab` during this demo.
5. **Reports:** explain allowed CSV types, server-side role checks, formula escaping and 5,000-row cap. Do not trigger an export in the live DB because successful exports append an audit row.
6. **Virtual machines:** show read-only inventory and observed state. Do not click Start/Stop/Resume/Suspend. No VMware or VirtualBox VM was running at the latest read-only host check.
7. **API and quality evidence:** show health and route availability. Cite the backend/frontend commands and results in `TEST-RESULTS.md`; all fixture workflows run against `cyberlab_test` disposable schemas.
8. **Limitations:** Wazuh service/source, guest OS/network verification, genuine alert-to-toast, browser accessibility and owner end-to-end acceptance remain pending. No M07–M10 or M11–M14 owner acceptance is inferred.

No authenticated browser screenshot was captured in the current session because the approved window-control operation failed before viewing the page. Do not insert simulated or reconstructed screenshots; capture sanitized screenshots only during owner-operated browser review.

## Optional isolated fixture demonstration

For an engineering review, run from `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_m07_security_postgres.py::test_notification_fixture_commit_to_websocket_latency_sample -s -q
```

This creates and removes a random test schema under `cyberlab_test`. The printed timing explicitly says `source=fixture; not-live-Wazuh`. Never run the fixture against `DATABASE_URL` or copy its rows into `cyberlab`.

## Closeout

Stop only the tracked local CyberLab services with `powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1` when they are no longer needed. Record owner feedback separately; do not mark a milestone accepted based on this demo script.
