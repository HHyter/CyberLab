/goal Implement and verify CyberLab M04–M06 overnight using the supplied ticket backlog, preserving all existing data and user work.

1. Read AGENTS.md and repository roadmap, reconcile all 32 proposed tickets with actual approved scope. Record differences; stop affected work on material unresolved conflicts. Inspect Git status, Python/Node environments, existing tests and migrations. Do not overwrite user work.
2. Verify BUG-M03-001 and M03 acceptance. If human-only acceptance is pending, do not claim it passed. Continue only independent safe work or isolated implementation against verified contracts; document dependencies.
3. Execute M04 then M05 then M06 in dependency order. For each ticket inspect code, implement minimal complete solution, test positive and negative paths, review security, update documentation and backlog. Use existing architecture; no unrelated infrastructure or M07+ scope.
4. Gates: M04 requires adapter contracts, secure runner, mocked lifecycle/discovery, M03 regression. M05 requires isolated migration with distinct roles, data preservation, persistent inventory/jobs, concurrency/recovery, RBAC/audit and regression. M06 requires lint/typecheck/tests/build, actual API integration in approved isolated environment, authentication/RBAC and workflow checks. Never equate mock tests with host acceptance.
5. Follow README safety constraints. No real VM power changes, existing application DB writes/migrations, administrator credential requests during unattended execution, host security changes, destructive Git or remote push. Never bypass approvals or weaken tests. Stop affected operation, record blocker, continue independent safe tasks. Avoid unsafe automatic retries.
6. Update docs/reports/overnight after each ticket with actual commands, results, files, decisions and blockers. No fabricated results. Run final regression and review diff/security. Mark VERIFIED only with evidence; ACCEPTED is human-only.
7. Produce OVERNIGHT-HANDOVER.md with all ticket statuses, test counts and exit codes, migration revisions, security checks, changed files, exact PowerShell startup and approved migration commands, backup/rollback considerations, manual VM and frontend checks, remaining blockers and readiness for next milestone. Do not claim completion if work remains.

Begin with preflight and backlog reconciliation. Prioritize verified correctness over ticket count.

## V2 mandatory execution addendum
Read docs/tickets/AUTONOMOUS-POLICY.md. Apply ticket-specific recovery and scenario assertions. Fix safe user configuration mistakes without interrupting; record in RECOVERY-LOG.md. Persist checkpoints and resume safely. Never conceal material failures. Before stopping, update handover and next eligible ticket.
