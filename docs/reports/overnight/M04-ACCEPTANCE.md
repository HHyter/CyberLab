# M04 — Hypervisor Integration acceptance report

**Software status:** VERIFIED. **Read-only real-host provider check:** PASS. **Real VM lifecycle acceptance:** NOT RUN. **Milestone acceptance:** ACCEPTED by the project owner on 2026-12-18.

## Scope and outcome

M04 adds typed VMware/VirtualBox adapters, bounded command execution, provider discovery, normalized observations, authenticated API access, and protected lifecycle operations. The existing React application now renders provider availability and inventory status in the VM page (delivered as part of M06). No real VM lifecycle command was issued.

| Requirement ID | Test Case ID | Expected result | Actual result / evidence | Status |
|---|---|---|---|---|
| M04-R01 | M04-T01 | Provider adapters use typed contracts; VMware stopped/suspended states require validated evidence and ambiguity remains unknown. | Regression suite covers listed-running, clean stopped evidence, referenced `.vmss`, lock markers, orphan/missing/unsafe checkpoint state, invalid UUID and incomplete provider inventory. | PASS |
| M04-R02 | M04-T02 | CLI calls use fixed argv, `shell=False`, validated absolute executable, bounded timeout/output, and safe errors. | Injection, option-like identifiers, path traversal, timeout, missing executable, nonzero exit, output cap, and redaction tests passed. | PASS |
| M04-R03 | M04-T03 | Provider detection reports availability and safe state evidence without installing software. | Post-fix read-only smoke reports VMware available with a complete inventory of 3: 2 `stopped` with no lock/suspend markers, 1 `unknown` with a VMware lock marker; VirtualBox available with 1 `stopped`. The provider response exposes no VM paths, names or identifiers in smoke output. | PASS for executable detection and read-only inventory |
| M04-R04 | M04-T04 | Discovery is authenticated, read-only, deduplicated, and preserves partial failures. | Existing API discovery, partial-provider, deduplication, authorization, PostgreSQL persistence and audit tests pass. The post-fix CLI smoke verifies three VMware observations (two stopped, one unknown due to lock marker). Authenticated UI refresh was not submitted because Chrome activation failed twice; see BUG-M04-002-T10 for the exact owner procedure. No VM lifecycle command was issued. | PASS for API/software discovery; authenticated post-fix UI refresh BLOCKED |
| M04-R05 | M04-T05 | Lifecycle operation validates permission, target, capability, state and result; action is audited. | Fake-provider positive/negative cases and PostgreSQL RBAC/audit cases pass. An unlinked VMware VM with fresh stopped observation can queue Start under `vm:operate`; viewer denial, dispatch authorization recheck and audit cases remain. Start/Resume use GUI mode. No real VM action was executed. | PASS for isolated software gate; real-host lifecycle NOT RUN |
| M04-R06 | M04-T06 | M03 regressions remain green; real host evidence is separately identified. | Latest full backend regression: 92 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Latest read-only host smoke and direct CLI checks detected both configured providers. | PASS for automated gate and read-only provider gate |
| M04-R07 | M04-T08-DISPATCH | Optional authorization callback runs after target/executable validation and immediately before the bounded CLI runner. | `test_vmware_and_virtualbox_build_fixed_lifecycle_arguments` asserts the callback event precedes the runner event for both adapters; no real executable was invoked. | PASS |

## Ticket status

| Ticket | Status | Evidence |
|---|---|---|
| M04-001 | VERIFIED | Typed contracts and missing/unsupported provider tests. |
| M04-002 | VERIFIED | Secure command runner input, timeout, output and shell-free execution tests. |
| M04-003 | VERIFIED | Explicit path, PATH, Windows Registry, standard folder, error handling and provider detection tests; real host executables detected. |
| M04-004 | VERIFIED | VMware parsing, configured identity/path boundary, lock/suspend evidence and conservative stopped-state tests; read-only host smoke found stopped observations and preserves Unknown for ambiguous evidence. |
| M04-005 | VERIFIED | VirtualBox UUID, machine-readable state, inaccessible/locked and CLI error tests; Start now explicitly requests GUI; read-only host inventory found one stopped record. |
| M04-006 | VERIFIED | Provider-native state mapping and conservative unknown behavior tests. |
| M04-007 | VERIFIED | Discovery aggregation, empty inventory, partial failure, deduplication and API authorization tests. |
| M04-008 | VERIFIED | Fake lifecycle, transition, timeout, duplicate and state-verification tests. |
| M04-009 | VERIFIED | PostgreSQL-backed RBAC, audit correlation and safe-error tests. |
| M04-010 | VERIFIED (software gate) | Full backend suite, lint, type check, compile and read-only host smoke passed; real lifecycle remains NOT RUN. The owner accepted M04 on 2026-12-18. |

## Verification results

- From `backend/`, `.venv\Scripts\python.exe -B -m pytest -q --tb=short` — **PASS**, current run 92 passed, zero failures/skips, 13 passing subtests, one Starlette/httpx deprecation warning.
- From `backend/`, `.venv\Scripts\python.exe -B -m pytest -q tests/test_m04_hypervisors.py tests/test_m05_inventory_postgres.py --tb=short` — **PASS**, 59 passed; one Starlette/httpx deprecation warning.
- `ruff check app tests migrations` — **PASS**.
- `mypy app tests/test_m04_hypervisors.py tests/test_m05_inventory_postgres.py` — **PASS**, 64 source files in the latest regression recheck.
- Python `compileall` using an external/ignored bytecode prefix — **PASS**.
- Read-only CLI verification — **PASS**: the configured absolute VMware `vmrun -T ws list` command exited 0 and reported zero running VMs; VirtualBox `VBoxManage --version` exited 0 and reported version 7.2.20.
- Post-fix read-only rerun — **PASS**: `python -B -m app.tools.hypervisor_smoke` found VMware available/complete with 3 observations (`stopped=2`, `unknown=1`; evidence `powered-off-no-lock-or-suspend-state=2`, `vmware-lock-marker-present=1`) and VirtualBox available/complete with 1 `stopped` observation. No VM names, IDs or paths were emitted; no lifecycle command ran and no power state changed.
- Post-fix focused regression — **PASS**: M04/M05 PostgreSQL and adapter suites, 59 passed. Full backend suite — 92 passed, zero failures/skips, 13 subtests, one deprecation warning. Frontend suite — 24 passed, strict typecheck, configured/full-source ESLint and production build passed.
- Discovery regression coverage — **PASS** for explicit path, PATH, simulated Windows Registry, standard install directory, inaccessible Registry keys, missing provider, and shell-free bounded execution.
- Historical browser provider refresh — **PASS before BUG-M04-002 fix**. Its persisted snapshot contains 2 available providers, 3 VMware VMs then reported `unknown`, 1 stopped VirtualBox VM and 8 sync runs. A later post-fix read-only host smoke found 2 VMware stopped and 1 unknown due to a lock marker. The authenticated application snapshot was not refreshed after the fix: Chrome activation failed twice in desktop automation. The current UI and Health API both return HTTP 200. Refresh providers in the authenticated UI to persist the corrected observations; this writes observation/audit data but does not operate VMs. No lifecycle action ran. Screen-reader review remains NOT RUN; see M06 report.

## Security findings and known issues

- Fixed provider discovery to support explicit local paths, PATH, Windows Registry vendor/App Paths keys, standard installation directories, and safe handling of inaccessible/missing locations. The ignored local config now points to the supplied `vmrun.exe` and three local inventory roots, including the operator-identified VMX directory; portable source and sample configuration contain no machine-specific path.
- Fixed the runner environment so VMware can execute with a narrow set of Windows machine/user identity variables; arbitrary environment entries such as Python paths and secrets remain excluded.
- VMware's `-v` option is unsupported by this installed CLI. Detection now uses the valid read-only `-T ws list` command and does not infer a version from inventory output.
- Automated tests exercise shell-free process creation, path and identifier validation, timeouts, bounded output, permission checks, audit and redaction. One Starlette/httpx TestClient deprecation warning remains.
- Final review covered all 140 staged files at that earlier checkpoint. High-confidence token/private-key and machine-specific executable-path scans found no matches. The local-URL rejection cases in `backend/tests/test_m03_security.py` use synthetic placeholders, not operational credentials. `backend/.env` and local backups are Git-ignored. `git diff --check` and `git diff --cached --check` passed; `gitleaks` is unavailable and is not reported as PASS.
- Read-only provider discovery/inventory is available. Real VM lifecycle acceptance is **NOT RUN**; this unattended review made no VM state change.
- A provider-reported active list alone cannot prove that absent VMs are stopped. Validated VMX state evidence is now used; the one real VMware VM with a lock marker intentionally remains `unknown` until the owner verifies whether the marker is active or stale. The local Workstation REST API, which exposes explicit poweredOn/poweredOff/paused/suspended values, is not enabled or configured.
- Real VM power state was not changed. Lifecycle action execution requires operator-initiated acceptance against a disposable VM.
- The shared verification suite emits one Starlette/httpx TestClient deprecation warning; no test failed or skipped.
- Feature branch publication — **PASS**: commit `63ba87a2957ef58f524929ec691829786ae7772d` is present on `origin/feature/m04-hypervisors`; remote hash was verified. No merge, force-push, tag or history rewrite occurred.

## Manual acceptance

1. Local ignored configuration points to the operator-supplied VMware and VirtualBox executables and three VMware VMX inventory roots. Portable samples leave machine-specific values blank.
2. From the repository root, run the read-only smoke: `Push-Location .\backend; try { .\.venv\Scripts\python.exe -B -m app.tools.hypervisor_smoke } finally { Pop-Location }`. Current expected result: VMware complete with 2 stopped, 1 unknown due to a lock marker; VirtualBox complete with 1 stopped.
3. Optional live UI review: sign in to the app and open **Virtual machines**. Select **Refresh providers** to persist read-only observations/audit. Do not run a lifecycle action without separate explicit approval. This procedure is supplemental; M04 has already been accepted.

M04 is **ACCEPTED**. Executable detection and read-only inventory have host evidence; lifecycle behavior against real VMs remains NOT RUN under the no-power-change boundary.

## Continuation verification — 2026-12-18

- The prior captured-Chrome activation failure is superseded for software evidence: an isolated authenticated browser session successfully refreshed the real read-only provider inventory into a disposable schema in `cyberlab_test`. Both providers displayed available; four discovered VM rows showed Stopped with provider explanations. No lifecycle control was clicked.
- Direct absolute-path read-only verification and `app.tools.hypervisor_smoke` now report VMware 3/3 stopped with clean validated VMX evidence and VirtualBox 1/1 stopped; CLI running lists returned zero for both. The earlier lock marker is not present in this latest observation; the adapter still fails closed as Unknown if lock evidence reappears.
- A separate read-only database inspection at that checkpoint confirmed `cyberlab` at `20261217_03` with four stored stopped observations. No VM power change was made.
- BUG-M04-002 R01–R08 are PASS for automated/read-only/isolated UI evidence. Owner acceptance is recorded below.

## Owner acceptance — 2026-12-18

The project owner accepted M04. No real VM lifecycle operation was performed; read-only VMware and VirtualBox discovery, provider state evidence, fake-adapter lifecycle tests, RBAC, audit and action-availability regressions are the acceptance evidence. The current application database has since advanced to `20261218_01` with the separately approved additive M05 migration; that migration preserved all existing table row counts and passed runtime-grant verification. M07 remains unstarted.
