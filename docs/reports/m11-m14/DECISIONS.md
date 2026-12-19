# Execution decisions — M11–M14

| ID | Decision | Evidence / rationale | State |
|---|---|---|---|
| D11-01 | Reuse M10 durable per-user notification intent; deliver only after commit; REST remains recovery authority | Existing schema and passing isolation regressions; no cross-user fallback | Implemented |
| D11-02 | Treat fixture latency separately from live Wazuh alert-to-toast target | 10 `cyberlab_test` events measured p50 13.25 ms, p95/max 54.35 ms; output is labeled `not-live-Wazuh` | Verified fixture only |
| D12-01 | Keep simulation flows metadata-only and human-recorded | No shell/VM executor; explicit manual alert correlation and nullable unknown result | Implemented |
| D12-02 | Export allowlisted CSV only, maximum 5,000 rows, formula-safe with sanitized audit | PostgreSQL tests pass; output omits raw JSON/hash/credentials | Verified in tests |
| D12-03 | M12A Prometheus/Grafana remains a proposed roadmap item after M12 | 16 GiB host baseline is not a representative co-load benchmark; no exporters/services installed | Proposal only |
| D12-04 | Reconcile audit UI and REST filters with additive read-only filters | Owner directed autonomous resolution of blocked work. Added exact `actor_id` and inclusive timezone-aware `from`/`to` filters on `created_at`; kept existing action/entity/result filters. No schema migration or live data write. | Implemented and verified in isolated PostgreSQL; M12-004 VERIFIED |
| D13-01 | Use sequential tests and a 2 GiB free-RAM floor; preserve Defender/user processes | Host had 6.17 GiB before final targeted tests and 5.79 GiB after read-only checks; no user process stopped except the tracked CyberLab app for its approved refresh | Applied |
| D14-01 | Apply M11/M12 additive migrations after backup when owner directed resolving blockers | Backup verified; `db_migrate --target app` validated known ancestor/revision, migration owner and runtime least privilege; row counts preserved | Completed 2026-12-19 at `20261219_02` |
| D14-02 | Restart only tracked CyberLab backend/frontend to load current routes and release Vite/esbuild lock | PID files matched tracked app processes; `scripts/stop.ps1`, workspace `npm ci`, then `scripts/start.ps1` succeeded | Completed |
| D14-03 | Do not publish Git changes in this handover | No reviewed/staged exact file set or Git publication authorization; branch ancestry is preserved | Pending owner review |
| D14-04 | No synthetic live security event, no real VM power operation, no M15 | No genuine Wazuh source/guest approval; read-only host check found zero running VMs | Enforced |

M03–M06 remain accepted. M07–M10 and M11–M14 owner acceptance remain pending.
