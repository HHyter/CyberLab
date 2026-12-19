# Scoped owner approval bundle — PENDING
Complete actual target, before-state, risk, backup/rollback, exact command/action, environment, expected output and expiry for EACH line. Owner approves or rejects individually; this template grants no permissions. Never include passwords/private keys. Completed one-time approvals cannot be reused.
| Gate | Proposed decision/action | Exact scope / evidence / rollback | Owner decision |
|---|---|---|---|
| Git checkpoint | Review the exact M07–M10 checkpoint and decide the publication boundary; staging/commit/push remain prohibited by the active M11–M14 goal | `docs/reports/m07-m10/GIT-CHECKPOINT.md` contains all 191 current worktree paths (29 modified, 162 untracked), HEAD `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`, `origin/main` `ea542de524a27b832b0d0b09d6425cf0a84c2565`, successful ancestor check, absent remote feature ref, 0 staged paths, clean `git diff --check` and final 382-file high-confidence scan with 0 matches. M07–M10 and M11–M14 share files; owner must choose an M07–M10-only patch-separated set or defer publication of the combined set. No Git mutation occurred. | PENDING — review only; publication needs a later explicit decision |
| M07 guest | Owner local console login, sanitized OS/resources/routes/listeners; separate approval for any restart | TBD | PENDING |
| M07 Manager | Exact supported version/OS, signature, capacity, services, source trust; plan rollback | TBD | PENDING |
| M08 isolation | Resolve Metasploitable topology and prove isolation; approve exact agent and one benign FIM path | TBD | PENDING |
| M09 source | Reader identity, host key/CA, path, bounded poll, database write scope | TBD | PENDING |
| DB real migration | Exact backup, observed revision/head, DDL/grants, maintenance window, restore plan | TBD | PENDING |
| M10/M11 UAT | Recipient-role decision, test actor, genuine alert/incident/notification writes, retention | TBD | PENDING |
| M12/M13 UAT | Exact fixture vs live, simulation metadata, approved owner actions and scope; no automated exploit | TBD | PENDING |
| M14 release | Candidate identity, sync/commit/push/deploy separately approved; stop conditions | TBD | PENDING |
