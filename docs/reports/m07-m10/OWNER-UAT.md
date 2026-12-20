# Hướng dẫn nghiệm thu chủ dự án — M07–M10

Backend và frontend hiện đang chạy trên loopback. Database `cyberlab` đã ở revision `20261218_03`; 10 bảng security/incident mới đang rỗng. Vì chưa có Manager/Agent/alert thật, HTTP 200 hoặc trang empty state không phải bằng chứng end-to-end. Có thể đăng nhập local để xem các trang/empty state, nhưng không tạo policy, incident hoặc alert thử trong DB thật. Không gửi credentials qua chat.

## Trạng thái hiện tại

| ID | Mục | Kết quả hiện có | Trạng thái |
|---|---|---|---|
| UAT-07-01 | Manager OS/version/resources/service health | Candidate là VMware Ubuntu 64-bit và Manager 4.14.11-1; chưa có guest login, xác minh OS/signature/capacity, hoặc service | BLOCKED — thiếu guest console access/credential và facts |
| UAT-08-01 | Agent thật/status qua API/UI | Không có Manager/agent service hoặc approved guest | BLOCKED |
| UAT-08-02 | Benign event + genuine alert source/UTC evidence | Chưa được duyệt và không tạo alert giả | BLOCKED |
| UAT-09-01 | Alert thật xuất hiện qua UI/API | Schema đã migrate nhưng không có Manager/Agent/source/alert thật; không tạo dữ liệu giả | BLOCKED |
| UAT-09-02 | Parser/replay/checkpoint/rotation | PostgreSQL/fake-source automated regressions PASS; xem `TEST-RESULTS.md` | PASS — isolated only |
| UAT-10-01 | Policy threshold/auto incident | PostgreSQL isolated policy threshold + rollback/idempotency tests PASS; production schema exists but policy table is empty | PASS — automated isolated; authenticated live UI check NOT RUN |
| UAT-10-02 | Analyst assignment/comments/transitions/history | API integration workflow PASS trong test schema; production table exists but there is no genuine alert/incident | PASS — automated isolated; live workflow BLOCKED |
| UAT-10-03 | Viewer/operator forbidden actions | API tests assert server 403; viewer summary field allowlist verified | PASS — isolated API |
| UAT-10-04 | Source offline/unconfigured health | Disabled/unconfigured/degraded tests distinguish missing source from zero alerts | PASS — simulated/isolated; live source BLOCKED |
| UAT-10-05 | Regression/security/Git review | Automated checks pass; current diff still requires final staged review and branch publish | PASS — local evidence; owner review PENDING |

## Remaining prerequisites

Resource-gate update: after the sequential frontend test rerun passed 38/38 at 15:42 UTC, free RAM measured 1.68 GiB at 15:43 and 2.18 GiB at 15:52:33 UTC; the latter sample averaged 88.1% CPU and was only 0.18 GiB above the 2 GiB floor. Backend suite later passed 144 tests + 13 subtests after a 4.90 GiB preflight; the post-suite sample at 22:18:34 UTC showed 5.42 GiB free but 100% CPU in three brief samples. These are not stable capacity benchmarks. Recheck before intensive run or guest startup; keep builds and suites sequential and defer while CPU remains saturated.

At 22:23:58 UTC, free RAM was 6.29 GiB. CPU counters at 22:24:39 UTC remained at 100%, with `MsMpEng` leading; no Python/pytest process remained. Do not stop/reconfigure Defender or user workloads to make room. Recheck host capacity before any guest or CPU-intensive acceptance step.

1. Guest authentication is the remaining external prerequisite. Sign into the named VMware Ubuntu 64-bit console locally; do not send the password. Run the sanitized read-only commands below to establish OS, architecture, actual resources, routes and listeners. The current broad owner direction already authorizes in-scope installation/configuration after those facts and package signature/support checks; do not repeat an approval question.
2. Do not assume the topology is isolated from the host-side VMX. Confirm guest routes/egress. Avoid changing adapters unless the facts show it is required; the owner's broad instruction authorizes only a minimum reversible lab-only correction, never a physical bridge.
3. The candidate is Wazuh Manager 4.14.11-1 without Indexer, Dashboard or Filebeat. Its Manager-only resource floor and maintenance duration are not published in the reviewed vendor sources; measure actual guest headroom before installation and stop if the host falls below 2 GiB free RAM.
4. After Manager/Agent and a least-privilege reader are configured, generate one genuine benign FIM event only on the dedicated approved path, then verify source/API/database/UI identity, timestamp, dedupe and checkpoint. No fixture may be written as live evidence.
5. The application migration is complete at `20261218_03`; the backup and row-preservation evidence are in `TEST-RESULTS.md`. Git publish is authorized by the owner's latest direction after complete diff/secret review; do not merge or force-push.

## Manual browser steps

### Safe read-only host and guest commands

Run these only to collect fresh evidence; they do not install, restart, change network configuration, or operate VMs. Record the UTC time and free RAM before intensive validation. If free RAM is below 2 GiB, defer builds/full suites and stop only temporary services or VMs started by the validation operator. Do not stop user-owned processes or workloads. At marginal headroom, run one build/test command at a time and use the single-worker frontend test script.

PowerShell on the host:

```powershell
[DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss UTC')
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, TotalVisibleMemorySize, FreePhysicalMemory
Get-CimInstance Win32_Processor | Measure-Object NumberOfLogicalProcessors -Sum
(Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 5).CounterSamples | Select-Object Timestamp, CookedValue
Get-Volume -DriveLetter C,D | Select-Object DriveLetter, SizeRemaining
Get-Service -Name 'postgresql-x64-18' -ErrorAction SilentlyContinue | Select-Object Name, Status
Get-Service -Name 'Wazuh*' -ErrorAction SilentlyContinue | Select-Object Name, Status
$vmrun = (Get-Command vmrun.exe -ErrorAction SilentlyContinue).Source
$vbox = (Get-Command VBoxManage.exe -ErrorAction SilentlyContinue).Source
$localConfig = Get-Content -LiteralPath '.\backend\.env' -ErrorAction SilentlyContinue
if (-not $vmrun) { $vmrun = (($localConfig | Where-Object { $_ -match '^CYBERLAB_VMRUN=' } | Select-Object -First 1) -replace '^CYBERLAB_VMRUN=', '').Trim().Trim('"') }
if (-not $vbox) { $vbox = (($localConfig | Where-Object { $_ -match '^CYBERLAB_VBOXMANAGE=' } | Select-Object -First 1) -replace '^CYBERLAB_VBOXMANAGE=', '').Trim().Trim('"') }
if (-not $vmrun -or -not (Test-Path -LiteralPath $vmrun)) { throw 'vmrun is unavailable; configure its verified local path in the ignored backend/.env.' }
if (-not $vbox -or -not (Test-Path -LiteralPath $vbox)) { throw 'VBoxManage is unavailable; configure its verified local path in the ignored backend/.env.' }
& $vmrun -T ws list
& $vbox list runningvms
```

Inside an owner-selected, already-running Linux guest, use only read-only commands:

```sh
date -u
cat /etc/os-release
uname -m
getconf _NPROCESSORS_ONLN
free -h
df -hT /
ip -brief address
ip route
ss -lntup
systemctl is-active wazuh-manager
dpkg-query -W -f='${Package} ${Version}\n' 'wazuh*' 2>/dev/null
```

Do not use `sudo`, install or restart services, alter routes, expose credentials, start a VM, or generate an alert under this read-only procedure. Capture sanitized output only; remove private addresses and host-specific paths before sharing.

Use Chrome at [CyberLab UI](http://127.0.0.1:5173/login); sign in with the local owner-admin account without sharing its secret. Backend API is [loopback Health API](http://127.0.0.1:8000/api/v1/health), and [Swagger UI](http://127.0.0.1:8000/docs). The application tables currently contain no agents, alerts, incidents or policies; an empty result is real state and must not be replaced with fixtures. If the auth session expires, sign in again locally.

1. Before Wazuh is installed, `/security/agents` should show the actual empty/configuration state; after installation, compare manager key, exact external agent ID, name/status/last-seen with the live Manager. Refresh twice; unchanged inventory must remain stable. Do not map by hostname/IP.
2. Open `/alerts`; confirm a genuine approved Manager alert has the same external ID, agent, rule level, event timestamp and source. Refresh and verify no duplicate; raw JSON should not render in list/detail or error messages.
3. Open `/incidents` as viewer: verify only ID/title/priority/status/timestamps are exposed, and direct detail/mutations return server 403. Re-login as operator: triage/create remains 403.
4. Re-login as analyst: open the incident produced by an approved real alert or an explicitly isolated test alert, assign only an active analyst/admin, add one comment, move open→investigating→resolved with required resolution→closed; check history/audit actor/time. Reopen only with reason.
5. As admin, create a threshold policy in the approved environment, then verify a genuine qualifying alert creates at most one incident and one durable notification intent. M11 delivery is out of scope; do not expect WebSocket/email/toast.
6. Make the source unavailable only if separately approved. Verify source becomes degraded/stale rather than healthy with zero alerts. Restore it and verify checkpoint recovery without duplicate records.

Save only sanitized screenshots/JSON with credentials, private IPs, raw evidence and host paths removed. Follow the approved test-record retention decision; do not delete live audit/alert history without a separate approval. If any actual status differs, stop and update this report; owner alone marks milestone ACCEPTED.

## Cập nhật preflight chỉ đọc — 2026-12-20 16:33 UTC

- Host: 15.19 GiB RAM khả dụng theo OS, còn trống 3.63 GiB; PostgreSQL 18 đang chạy; không có Windows service `Wazuh*`; không có VM VMware/VirtualBox đang chạy. HTTP health/UI UAT trả 200 và listeners chỉ bind loopback ở `127.0.0.1:8011` và `127.0.0.1:5174`.
- VMware inventory xác nhận candidate `Ubuntu 64-bit`; VMX metadata khai báo guest type Ubuntu, 4 GiB RAM, 2 vCPU, một NIC NAT và một NIC VMnet1. VM đang tắt nên chưa biết OS release thực tế, RAM/disk trống, routes, listeners hoặc egress. Không khởi động ở mức RAM trống hiện tại; yêu cầu preflight thận trọng ít nhất 6 GiB RAM trống để sau khi cấp đủ 4 GiB cho guest còn giữ host trên ngưỡng 2 GiB.
- Wazuh 4.14.11 là bản 4.x mới nhất trong release notes hiện được xem; 5.0.0 là bản mới nhất tổng thể. Quickstart all-in-one 5.x yêu cầu 4 vCPU/8 GB/120 GB cho 1–25 agents nhưng không đại diện cho sizing Manager-only. Chưa có sizing chính thức đã xác minh cho Manager-only của candidate 4 GiB; chưa cài hay cấu hình Wazuh. Xem nguồn và giới hạn tại [kế hoạch tích hợp M07–M14](../m11-m14/M07-M14-LIVE-INTEGRATION-PLAN.md).
- Đây chỉ là chuẩn bị guest acceptance: không boot guest, cài package/service, tạo alert, ghi database hay thay đổi VM/network/firewall. Bằng chứng guest và live Wazuh tiếp tục BLOCKED cho tới khi capacity đạt ngưỡng, guest facts/isolation được xác minh và có phê duyệt riêng cho mutation cụ thể.
- Mẫu RAM chỉ đọc lúc 2026-12-20 16:53 UTC: 3.70 GiB trống trên 15.19 GiB; vẫn thấp hơn ngưỡng pre-boot thận trọng 6 GiB. Mẫu này không cập nhật trạng thái service/listener/provider/VM.
