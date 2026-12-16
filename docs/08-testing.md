# Test and acceptance plan
> CyberLab Specification v2.0. These acceptance cases remain in force; test infrastructure is introduced only in its approved milestone.

pytest unit/integration with temp SQLite and fake adapters; Vitest/React Testing Library; npm build; optional Playwright. No live VM operations in default suite. Manual authorized smoke tests separate.
| ID | Test | Expected |
|---|---|---|
| T01 | login valid/invalid/disabled | session or generic rejection |
| T02 | no session / viewer mutation | 401/403 |
| T03 | CSRF / foreign Origin | rejected |
| T04 | user CRUD / duplicate username | validation/conflict |
| T05 | inventory both adapters | four configured entries, real state or unknown |
| T06 | fake start/stop/restart | correct fixed argv, job transitions |
| T07 | malicious identifier/path | rejected before subprocess |
| T08 | timeout/missing executable | failed job, backend responsive |
| T09 | concurrent action | conflict |
| T10 | unregister | inventory only, disk untouched |
| T11 | group/network CRUD | FK and IP uniqueness validation |
| T12 | metrics | real host samples, bounded history |
| T13 | Wazuh JSON fixture | correct normalized alert |
| T14 | duplicate/rotation/partial line | no duplicates or silent loss |
| T15 | collector disconnect | degraded status, retry |
| T16 | policy match | one incident per alert |
| T17 | notification ownership | no cross-user access |
| T18 | WebSocket reconnect | recover missed unread alerts |
| T19 | incident transitions | invalid rejected, history recorded |
| T20 | simulation correlation | unrelated alerts not auto-linked |
| T21 | CSV | filtered, formula-safe |
| T22 | audit | actor/action/result persisted |
| T23 | restart backend | data survives |
| T24 | frontend build | passes |
| T25 | bootstrap settings / health | non-loopback host and invalid port rejected before listen; `/api/v1/health` returns only `{"status":"ok"}` over loopback without initializing the local database |
| L01 | approved real VM start/stop each platform | verified observed state |
| L02 | isolated Kali SSH test | real Wazuh alert + toast |
| L03 | analyst incident workflow | resolved/closed with audit |
| L04 | isolation | no route to outside from test network |
Record actual date, environment, expected/actual, pass/fail, evidence path. Targets normal API <2s, notification <=15s after Wazuh alert; report sample count and measured values. Do not mark pending tests passed.
