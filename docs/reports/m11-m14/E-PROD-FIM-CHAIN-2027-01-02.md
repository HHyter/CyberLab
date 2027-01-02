# Bằng chứng production Wazuh → Incident — 2027-01-02

## Phạm vi và điều kiện an toàn

- Chỉ dùng database production đã guard là `cyberlab/public`, role runtime `cyberlab_app`, kết nối loopback. Không chạy migration hoặc import SQLite.
- Owner đã phê duyệt skip lịch sử source cũ và dùng một benign FIM event mới. Bind mount được owner bật ở chế độ `ro`; file nguồn không bị sửa.
- Collector được dừng an toàn trước cursor recovery. Read-only preflight trả `READY`; `--apply` rechecked guards và đặt checkpoint tại EOF mới nhất khi source tăng thêm. Existing 9,087 alert rows và 2 quarantine rows được giữ nguyên; không import lịch sử.
- Collector được bật lại qua `scripts/enable-production-wazuh-collector.ps1 -Enable`. Guard xác nhận đúng DB/runtime/loopback, API health `ok`, Collector flag `true`. Không restart Frontend.

## Live assertions

| Requirement / test | Expected result | Actual result and evidence | Status |
|---|---|---|---|
| M07-R1 / WZ-01: source visibility | SFTP exposes the exact Manager alert directory read-only | Mount unit active for this boot; `findmnt` showed `ro` and the expected source/target. Boot auto-start remains disabled by design. | PASS |
| M07-R2 / WZ-02: cursor recovery | Rebaseline to verified EOF without deleting rows or replaying history | Preflight `READY`; guarded `--apply` passed at the newer EOF after source growth. Existing alerts/quarantine were preserved; no history import. Dashboard later reported a healthy checkpoint. | PASS |
| M07-R3 / WZ-03: genuine Windows FIM | One approved benign marker yields a real Wazuh Agent alert | One marker was created in the approved monitored directory and retained. Production Alert **9095** appeared as `File added to the system`, rule `554`, level `5` / medium, Agent `cyberlab-windows-host`; event time 21:32:38 local, ingest 21:32:41. | PASS |
| M10-R1 / INC-01: one-event auto incident | The matching alert creates one incident linked to that alert | Production Incident **#3** is open, `auto_created`, description references Alert 9095, and its detail links to Alert **#9095**. | PASS |
| M11-R1 / NOT-01: recipient notification | Eligible Admin receives a persisted incident notification | Notification panel showed the new “A security incident is ready for review” item at 21:32:41 with unread count 3. It was left unread. | PASS |
| M12-R1 / DASH-01: current dashboard | Dashboard reflects live Wazuh and incident totals | Dashboard showed 9,095 recorded events, healthy Collector checkpoint, 3 open incidents, 5 VMs and 5 linked assets. | PASS |
| M12-R2 / CSV-01: filtered alerts export | Export includes the live FIM alert and excludes raw JSON | Downloaded production Security Alerts CSV (Security event + medium): 43 rows, Alert 9095 present, columns limited to normalized fields; no `raw_json` column. `report.export` succeeded. | PASS |
| M12-R3 / CSV-02: incidents export | Export includes the auto-created incident | Downloaded production Incidents CSV: 3 rows and Incident #3 present. Export schema does not contain a linked-alert ID; the Alert 9095 relationship is verified in the incident UI. | PASS with limitation |
| M14-R1 / AUD-01: incident and export audit | Automated incident creation and CSV export are auditable | Audit UI showed successful `security.incident.auto_create` for Incident #3 and successful `report.export` events for both CSV downloads. Policy update audit entries bracket the short enabled window. | PASS |
| M10-R2 / POL-01: policy containment | Temporary global threshold policy is disabled after the one event | `owner-approved-one-shot-fim-validation-20261227` was enabled at minimum level 5 with auto-incident during the approved event window, then disabled immediately after Alert 9095. Refresh confirmed it disabled; the other policy also remained disabled. | PASS |

The level-5 policy applies to every newly ingested alert at level 5 or above while enabled. During this short window, the new FIM alert was the only observed level-5-or-higher event; surrounding Manager login/session alerts were level 3. The policy is disabled now and Collector remains enabled.

## Limits and remaining acceptance

- No alert history was imported. The existing Manager `alerts.json` and source records were not modified or deleted.
- The incident CSV has no alert-link column; association was checked in the production Incident detail.
- This benign FIM event is not a Kali-to-target simulation and is not evidence of target isolation or attack detection.
- Kali and Metasploitable2 still lack a verified shared isolated network; guest egress isolation and genuine target event correlation remain **NOT RUN/BLOCKED**. Exact Narrator speech text and owner acceptance remain open. M07–M14 is **NOT READY FOR ACCEPTANCE**; M03–M06 remain **ACCEPTED**; M15 remains unopened.
- No VM power state, host network, firewall, Wazuh version, database schema or migration was changed in this event-chain verification.
