# M07 — Hướng dẫn xác minh và cổng triển khai Wazuh

**Trạng thái:** runbook chưa được phép thực thi phần cài đặt. Ngày 2026-12-18 đã thực hiện đúng một lần start và soft-stop VMware Ubuntu 64-bit theo phê duyệt giới hạn, chỉ để quan sát read-only. Guest dừng tại màn hình đăng nhập; không nhập thông tin xác thực, cài package, sửa mạng, sửa VM hay tạo dữ liệu. Các guest facts và isolation chưa xác minh.

## Kết quả bổ sung sau phê duyệt guest read-only

- VMware Tools báo đang chạy và guest có DHCP IPv4 lease; địa chỉ không được ghi vào tài liệu. Console đạt màn hình đăng nhập GNOME; không có tài khoản/mật khẩu guest để đọc shell.
- VMX khai báo Ubuntu 64-bit, 4 GiB RAM, 2 vCPU, một NIC NAT và một NIC custom VMnet1. VMnet1 host adapter ở trạng thái Up; không thấy NIC kiểu bridged trong cấu hình đã đọc. Đây chỉ là cấu hình host-side: NAT có khả năng egress, route/interface guest và isolation chưa chứng minh.
- `vmrun ... stop ... soft` trả exit 0. Running list sau đó là 0; host có 6.88 GiB RAM trống, CPU trung bình 7.7% qua ba mẫu ngắn, cổng app 8000/5173 đóng. Không dùng lại lần start này để suy ra guest OS release, guest free resources, route hay listeners.
- Phần còn lại cần đăng nhập tương tác cục bộ vào guest, sau đó chỉ đọc: `cat /etc/os-release`, `uname -m`, `free -h`, `df -h`, `ip -brief address`, `ip route`, `ss -lntup`. Không gửi credential vào chat. Không khởi động lại hoặc cài phần mềm trong lần phê duyệt đã hoàn tất.

## Hiện trạng đã đo

| Đo đạc | Kết quả | Ý nghĩa |
|---|---:|---|
| Windows Host | Windows 11 Pro | OS host, không phải OS guest Wazuh |
| CPU logic | 12 | Đo bằng `Win32_Processor` |
| RAM nhìn thấy | 15.19 GiB | Đo bằng `Win32_OperatingSystem` |
| RAM còn trống | 2.16 GiB lúc 2026-12-18 15:14:13 UTC (các snapshot trước: 2.32 GiB lúc 15:03:30, 1.96 GiB lúc 14:30:08, 1.14 GiB lúc 13:13:41) | Ảnh chụp ngắn; không chứng minh đủ headroom cho guest/service |
| Tải CPU | trung bình 78.7% qua 5 mẫu, cách nhau 1 giây lúc 15:14:13 UTC | Ảnh chụp ngắn, không phải benchmark dài hạn |
| RAM/CPU resource-only | 2.20 GiB free, mean CPU 80.7% qua 3 mẫu 1 giây lúc 15:36:58 UTC | Không làm mới provider/service/disk; RAM chỉ cao hơn ngưỡng hoãn 2 GiB khoảng 0.20 GiB |
| RAM/CPU sau frontend test | 1.68 GiB free, mean CPU 84.5% qua 3 mẫu lúc 15:43:02 UTC | Dưới ngưỡng 2 GiB; không chạy build/full suite tiếp |
| RAM/CPU khi tiếp tục | 2.18 GiB free, mean CPU 88.1% qua 3 mẫu lúc 15:52:33 UTC | Chỉ cao hơn ngưỡng 0.18 GiB sau lần tụt dưới ngưỡng; không chứng minh headroom ổn định |
| Trước/sau backend suite tuần tự | Preflight 4.90 GiB, CPU ba mẫu 100% lúc 22:16:56 UTC; sau test 5.42 GiB, CPU ba mẫu 100% lúc 22:18:34 UTC | Pytest 144 PASS + 13 subtests; CPU còn bão hòa ngắn hạn nên hoãn build/check nặng tiếp theo |
| Resource/process follow-up | RAM 6.29 GiB free lúc 22:23:58 UTC; total CPU 100% qua ba mẫu lúc 22:24:39 UTC; `MsMpEng` đứng đầu process counter | Chỉ đọc; Python/pytest đã thoát; không dừng Defender hay tiến trình người dùng; không refresh provider/service/disk |
| Current provider/service/disk refresh | 22:34:21 UTC: VMware running 0; VirtualBox 7.2.20r175154, 1 registered/0 running; PostgreSQL 18 Running; no Wazuh Windows service; C: 25.97 GiB free, D: 129.72 GiB free | Chỉ gọi lệnh inventory/info read-only; không start/stop/sửa VM, service, DB hoặc network; guest OS/resources/routes vẫn unknown |
| Sequential test window | CPU cross-check 22:35:58–22:36:00 UTC: 10.9–11.4%; frontend checks 22:36–22:38 and backend suite 22:39–22:40; post-suite RAM 6.96 GiB, CPU mean 2.0% | `npm ci`, typecheck, lint, 38 frontend tests, 1,612-module build and backend 144 + 13 subtests all passed; temporary copy only, `cyberlab_test` only |
| Clean Python environment and guest cleanup | At 22:58:45 UTC, after the scoped Ubuntu soft stop: VMware running list 0, 6.88 GiB free RAM, CPU mean 7.7%, app ports 8000/5173 closed. Clean temporary Python 3.14.3 environment installed requirements-dev and passed pip check, Ruff, Mypy (56 files), compileall and the full PostgreSQL suite (144 + 13 subtests). | Test database guards required cyberlab_test and separate non-superuser roles. Guest OS facts/routes remain blocked at the login screen; no guest egress was tested. |
| VirtualBox startup / safe release | Read-only check: VBoxSDS Running, VBoxSVC present, Kali registered and poweroff, no RPC code in current VBoxSVC log. One VBoxManage GUI start succeeded; ACPI power button did not stop it after about 60 seconds. `savestate` completed successfully. Final: Kali saved, running VM count 0, 6.94 GiB free RAM; VM will resume its saved session on next start. | No CyberLab API/job/audit action was performed. This is direct host CLI evidence only; guest was not authenticated and no configuration/network change occurred. |
| C: còn trống | 20.69 GiB lúc 15:03:30 UTC | Không đo lại trong snapshot 15:14 |
| D: còn trống | 131.71 GiB lúc 15:03:30 UTC | Không đo lại trong snapshot 15:14; chưa được dành riêng cho guest |
| VMware | `vmrun -T ws list` → `Total running VMs: 0` | Read-only; không start VM; trạng thái stopped/suspended của từng VM không suy ra chỉ từ danh sách running |
| VirtualBox | `VBoxManage list vms` → 1 VM đăng ký; `VBoxManage list runningvms` → rỗng | Read-only; VM Kali đăng ký nhưng không chạy; không start VM |
| PostgreSQL | `postgresql-x64-18` Running | DB listener vẫn local |
| Wazuh | Không tìm thấy Windows service Wazuh | Chưa có Manager thật để kiểm tra |

### Inventory cấu hình VM (chỉ đọc)

| Provider / VM | Trạng thái quan sát được | Metadata cấu hình | Giới hạn kết luận |
|---|---|---|---|
| VMware — CentOS 8 64-bit | Không có trong `vmrun -T ws list` tại thời điểm đo | VMX có `guestOS=centos8-64`, 2 GiB RAM, 2 vCPU; NAT + custom VMnet1 | Chỉ là metadata VMX; chưa xác minh OS bên trong guest. CentOS 8 bị loại khỏi target mới. Network config không chứng minh route/isolation. |
| VMware — Ubuntu 64-bit | Đã start một lần và soft-stop thành công theo scope read-only đã duyệt; hiện không chạy | VMX khai báo `guestOS=ubuntu-64`, 4 GiB RAM, 2 vCPU; NAT + custom VMnet1; VMware Tools running và có lease IPv4 | Console dừng ở GNOME login. Guest OS release, free RAM/disk, route, listeners và egress chưa biết. Không có bridged NIC trong VMX đã đọc; NAT vẫn cho khả năng outbound. |
| VMware — Metasploitable2-Linux | Không có trong running list | VMX có `guestOS=ubuntu`, 512 MiB RAM, 1 vCPU; NAT + `pvn` | Metadata không xác minh OS; intentionally vulnerable, không chọn làm Manager hoặc target trong bước triển khai này. `pvn` chưa được dùng làm bằng chứng network isolation. |
| VirtualBox — kali-linux-2026.2-virtualbox-amd64 | `VMState=poweroff` | 4 GiB RAM, 2 vCPU; NIC 1 host-only, NIC 2 NAT | Đây là trạng thái/cấu hình VBox được đọc tại host; guest free resources chưa biết. Hai NIC cho thấy chưa chứng minh được không có egress qua NAT; không dùng cho lab acceptance nếu chưa duyệt topology. |

VMware inventory được đọc từ file inventory và các VMX path đã đăng ký; chỉ xuất tên, loại guest khai báo, RAM/CPU và adapter cấu hình, không đưa đường dẫn/UUID vào báo cáo. VirtualBox `showvminfo --machinereadable` chỉ lọc state, CPU/RAM và kiểu adapter. Cả hai thao tác đều chỉ đọc; không start, suspend, stop hoặc sửa VM. Running-list absence của VMware **không** được coi là bằng chứng phân biệt stopped với suspended. `nat`, `custom`/`VMnet1`, `pvn` và `hostonly` chỉ ghi lại cấu hình; chưa đọc route/interface bên trong guest nên chưa kết luận đường quản trị, physical bridge hay egress.

## Đánh giá tải và network topology

Mức Wazuh Quickstart 4.14 (Manager + Indexer + Dashboard cùng host, 1–25 agents) là 4 vCPU/8 GiB/50 GB cho 90 ngày; đây là baseline all-in-one, không phải mức tối thiểu đã công bố cho Manager-only. Wazuh 4.14 cho phép cài package Manager riêng, tắt Indexer connector bằng `<enabled>no</enabled>`, và bỏ qua Filebeat nếu không dùng Indexer. Do đó có một phương án thành phần nhẹ hơn phù hợp scope CyberLab, nhưng nhà cung cấp không nêu sizing floor Manager-only đã kiểm thử; không suy ra guest 4 GiB/2 vCPU đủ chạy ổn định. Provider/run-state sample lúc 15:14 có 2.16 GiB RAM free, CPU trung bình 78.7%; resource-only sample lúc 15:36:58 có 2.20 GiB RAM free, CPU mean 80.7%. Đây không phải mẫu bền vững và RAM chỉ cao hơn ngưỡng hoãn 2 GiB khoảng 0.20 GiB; chưa có headroom được chứng minh để chạy guest hoặc tác vụ nặng. C: còn 20.69 GiB và D: 131.71 GiB (đều đo lúc 15:03); dung lượng đĩa không giải quyết giới hạn RAM/CPU. Các VMware guest đăng ký có 0.5–4 GiB/1–2 vCPU, thấp hơn baseline all-in-one (không dùng điều này để loại trừ Manager-only). Không thử ghép guest chạy đồng thời.

Inventory cấu hình cho thấy nhiều VM có NAT; Kali VirtualBox có thêm host-only, còn VMware guest có custom VMnet1 hoặc `pvn`. Điều này không chứng minh cách phân vùng quản trị/test, không loại trừ NAT egress, và không đáp ứng yêu cầu không bridge/forward ra physical LAN. Không ghi nhận sơ đồ topology như evidence về reachability. M08 network gate tiếp tục BLOCKED cho đến khi kiểm tra read-only từ guest đã được chủ dự án khởi động và topology được duyệt.

Provider/run-state host sample lúc 2026-12-18 15:14:13 UTC dùng CIM, `Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 5`, `Get-Service -Name 'Wazuh*'`, cùng CLI inventory read-only. Host có 2.16 GiB RAM trống, CPU trung bình mẫu ngắn 78.7%, PostgreSQL 18 đang chạy, không có Wazuh service; VMware và VirtualBox đều báo 0 VM đang chạy. Resource-only sample lúc 15:36:58 UTC đo 2.20 GiB free và CPU mean 80.7% trong 3 mẫu 1 giây; không làm mới service/provider/disk. C: còn 20.69 GiB và D: 131.71 GiB được đo lần cuối lúc 15:03. Giá trị cấu hình VM không phải số liệu bên trong guest; không có OS version, RAM khả dụng, disk khả dụng hay route guest nào được đọc vì không khởi động VM.

## Quyết định phiên bản và tài nguyên

- **Wazuh 5.0.0** được phát hành ngày 2026-12-15. Tài liệu hiện hành nói Manager không khởi động nếu thiếu mật khẩu và chứng thư Indexer; yêu cầu tối thiểu riêng cho Manager là 8 GiB RAM/4 CPU và quickstart all-in-one 1–25 endpoints là 4 vCPU/8 GiB/120 GB cho 90 ngày. Manager API dùng HTTPS, mặc định cổng 55000; quickstart bind loopback, còn một số phương thức cài đặt bind mọi giao diện. Giao thức agent 5.x dùng 1517/TCP; M07 adapter hiện xác nhận version line 4.x nên không tương thích mặc định với 5.x. Xem [5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Quickstart](https://documentation.wazuh.com/current/quickstart.html), [API security](https://documentation.wazuh.com/current/user-manual/api/securing-api.html), [agent compatibility](https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/requirements.html).
- **Wazuh 4.14.11** là release 4.x mới nhất được liệt kê (2026-11-25); owner không yêu cầu release mới nhất overall và ưu tiên cấu hình nhẹ. Kế hoạch candidate được chốt ở package Manager `wazuh-manager=4.14.11-1` từ repository APT chính thức `https://packages.wazuh.com/4.x/apt/` trên guest Ubuntu 24.04 x86_64 nếu OS được guest kiểm tra xác nhận. Cấu hình dự kiến đặt Indexer connector `<enabled>no</enabled>`, không cài Indexer/Dashboard/Filebeat, giữ `alerts.json` local và dùng Manager API 4.x. Tài liệu 4.14 xác nhận tùy chọn connector `yes/no`; việc này loại bỏ giả định rằng M07 bắt buộc có Indexer. Tuy vậy, Quickstart all-in-one 1–25 endpoints cần 4 vCPU/8 GiB/50 GB; tài liệu không công bố sizing floor Manager-only đã kiểm thử, nên chưa thể xác nhận đây chạy ổn định trên guest 4 GiB/2 vCPU. Tài liệu migration mô tả 4.14 là nguồn nâng cấp sang 5.0 nhưng không nêu thời hạn maintenance/security của 4.14. Guest OS thực tế và artifact/signature chưa xác minh. Alert JSON mặc định ở `/var/ossec/logs/alerts/alerts.json`; Manager API HTTPS mặc định cổng 55000. Xem [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [4.14 Manager package install](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html), [4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html), [4.14 Indexer connector options](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), [migration guide](https://documentation.wazuh.com/current/migration-guide/index.html).
- Official package documentation describes SHA-512 verification and Wazuh GPG signatures, but no exact OS/architecture package was downloaded or verified because the guest target is unselected. The package URL, key fingerprint, checksum and package signature must be fixed and verified before any install. Manager/Indexer/Dashboard storage, data retention and network flows have not been sized for this host; a dedicated guest on D: does not solve the current low RAM headroom.
- Guest OS, guest RAM/disk, adapter, isolation and exact VM identity remain unknown. No supported target is selected. Do not choose CentOS 8 EOL or Metasploitable2 as a Wazuh manager target.

## Cổng đọc-only trước khi xin phê duyệt

1. Chủ dự án chỉ định đúng một VM/host target theo tên và ID; VM phải đang được chủ dự án cho phép kiểm tra.
2. Khi VM được chủ dự án tự khởi động, thu thập từ console của guest các thông tin chỉ đọc: `cat /etc/os-release`, `uname -m`, `free -h`, `df -h`, `ss -lntup`, và trạng thái/package hiện hữu. Không chạy lệnh cài đặt hoặc thay đổi cấu hình ở bước này.
3. Xác minh route/interface chỉ đọc; cần chứng minh guest không bridge ra mạng vật lý và không có forwarding ngoài phạm vi. Không dựa riêng vào sơ đồ.
4. Chốt release cụ thể, OS được hỗ trợ, thành phần phụ thuộc, resource budget, source/export và port trước khi điền approval bundle.
5. Sau khi phê duyệt đúng target và thay đổi, người vận hành thực hiện từng thao tác theo backup/rollback đã duyệt. Lệnh cài package, restart service, guest modification và network change chưa được phát hành trong runbook này vì chưa có target được chọn.

## Cổng M07 hiện tại

- Provider/service running-state snapshot was rerun at 15:14 UTC; both providers reported zero running VMs. The frontend test rerun passed 38/38 after a 2.43 GiB preflight. Resource-only samples then showed 1.68 GiB free at 15:43 and 2.18 GiB at 15:52:33 UTC. Backend pytest passed 144 + 13 subtests after a 4.90 GiB preflight at 22:16:56; post-suite resource-only sample was 5.42 GiB free at 22:18:34, but CPU samples remained 100%. These checks did not refresh service/provider state; defer further CPU-heavy work until load eases.
- Frontend tests are configured for one Node test worker. Backend pytest is invoked without xdist or parallel-worker flags. Defer builds/full suites if free RAM is below 2 GiB; while headroom remains unstable and CPU high, wait for a steadier sample before resource-intensive validation.
- Follow-up process counters at 22:24:39 UTC showed `MsMpEng` leading while total CPU remained 100%; no Python/pytest process remained. Do not terminate or reconfigure Windows Defender. Defer CPU-heavy checks until it subsides.
- Không có Manager API, CA, credentials, SSH host key, restricted reader hoặc alerts file để xác minh live.
- `M07-006` dry-run cài đặt chưa chạy vì chưa có target OS/version được chọn; không có script cài đặt nào được chạy.
- Cần chủ dự án nêu target cụ thể và phê duyệt riêng các mục tương ứng trong [OWNER-APPROVAL.md](../../tickets/m07-m10/OWNER-APPROVAL.md). Không gửi password/key vào chat.
