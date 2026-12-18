# Autonomous execution policy — v2

Read with AGENTS.md and approved roadmap. This policy does not override security, sandbox, approvals or higher-priority repository instructions.

## Recovery loop
1. Capture sanitized error, command, exit code and context. Inspect current working directory, interpreter, dependencies, config and relevant code.
2. Identify root cause; distinguish user configuration, code, dependency, infrastructure and authorization failures.
3. Apply smallest safe reversible fix within repository scope. Correct unambiguous user mistakes quietly, without blame or routine questions. Preserve user work and secret values.
4. Run targeted verification and regression; record evidence in RECOVERY-LOG.md. Resume original ticket.
5. After three unsuccessful distinct approaches, record blocker and continue independent work. Do not loop on identical commands or suppress failures.

## Authority boundaries
Allowed: source fixes, tests, nonsecret project configuration, existing package-manager dependency repair, isolated fixtures, read-only host discovery. Do not alter real database, real VM state, host security, credentials, global installation or unrelated files without required approval. Never bypass sandbox, weaken tests or silently broaden privileges. Do not hide material errors or data loss. No automatic retry of ambiguous external mutations.

## Scheduling and resume
Reconcile actual roadmap before implementation. Maintain one active writer per shared file; parallelize only independent tests or modules. Prioritize critical path and verified P0 functionality. Save progress after every ticket and recovery. On resume inspect Git diff, last evidence and current state; do not repeat completed mutations. Human-only gates remain pending; isolated downstream work may proceed only against verified contracts. Never claim ACCEPTED without human review.

## Evidence
Each ticket records actual files, commands, exit codes, test counts, failures/skips, root cause, decisions, rollback limits and next action. No fabricated metrics. Report material blockers and security issues prominently in handover.
