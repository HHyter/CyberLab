# M12 UI coverage matrix

The route inventory below maps the existing vertical-slice UI to implemented API contracts. Counts and operational observations come from PostgreSQL/host APIs; fixture data is confined to tests.

| Route | Page / API source | UI role gate | Current software evidence | Remaining acceptance |
|---|---|---|---|---|
| `/dashboard` | Overview; `/api/v1/dashboard`, host monitoring | `inventory:read`; dashboard summary omits audit activity without its permission | Existing M05 resource/inventory regression and full 153-test suite + 13 subtests | Browser visual check |
| `/security/agents` | Agent inventory; `/api/v1/security/agents`, `/api/v1/security/status` | `security:summary:read`; mapping requires `agents:manage` | Security API RBAC, mapping and source freshness tests; frontend loading-state assertions | Real Wazuh sync is live-gated |
| `/alerts` | Alert triage/detail; `/api/v1/security/alerts`, `/api/v1/security/alerts/{id}` | `security:raw:read`; writes require `alerts:triage` | Filter/time/IP validation, safe-detail allowlist/404/RBAC, raw-payload exclusion, triage and conflict tests; frontend accessible-dialog/query assertions | Live evidence/UAT is not fabricated |
| `/incidents` | Incident workflow; `/api/v1/incidents` | Summary-only list for `security:summary:read`; full workflow requires `incidents:manage` | PostgreSQL lifecycle, invalid transition, assignment/comment/link, actor/timezone, exact alert-filter navigation, audit and authorization tests; UI API-contract assertions | Browser analyst/operator matrix |
| `/policies` | Policy admin; `/api/v1/policies` | `policies:manage` | Threshold and unknown-level PostgreSQL tests; actual UI uses API and requires confirmation before disabling | Browser interaction check |
| `/audit` | Audit history; `/api/v1/audit-logs` | `audit:read` | Actor/action/entity/result/inclusive UTC range filters, pagination, sanitized details and immutable backend records pass isolated tests | Browser filter/navigation check |
| `/simulations` | Manual scenario/session/evidence page; `/api/v1/scenarios`, `/api/v1/simulations`, `/api/v1/vms` | Summary read; mutations require `simulations:manage` | Two PostgreSQL simulation tests, including concurrent target exclusion; frontend confirms metadata-only actions, explicit UTC timestamps, Unknown preservation, and match method/reason | Browser role and responsive check; no real VM action was made |
| `/reports` | CSV download; `/api/v1/reports/{kind}.csv` | `reports:export` plus each report's read permission | PostgreSQL filter, role, row cap, formula-injection, Unicode/multiline CSV and audit test; frontend route/abort/single-flight assertions | Browser file download check |

## Shared integration safeguards

- App shell checks session state and server permissions; API routes remain authoritative.
- Existing REST clients use same-origin cookies, bounded timeouts, and abort signals on unmount; notification WebSocket reconnect is bounded and reconciles durable REST state.
- Security list and simulation states preserve stale/unknown values. Unknown detection/latency is rendered as “Unknown”, never zero.
- Simulation actions write metadata only. There is no VM lifecycle request or shell/attack executor in the page.
- CSV output is bounded to 5,000 rows, uses fixed columns and static filenames, omits raw JSON/hashes/credentials, and escapes spreadsheet formulas.

## M12-001 traceability result

- No second client/domain module was added; new UI is in the existing `features/security` and `features/reports` trees.
- API paths in the new pages match OpenAPI route implementations and are exercised through PostgreSQL integration tests where the workflow writes data.
- Existing `/dashboard`, `/vms`, `/assets`, provider and job pages were left intact.
- Current workspace after the M12-008 simulation timeline correction: frontend suite 51/51, full typecheck, lint and 1,618-module production build PASS. The earlier extracted r5 candidate had 50/50 tests and a 1,617-module build. No browser acceptance is inferred from these checks.
- Chrome and Node are installed, but the execution platform rejected an isolated headless/CDP process launch before it started. Computer Use returned Chrome but `activate_window` failed twice, including after refreshing window enumeration. No browser interaction or accessibility-tree check ran; actual visual, keyboard and screen-reader acceptance remains unverified. See `M12-ACCEPTANCE.md`.
