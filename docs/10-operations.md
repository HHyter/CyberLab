# Vận hành cục bộ

Hướng dẫn setup và môi trường riêng nằm tại [backend/README.md](../backend/README.md) và [frontend/README.md](../frontend/README.md). PostgreSQL là database chính theo [ADR-001](architecture/decisions/ADR-001-postgresql.md); M03 không triển khai Wazuh hoặc cấu hình hypervisor thật.

## Phát triển trên Windows

### Trạng thái triển khai được xác minh — 2026-12-20 UTC

Lưu ý khi đối chiếu working tree với ứng dụng đang chạy: PostgreSQL `cyberlab` hiện ở Alembic revision `20261219_02`, còn working-tree head là `20261221_03` (resource metrics `20261221_01`, network inventory `20261221_02`, asset groups/tags và safe VM restart `20261221_03`). Không chạy migration theo hướng dẫn dev này lên database hiện hữu nếu chưa có backup đã xác minh và phê duyệt cụ thể. Hai backend đang trả health HTTP 200 nhưng OpenAPI của chúng chưa công bố Admin password-reset, metrics-history hoặc network-inventory routes; do đó health không chứng minh source parity. Không bật `CYBERLAB_RESOURCE_METRICS_ENABLED` trước khi migration được phê duyệt và áp dụng. Bằng chứng, backup gate và rollback boundary: [Final Integration](reports/final-integration/LIVE-INTEGRATION-RESULTS.md).

1. PostgreSQL chạy trực tiếp trên Windows Host; không dùng Docker hay tạo VM mới. Xác minh `psql --version` và `pg_isready`; M03 đã quan sát service PostgreSQL 18.7. Giữ listener ở `localhost`/loopback, chỉ cho `127.0.0.1/32` và `::1/128` trong `pg_hba.conf`; nếu chỉnh cấu hình, restart service trong thời điểm không có ứng dụng đang dùng.
2. Với cài đặt mới, từ thư mục gốc chạy `powershell -ExecutionPolicy Bypass -File .\scripts\provision-local-postgres.ps1`. Mặc định script hỏi password role `postgres` tại prompt ẩn; truyền `-AdminUser <role>` để dùng PostgreSQL superuser khác. Script chỉ tạo database thiếu, từ chối database hiện hữu có owner không khớp, sinh riêng runtime/migration credentials non-superuser và ghi URL vào `backend/.env` ignored. Script kiểm tra PostgreSQL 18.7, cổng và loopback, không in credential. Với database M03 đã tồn tại từ cấu hình cũ, dùng `scripts\harden-local-postgres.ps1` để chuyển owner/grants mà không xóa hoặc tạo lại database; script sẽ hỏi xác thực admin ẩn.
3. Nếu chưa có, tạo backend virtual environment bằng `py -3.14 -m venv backend\.venv`. Python 3.14.3 đã được kiểm tra; psycopg 3 upstream hỗ trợ Python 3.14 và PostgreSQL 18.
4. Provisioning script tạo `backend/.env` bằng credential được sinh ngẫu nhiên. Không copy đè file hiện có, không in URL đầy đủ và không commit `.env`.
5. Chỉ cài package backend/frontend sau khi được duyệt. `scripts/setup.ps1` cài requirements khi operator chủ động chạy; ứng dụng không tự cài dependency.
6. Chạy migration rõ ràng, không tự động khi startup: `python -m app.tools.db_migrate --target test`, chạy PostgreSQL tests, rồi `python -m app.tools.db_migrate --target app` từ thư mục `backend`. Test migration và integration tests dùng schema tạm trong `cyberlab_test`, giữ nguyên schema/dữ liệu sẵn có; migration dùng `TEST_MIGRATION_DATABASE_URL` còn runtime tests dùng `TEST_DATABASE_URL`. App migration dùng `MIGRATION_DATABASE_URL`, runtime API dùng `DATABASE_URL`. Revision validation dựa trên Alembic graph, nâng revision cha hợp lệ lên head và từ chối revision/schema không tương thích hoặc branch không hỗ trợ.
7. Tạo admin bằng `python -m app.bootstrap_admin`; username/display name được nhập tương tác và mật khẩu nhập ẩn, không có password mặc định.
8. Khởi chạy cả hai từ repo root: `powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1`; dừng bằng `scripts\stop.ps1`. Cả backend lẫn PostgreSQL chỉ bind loopback; launcher ghi PID/log vào `logs/` ignored.
9. Kiểm tra `http://127.0.0.1:8000/api/v1/health`. Response chỉ có `{"status":"ok"}`; health không mở database connection. `/api/health` legacy trả cùng response.

## M05–M06 schema gate and workers

Migrations `20261217_03` and `20261218_01` were previously applied after separate approvals. On 2026-12-19, revisions `20261218_02` and `20261218_03` were tested in disposable `cyberlab_test` schemas and applied after a verified backup. Later that day, after another verified backup and the owner's instruction to resolve blockers, revisions `20261219_01` and `20261219_02` were tested in disposable schemas and applied to `cyberlab` with the documented migration utility. The current revision is `20261219_02`; row counts in all 27 pre-existing tables matched exactly before/after the M11/M12 migration. A single fixed manual-review scenario catalog entry was created; no alert, incident, notification, simulation session or SQLite row was inserted. The supported launcher currently has the UI at `http://127.0.0.1:5173`, API at `http://127.0.0.1:8000`, and health at `http://127.0.0.1:8000/api/v1/health`; all bind to loopback. The UI, Swagger and Health returned HTTP 200 and OpenAPI lists M11/M12 routes. Wazuh and a live alert source remain unavailable, so service readiness is not end-to-end security acceptance. See `docs/reports/m11-m14/HANDOVER.md` for current status.

For any future application migration, run the dedicated test migration and tests first, review the schema diff, take and verify a backup, and obtain explicit user approval before `--target app`. Never apply migrations as part of startup or routine tests. Do not downgrade an application database.

## M11–M14 verification boundary and database backup

M11/M12 revisions `20261219_01` and `20261219_02` are applied to `cyberlab` at head after isolated test migration, full PostgreSQL regression, verified custom-format backup and owner direction to resolve blockers. The backup is kept under ignored local `logs/backups/`; its filename and checksum are in the private execution evidence. This does not approve later migrations or import any SQLite data. Future application migrations still require test migration, schema/grant review, verified backup, and separate owner approval of the exact target. Backend startup does not run Alembic.

`/ws/events` is a same-origin, session-cookie WebSocket for the authenticated user's notifications. REST remains authoritative; the browser reconnects with bounded backoff and reconciles. Simulation sessions are human-recorded metadata only: creating, starting, finishing or cancelling a session never sends a VM job or runs a command. Manually linked alerts do not prove causality. CSV reports are role-scoped, filtered and limited to 5,000 rows; successful downloads append a sanitized audit record and omit raw Wazuh JSON and digest fields.

For an approved application backup, use PostgreSQL 18 client tools compatible with the server and a protected local destination outside the repository. `pg_dump` should run interactively (`-W`) under the migration/backup role; do not put a password or complete URL in command history or process arguments. Use a unique timestamped custom-format filename and record a SHA-256 checksum. Verify the archive with `pg_restore --list`; keep it in an ACL-restricted directory with the configured retention period. The operator must confirm free disk space before the dump. Never commit a dump or checksum file containing machine-specific identifiers.

```powershell
$backupFile = Join-Path $env:LOCALAPPDATA ("CyberLab\backups\cyberlab_{0:yyyyMMdd_HHmmss}.dump" -f (Get-Date))
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $backupFile) | Out-Null
& 'C:\Program Files\PostgreSQL\18\bin\pg_dump.exe' -h 127.0.0.1 -p 5432 -U cyberlab_migrator -W -d cyberlab -Fc -f $backupFile
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL backup failed.' }
Get-FileHash -Algorithm SHA256 -LiteralPath $backupFile
& 'C:\Program Files\PostgreSQL\18\bin\pg_restore.exe' --list $backupFile
if ($LASTEXITCODE -ne 0) { throw 'Backup archive verification failed.' }
```

The command above creates and validates a backup; it does not prove restoration. Restore rehearsals must target a separate disposable schema/database, compare Alembic revision, key row counts and constraints, and start the API against that restored target. M14 performs this with an isolated source/target schema in `cyberlab_test`. A real restore, database replacement, downgrade, or application migration remains outside that rehearsal and requires its own explicit approval. Recovery of `cyberlab` means restore to a separately named target first, verify application reads and data integrity, then plan a controlled cutover; never run `pg_restore --clean` against the live database as an improvised rollback.

The local sample keeps `CYBERLAB_JOB_WORKER_ENABLED=false` and `CYBERLAB_INVENTORY_SYNC_SECONDS` empty. After the schema is approved/applied and a provider is configured, the operator may set `CYBERLAB_INVENTORY_SYNC_SECONDS=60` for bounded read-only reconciliation. Set `CYBERLAB_JOB_WORKER_ENABLED=true` only when ready to dispatch explicitly queued, permission-checked VM operations; an installed provider may perform real lifecycle actions. Defaults run no background worker and issue no commands. Stop the backend cleanly to let workers finish or use the lease recovery path after an interruption.

## Import dữ liệu SQLite legacy

Không xóa/ghi đè `backend/data/cyberlab.sqlite3`. Importer chỉ mở nguồn read-only, mặc định dry-run và báo số dòng theo bảng. Đóng ứng dụng, tạo một bản sao nhất quán của SQLite và trỏ importer tới bản sao; test `--apply` chỉ trên PostgreSQL database riêng có hậu tố `_test`. So sánh số dòng, ID, timestamp, foreign-key checks và fingerprint nguồn. Import dữ liệu SQLite gốc vào `cyberlab` cần phê duyệt riêng của người dùng.

Chạy backend tests bằng `python -m pytest tests -v` với `TEST_DATABASE_URL` trỏ tới `cyberlab_test`, tách biệt database chính. Test xác minh tên DB và role non-superuser, chạy trong schema tạm rồi chỉ xóa schema đó. Nếu URL chưa có, PostgreSQL integration suite thất bại rõ ràng; không trỏ test runner vào `DATABASE_URL` của ứng dụng. Kiểm tra cú pháp bytecode dùng cache nằm trong `.cache` đã ignore:

Backend static checks: chạy Ruff và Mypy theo lệnh trong `backend/README.md`; frontend có `npm.cmd run lint --prefix frontend`, `npm.cmd run typecheck --prefix frontend`, `npm.cmd test --prefix frontend` và `npm.cmd run build --prefix frontend`. UI vẫn là JavaScript/JSX; `tsc --noEmit` bật `allowJs`, `checkJs` và `strict` để kiểm tra toàn bộ source production, declarations và cấu hình Vite, không phải là tuyên bố đã chuyển frontend sang TypeScript.

```powershell
$cache = Join-Path (Get-Location) '.cache\python-bytecode'
New-Item -ItemType Directory -Force -Path $cache | Out-Null
backend\.venv\Scripts\python.exe -X "pycache_prefix=$cache" -m compileall -q backend\app backend\main.py
```

## Nghiên cứu tương thích Wazuh (2026-12-17)

Rà soát chỉ đọc [yêu cầu Wazuh Manager chính thức](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) và [yêu cầu quickstart chính thức](https://documentation.wazuh.com/current/quickstart.html) cho thấy tài liệu Wazuh 5.0.0 hiện liệt kê Ubuntu 24.04 và 26.04 cho Manager. Tài liệu đưa mức tối thiểu Manager là RAM 8 GB, 4 CPU cores và 20 GB disk; quickstart all-in-one yêu cầu RAM 8 GB, 4 vCPU và 120 GB storage cho 1–25 agents. Đây không phải hướng dẫn cài cho CyberLab.

Tài liệu Manager hiện tại cũng nói Manager cần indexer credentials/certificates và kết nối Wazuh Indexer. Điều này mâu thuẫn với quyết định MVP chỉ triển khai Manager, không có Indexer. Guest Ubuntu và dung lượng trống chưa được xác minh bên trong guest; inventory/config local không chứng minh trạng thái guest. Ghi nhận mâu thuẫn về tương thích và tài nguyên để người dùng quyết định trước M07. Nghiên cứu này không cài package và không thay đổi VM hoặc mạng.

## An toàn và inventory cục bộ

Giữ `.env`, SQLite nguồn, PostgreSQL dump, VM inventory, VMX paths, UUID và báo cáo host-specific ở local. `infrastructure/assessment.md` được ignore vì chứa inventory host/VM; progress chia sẻ chỉ ghi giới hạn xác minh và quyết định còn mở. Không mở backend/database ra guest network, không bridge máy dễ tổn thương ra mạng vật lý và không đổi VM/mạng/firewall nếu chưa được duyệt.

## Local hypervisor providers

M04 discovery uses only local `vmrun` and `VBoxManage` executables. Configure `CYBERLAB_VMRUN` and `CYBERLAB_VBOXMANAGE` as absolute paths in the ignored `backend/.env` for any nonstandard installation or drive. If unset, discovery checks Windows Registry vendor/App Paths entries, standard installation directories, and then `PATH`. Registry access failures and unavailable locations are ignored safely. No machine-specific executable path belongs in tracked application code or sample configuration. `CYBERLAB_VMX_ROOTS` is an optional semicolon-separated list of VMware VMX inventory directories. VMware discovery does not recursively search outside those configured roots. Paths and command output are never returned by the API.

| Provider | Read-only inventory | Reported states | Explicit lifecycle capabilities |
|---|---|---|---|
| VMware Workstation/Player | `vmrun -T ws list` plus validated VMX files under configured roots | Listed means `running`. A VMX checkpoint reference to an existing in-directory `.vmss` means `suspended`. A complete provider listing and validated VMX directory with no `.lck` or suspend marker supports `stopped`. Locks, stale/orphan state files, inaccessible paths, incomplete listing or invalid identity remain `unknown`. Absence from `vmrun list` alone never means stopped. The optional Workstation REST API has exact power states but is not configured or enabled in this local setup; paused remains unknown unless positively confirmed. | Start/resume in GUI mode, graceful shutdown, suspend, resume. An authenticated, authorized operator must explicitly request a lifecycle job; no background action is issued by default. |
| VirtualBox | `VBoxManage list vms`, `list runningvms`, and `showvminfo --machinereadable` | Native `VMState` normalized to running, stopped, paused, suspended, transitioning, or unknown. | Start in GUI mode, graceful shutdown, save state, resume. An authenticated, authorized operator must explicitly request a lifecycle job; no background action is issued by default. |

Every allowlisted lifecycle CLI call is bounded to 90 seconds; the runner rejects any command timeout above its 120-second maximum. A restart is graceful: CyberLab verifies a complete provider observation reporting the VM stopped within 60 seconds before it issues the start command. The durable job lease is 300 seconds to cover both bounded commands plus the stop-observation wait. A command timeout after dispatch remains uncertain and is never retried. An operator may close it as unconfirmed only after reviewing a fresh concrete provider observation; this does not imply the original command succeeded.

Broadcom's [Workstation Pro power-state type](https://developer.broadcom.com/xapis/vmware-workstation-pro-api/latest/data-structures/VMPowerState/) defines `poweredOn`, `poweredOff`, `paused`, and `suspended`; the local Workstation REST service is currently not configured or enabled, so this application uses `vmrun` plus bounded, validated VMX-directory evidence and leaves ambiguous states unknown. Oracle's [VBoxManage startvm reference](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html) documents that `--type gui` opens a VM window, while `headless` does not.

Run a read-only host smoke check from PowerShell:

```powershell
Push-Location backend
try { .\.venv\Scripts\python.exe -B -m app.tools.hypervisor_smoke } finally { Pop-Location }
```

The output contains provider availability, inventory counts and state counts; VMware is reported as detected without inferring a version from its inventory command. The output omits VM names, IDs and local paths. For the authenticated API view, sign in to the local app and open `http://127.0.0.1:8000/docs`, then call `GET /api/v1/hypervisors` with the browser session. This smoke check never starts, stops, pauses or resumes a VM. Keep actual lifecycle acceptance manual and operator initiated.
## Cursor recovery after a Wazuh source gap

A source-generation gap is not recoverable by the ordinary empty-state initializer. Keep the Collector disabled and do not reset the checkpoint or delete historical rows. The separate read-only preflight is the command below, run from the backend directory:

.\.venv\Scripts\python.exe -m app.tools.wazuh_cursor --rebaseline-after-gap

It requires the exact cyberlab/public target, a persisted gap with initial history already skipped, no incomplete line state, and two matching metadata-only EOF reads. It reports counts of existing alerts/quarantine rows that will be preserved. The Wazuh source file is read only.

The write mode is a separate action and requires a fresh verified production backup and explicit owner approval:

.\.venv\Scripts\python.exe -m app.tools.wazuh_cursor --rebaseline-after-gap --apply

Apply acquires the Collector advisory lock, repeats the source-stability guard, and updates only the checkpoint to the verified current EOF. It preserves every alert and quarantine row; it does not import history, remove data, create a policy or create an event. If any target, checkpoint, pending-line, source-stability or lock guard fails, stop and do not bypass the check. A later file rotation is guarded as a new gap.

The ordinary --skip-existing-history mode remains restricted to an empty initial sentinel and must not be used to clear an existing gap.

## Wazuh Collector SFTP session lifecycle

The production alert reader uses one host-key-pinned, read-only SSH/SFTP session across bounded polling iterations. It does not execute remote commands, upload/delete/rename files, or relax host-key verification. On transport failure the source closes both channels and the worker recreates it on the next iteration; the worker also closes it on source-setting changes, an unresolved source gap, or shutdown. This avoids opening a new authenticated SSH session for each 2–5 second poll while retaining recovery after disconnects. A controlled backend restart is required to load this implementation into the running Collector.
