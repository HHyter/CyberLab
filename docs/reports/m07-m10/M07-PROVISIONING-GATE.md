# M07 — Hướng dẫn xác minh và cổng triển khai Wazuh

## Cập nhật tương thích Wazuh theo tài liệu chính thức — 2026-12-20 22:07 UTC

- Wazuh 4.14.11 là patch mới nhất của nhánh 4.x theo [release notes 4.x](https://documentation.wazuh.com/current/release-notes/index-4x.html). Đây là candidate thích hợp hơn 5.0 cho adapter hiện tại: CyberLab chấp nhận metadata của Wazuh 4.x và SFTP collector giới hạn file ở `/var/ossec/logs/alerts/alerts.json`; chưa xác nhận tương thích với path/contract 5.x.
- Tài liệu Wazuh 4.14 định nghĩa Wazuh Server là Manager + Filebeat; Filebeat chuyển alerts/archive sang Indexer. Manager Indexer connector có thể đặt `no` nếu không dùng vulnerability detection, nhưng tài liệu không xác nhận topology production-supported “Manager + Agent, không Filebeat và không Indexer”. Vì vậy direct local-file Collector vẫn cần isolated guest smoke test trước khi coi topology là supported. ([4.14 server installation](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html), [4.14 Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html))
- Wazuh 5.0.0 đã được phát hành và thay đổi luồng xử lý: Manager gửi trực tiếp tới Indexer, đồng thời Manager không khởi động nếu thiếu Indexer password/certificates. Không có Wazuh Indexer trong kiến trúc/footprint hiện được xét; 5.0 không phải đường “nhẹ” có thể cài vào guest 4 GiB/2 vCPU theo cấu hình hiện tại. ([5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html))
- Wazuh 4.14 Quickstart khuyến nghị 4 vCPU/8 GiB/50 GB cho 1–25 agents khi chạy **all-in-one Server + Indexer + Dashboard**; không dùng con số đó để kết luận Manager-only có thể chạy trong 4 GiB. ([4.14 Quickstart sizing](https://documentation.wazuh.com/4.14/quickstart.html))
- Kết luận vận hành: giữ Wazuh 4.14.11 làm candidate để kiểm tra isolated Manager + Agent + direct-file Collector; package signature, guest OS/resources/isolation và khả năng topology này vẫn chưa xác minh. Không tải/cài package, không start guest và không tạo event trong lượt này.

## Bổ sung rà soát tích hợp cuối — 2026-12-20 UTC

- PostgreSQL 18.7 vẫn Running và đã xác minh kết nối read-only tới `cyberlab`; runtime role không superuser/DDL. Production DB còn revision `20261219_02`.
- Snapshot host mới: 15.19 GiB RAM tổng, 5.47 GiB trống, CPU 39%, D: còn 127.63 GiB; không có Windows Wazuh service. RAM còn dưới ngưỡng preflight 6 GiB để start guest 4 GiB.
- Mẫu resource-only tiếp theo lúc 2026-12-20 20:51 UTC: 5.25 GiB RAM trống/15.19 GiB, CPU 34%, D: 127.63 GiB. Chưa đạt ngưỡng 6 GiB; không khởi động guest hoặc chạy thêm build/test nặng.
- Mẫu read-only mới nhất lúc 2026-12-20 21:07:24 UTC: 5.79 GiB RAM trống/15.19 GiB; CPU 3 mẫu là 2.85%, 3.48%, 0.91% (trung bình 2.41%); D: còn 127.63 GiB; không có service `Wazuh*`. RAM vẫn dưới ngưỡng preflight 6 GiB, nên không bật guest.
- Refresh resource/provider lúc 2026-12-20 21:15:41 UTC: 5.68 GiB RAM trống/15.19 GiB; CPU 11%, 9%, 22% (mean 14%); D: còn 127.63 GiB; `vmrun -T ws list` báo 0 VM, VirtualBox `list runningvms` báo 0, Wazuh Windows services = 0. Đây là read-only; guest vẫn tắt do dưới 6 GiB. Gpg4win 5.1.2 chỉ được tra metadata Winget, chưa cài; OpenPGP verification vẫn NOT RUN.
- Repository APT qua HTTPS công bố metadata cho `wazuh-manager=4.14.11-1`, amd64, file `pool/main/w/wazuh-manager/wazuh-manager_4.14.11-1_amd64.deb`, kích thước 642,427,378 byte, trường SHA-256 `73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167`. Metadata gzip 61,476 byte được đọc trong bộ nhớ, không tải package `.deb`. Chưa có `gpg`/`gpgv` trên PATH; chữ ký InRelease và package hash vì vậy **chưa được xác minh mật mã**. Xem TV-19A.
- Không đăng nhập guest, không cài Manager/Agent, không mở port, không sinh alert thật. Source/runtime parity chưa đạt; xem `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.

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
- Wazuh 4.14.11 vẫn là candidate phù hợp API 4.x, nhưng rà soát sát tài liệu cho thấy giới hạn rõ hơn: trang server installation định nghĩa Wazuh Server là Manager + Filebeat; từng package được cài riêng và Filebeat chuyển alerts/events tới Indexer. Tài liệu cho phép bỏ qua cấu hình Indexer khi không dùng vulnerability detection và cho phép tắt Manager Indexer connector, nhưng không xác nhận rõ deployment Manager không Filebeat là topology được hỗ trợ. Do Collector đọc local JSON, đây là giả thuyết kỹ thuật cần smoke-test trên guest cô lập sau khi guest được xác thực; chưa được gọi là PASS/support-confirmed. Quickstart chỉ khuyến nghị all-in-one 4 vCPU/8 GiB/50 GB; Manager-only sizing vẫn UNKNOWN.
- HTTP-read của metadata APT cho bản `4.14.11-1` amd64 trả kích thước 642,427,378 byte và SHA-256 `73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167`. Chưa tải `.deb`; không có GPG verifier nên `InRelease`/package signature chưa được kiểm tra. Đây chỉ là artifact discovery, không phải provenance PASS. Chỉ tiếp tục signature verification sau khi xác định OS/architecture đích.
- Official package documentation describes SHA-512 verification and Wazuh GPG signatures, but no exact OS/architecture package was downloaded or verified because the guest target is unselected. The package URL, key fingerprint, checksum and package signature must be fixed and verified before any install. Manager/Indexer/Dashboard storage, data retention and network flows have not been sized for this host; a dedicated guest on D: does not solve the current low RAM headroom.
- Guest OS, guest RAM/disk, adapter, isolation and exact VM identity remain unknown. No supported target is selected. Do not choose CentOS 8 EOL or Metasploitable2 as a Wazuh manager target.

## Cổng đọc-only trước khi xin phê duyệt

1. Chủ dự án chỉ định đúng một VM/host target theo tên và ID; VM phải đang được chủ dự án cho phép kiểm tra.
2. Khi VM được chủ dự án tự khởi động, thu thập từ console của guest các thông tin chỉ đọc: `cat /etc/os-release`, `uname -m`, `free -h`, `df -h`, `ss -lntup`, và trạng thái/package hiện hữu. Không chạy lệnh cài đặt hoặc thay đổi cấu hình ở bước này.
3. Xác minh route/interface chỉ đọc; cần chứng minh guest không bridge ra mạng vật lý và không có forwarding ngoài phạm vi. Không dựa riêng vào sơ đồ.
4. Chốt release cụ thể, OS được hỗ trợ, thành phần phụ thuộc, resource budget, source/export và port trước khi điền approval bundle.
5. Sau khi phê duyệt đúng target và thay đổi, người vận hành thực hiện từng thao tác theo backup/rollback đã duyệt. Lệnh cài package, restart service, guest modification và network change chưa được phát hành trong runbook này vì chưa có target được chọn.

## Host/Wazuh preflight refresh — 2026-12-20 22:11 UTC

- Read-only host snapshot: RAM trống 5.62/15.19 GiB; CPU 2.2%, 10.5%, 4.7% (trung bình 5.8%); ổ D: còn 127.62 GiB. VMware/VirtualBox đều 0 VM running, không có Windows Wazuh service. Guest-start gate 6 GiB chưa đạt.
- Tài liệu chính thức mới đối chiếu: 4.14.11 là candidate cho collector 4.x; Manager + Agent không Filebeat/Indexer chưa được xác nhận hỗ trợ. 5.0 yêu cầu Indexer credentials/certificates. Không có package/signature được xác minh; không cài Wazuh.

## Cổng M07 hiện tại

- Provider/service running-state snapshot was rerun at 15:14 UTC; both providers reported zero running VMs. The frontend test rerun passed 38/38 after a 2.43 GiB preflight. Resource-only samples then showed 1.68 GiB free at 15:43 and 2.18 GiB at 15:52:33 UTC. Backend pytest passed 144 + 13 subtests after a 4.90 GiB preflight at 22:16:56; post-suite resource-only sample was 5.42 GiB free at 22:18:34, but CPU samples remained 100%. These checks did not refresh service/provider state; defer further CPU-heavy work until load eases.
- Frontend tests are configured for one Node test worker. Backend pytest is invoked without xdist or parallel-worker flags. Defer builds/full suites if free RAM is below 2 GiB; while headroom remains unstable and CPU high, wait for a steadier sample before resource-intensive validation.
- Follow-up process counters at 22:24:39 UTC showed `MsMpEng` leading while total CPU remained 100%; no Python/pytest process remained. Do not terminate or reconfigure Windows Defender. Defer CPU-heavy checks until it subsides.
- Không có Manager API, CA, credentials, SSH host key, restricted reader hoặc alerts file để xác minh live.
- `M07-006` dry-run cài đặt chưa chạy vì chưa có target OS/version được chọn; không có script cài đặt nào được chạy.
- Cần chủ dự án nêu target cụ thể và phê duyệt riêng các mục tương ứng trong [OWNER-APPROVAL.md](../../tickets/m07-m10/OWNER-APPROVAL.md). Không gửi password/key vào chat.

## Current Wazuh/guest verification — 2026-12-21 12:51 UTC

- Corrected sizing from archived official Wazuh 4.14 docs: Wazuh Server's Manager component minimum is 2 GiB RAM/2 CPU; recommended is 4 GiB/8 CPU. Its `/var/ossec` volume needs at least 20 GB free before its first start. The all-in-one Quickstart recommendation for 1–25 agents is 8 GiB/4 vCPU/50 GB. The VM's configured 4 GiB/2 vCPU reaches only the Manager minimum, and guest free resources/OS remain unknown.
- VMware Tools returned an address for the owner-opened VM, withheld from reports. Host TCP checks to ports 22 and 55000 both returned closed. No authentication was attempted; this does not establish guest package state or exclude loopback listeners.
- The candidate remains Wazuh 4.14.11 for the existing 4.x API/`alerts.json` contract. Manager-only without Filebeat/Indexer is still a hypothesis until a live smoke test. Package checksum/GPG signature verification is **NOT RUN**. No guest service, SSH, firewall, network, package or VM state was changed.
- Exact next evidence is guest console output for OS release/architecture, RAM, `/` and `/var/ossec` disk space, interfaces, routes, listeners, service/package state, and isolation. Obtain via owner login; then prepare an exact, approval-scoped deployment and rollback packet.

Sources: [Wazuh 4.14 Server requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html), [Wazuh 4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [4.14 Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), [4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html).

## Artifact integrity follow-up — 2026-12-21 13:14 UTC

- Official HTTPS HEAD returned 200 for the 4.14.11-1 Ubuntu amd64 Manager/Agent packages and their `.sha512` sidecars. Manager size: 642,427,378 bytes; Agent: 13,673,850 bytes.
- Both package files were downloaded to `%TEMP%` and their SHA-512 hashes matched the fetched official sidecars (**PASS — published checksum match**). Manager transfer reset after 584,991,892 bytes; `Accept-Ranges: bytes` was present and curl resumed successfully. No package was executed or installed.
- GPG signature was **NOT RUN** because host `gpg`/`gpgv` tools are absent. Do not claim the same-origin sidecar is an independent signature. No system verifier was installed. Public packages remain in `%TEMP%`, outside Git; host policy rejected the cleanup operation.
- Guest OS/architecture/resource/routes/isolation and supported no-Filebeat topology remain unverified. Proceed only with guest facts, then exact target-specific rollout/rollback and approval before SSH/API/firewall/service changes.

## Runtime/guest refresh — 2026-12-21 13:45 UTC

- Production app/database parity is currently verified read-only at Alembic `20261221_03`; this does not open the Wazuh provisioning gate. PostgreSQL is Running, app listeners remain loopback-only, and no migration/data write occurred.
- The owner-opened Ubuntu guest is running, but no guest-side OS, architecture, free RAM/disk, route, listener or isolation evidence has been received. Host free RAM is 3.78 GiB. TCP/22 and TCP/55000 were previously closed; no SSH or API trust has been established.
- Official package SHA-512 sidecar comparisons PASS. Embedded package GPG signature verification remains NOT RUN because no verifier is available. No install, network change, VM operation or genuine FIM event occurred; the provisioning gate remains BLOCKED.

## Dedicated Manager VM and provenance refresh — 2026-12-21 15:35 UTC

- Owner-selected target changed: do not install on Ubuntu 26.04. A separate Ubuntu Server 24.04.5 amd64 VM named `dedicated Wazuh VM` is prepared with 2 vCPU, 4096 MiB RAM, a growable 60 GB SCSI disk on D:, VMware NAT plus existing VMnet1 host-only, EFI Secure Boot, and no bridged NIC. The VMX/VMDK/ISO are outside the repository. Existing virtual-network configuration was read only.
- The official Ubuntu 24.04.5 ISO has size 4,080,486,400 bytes. Ubuntu's signed SHA256SUMS verified with the Ubuntu CD Image Automatic Signing Key (2012); the ISO SHA-256 matches the signed manifest.
- Wazuh package GPG is now **PASS** (this supersedes the prior NOT RUN entry): verified official signing-key fingerprint, verified the Wazuh 4.x APT `InRelease`, matched the exact `wazuh-manager=4.14.11-1` amd64 artifact's size/SHA-256 to signed package metadata, and used `gpgv` on the embedded `_gpgbuilder` plus signed member hashes. No package was installed or executed.
- Current resources: D: 123.8 GiB free. Free host RAM samples after the ISO transfer were 5.75/5.79/5.79 GiB; latest single sample 5.92 GiB. The prior 6 GiB stable VM launch gate is not met; the new VM remains powered off and VMware running-list is zero. No user process was stopped.
- Wazuh 4.14 docs list Ubuntu 24.04 and Manager minimum 2 GB/2 CPU; recommended Manager sizing is 4 GB/8 CPU. The 4 GB/2 CPU VM meets minimum only; 20 GiB must remain free on the `/var/ossec` volume before first Manager start. Wazuh 5.0.0 is current overall; 4.14.11 is latest listed 4.x patch. Public OSS maintenance duration is not stated, and commercial support entitlement is contract-dependent.
- A local-file, no-Indexer Manager plan is documented: install only Manager, skip Filebeat, disable Indexer connector and vulnerability detection before startup. Alert JSON path matches the Collector contract. The live Manager-only no-Indexer startup remains **BLOCKED** until Ubuntu installation and resource/disk validation; the official server page describes Manager + Filebeat as the Wazuh Server and does not provide a separate no-Filebeat SLA profile.
- Required owner actions are limited to the low-RAM gate, interactive Ubuntu install/account creation, enabling SSH, and reporting sanitized guest OS/architecture/resource/network facts. See [M07-WAZUH-DEDICATED-VM.md](M07-WAZUH-DEDICATED-VM.md). No Manager/Agent, firewall rule, guest config, production DB, existing VM, event, or Git change occurred.

## PCIe fix và installer boot — 2026-12-21 16:04 UTC

- Sửa PCIe root-port/slot mapping riêng trên VM `dedicated Wazuh VM`; Workstation settings và `vmware.log` xác nhận 4096 MB/2 vCPU, NAT + VMnet1. Summary pane còn hiển thị stale 1 GB, nhưng actual VM config/log ghi 4096/4095 MB.
- Owner đã thử Power on đúng VM; sau 3 mẫu RAM host 4.07/4.06/4.05 GiB theo gate >=4 GiB, VM boot thành công tới Ubuntu Server 24.04.5 installer. Sau boot: 4.84/4.82/4.67 GiB; không VM nào khác chạy. Cổng >=2 GiB low-resource floor vẫn đạt.
- Installer dừng tại Profile configuration. Chưa ghi Ubuntu vào disk, tạo user, cài Wazuh, bật SSH, đổi firewall/network hoặc tạo alert. Tiếp theo owner nhập credentials ngay trong console, cài lên đúng virtual disk 60 GB mới và chọn OpenSSH; không gửi mật khẩu vào chat.
- Manager và Agent 4.14.11 artifacts: SHA-512 sidecars trước đó PASS; Manager embedded signature/member hashes PASS; lần này Agent embedded `_gpgbuilder` GPG PASS với official fingerprint và ba member digest/size. Không cài package.
- Candidate 4.14.11 stable 4.x theo release notes; 4.14.12 còn RC2 và 5.0.0 là dòng latest overall. Giữ 4.14.11 do Collector 4.x interface, với live no-Indexer smoke-test bắt buộc. Manager 2 GiB/2 CPU min, 4 GiB/8 CPU recommended, `/var/ossec` cần >=20 GiB free trước first start.
- Guest facts, SSH identity, Wazuh service/Collector/alert, VM lifecycle và owner acceptance vẫn BLOCKED/NOT RUN như từng tiêu chí; không migration hoặc production DB write.
## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.


## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Current provisioning checkpoint — 2026-12-22 04:42 UTC

- **PASS:** dedicated Ubuntu Server 24.04.5 guest and Wazuh Manager 4.14.11 now pass the host-initiated CA-verified API read and pinned read-only SFTP metadata smoke. Agent `000` is active as the 4.14 manager's built-in local self-monitor.
- The guest uses NAT plus VMnet1 and has no bridged NIC. NAT egress remains available; the checked configuration is not described as full egress-isolated.
- **BLOCKED:** Windows Agent installation needs Windows elevation; Manager ports 1514/1515 remain closed. No external Agent enrollment or FIM event is claimed.
- Collector is configured locally but disabled. Keep it disabled until the owner approves the exact FIM file operation and production ingestion check. Production head verification is PASS at `20261221_03`; no migration/write was run.
- Current safe independent work is complete. M07 owner acceptance remains pending.

### Authenticated read-only guest refinement — 2026-12-22 04:49 UTC

- Pinned SSH key-only reads succeed. Guest reports 3.20 GB RAM available and 46.48 GB root free after Manager installation.
- Manager and gateway service units are active; 1514/55000 bind VMnet1 and 55001 is loopback. No 1515 listener. Latest UFW read needs sudo authentication.
- This removes the earlier non-privileged SSH blocker; it does not authorize firewall edits, enrollment, FIM writes or Collector production ingestion.

### Host-only port reachability — 2026-12-22 04:54 UTC

- TCP-only probes: 22 and 55000 reachable; 1514 and 1515 no response; 55001 no response from host as expected for loopback bind. No data payload was sent.
- Manager FIM config is unreadable to the non-privileged SSH user. FIM configuration remains NOT RUN; no endpoint install or alert generation followed.

## Official Wazuh release and compatibility recheck — 2026-12-22 06:06 UTC

- Upstream release notes now list Wazuh 4.14.12 (released 2026-12-21) and Wazuh 5.0.0 (released 2026-12-15). The dedicated guest remains on the owner-selected and previously package-signature-verified 4.14.11-1 build. Therefore 4.14.11 is not the newest 4.x patch anymore. The checked public release notes do not state a community EOL date; commercial support remains contract-dependent, so do not claim an expiry or support entitlement that the sources do not establish.
- Upstream documentation is internally out of sync: the dedicated 4.14.12 release page and 4.14 package table show 4.14.12, while the main 4.x release index still lists only through 4.14.11. Treat 4.14.12 as an available newer patch, but do not claim the release index itself confirms it. Public support terms apply to paid subscriptions and define N/N-1 product scope; the local deployment's entitlement cannot be inferred without its contract.
- The official 4.14 package list includes 4.14.12 manager and agent packages for supported Ubuntu amd64 targets. Its 4.14.12 release notes include security hardening, including masking integration credentials in logs and changes to API privilege handling. The 4.14.12 package signature/digest and CyberLab Collector compatibility have **NOT RUN**; the patch has not been installed.
- Wazuh 5.0 is a new architecture and is not an in-place patch over this deployment. Its manager sends data to the Wazuh indexer, changes paths/ruleset and removes built-in agent `000`; its documented manager minimum is 8 GB RAM and 4 CPU cores. This guest is 4 GB/2 vCPU and the approved Manager-only plan excludes Indexer, so 5.0 is not a compatible immediate replacement. A 5.x move requires a separate resource/topology and CyberLab adapter decision.
- Keep the tested, approved 4.14.11 build in service for this goal. Optional 4.14.12 upgrade is intentionally deferred because the selected candidate was 4.14.11 and the owner directed that latest-version upgrade is not required; do not infer 4.14.11 is current/latest. If upgraded later, verify the exact package signature, backup the Manager configuration, run targeted API/SFTP/Collector regression, then perform a controlled package upgrade with rollback evidence.
- Sources: [4.14.12 release notes](https://documentation.wazuh.com/current/release-notes/release-4-14-12.html), [4.x release list](https://documentation.wazuh.com/current/release-notes/index-4x.html), [5.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [4.14 package list](https://documentation.wazuh.com/4.14/installation-guide/packages-list.html), [Wazuh support terms](https://wazuh.com/legal-resources/support-terms/).

### Latest guest/network verification — 2026-12-22 06:18 UTC

- Pinned SSH read-only verification confirms the Manager guest remains Ubuntu Server 24.04.5 amd64 with 2 vCPU/4 GiB RAM, about 3.02 GiB available memory, 46.46 GB free on `/var/ossec`, and active Wazuh Manager 4.14.11-1/API gateway.
- UFW is active: inbound default deny, outbound allow. Only TCP/22 and TCP/55000 from the Windows VMnet1 host are allowed. Host probes confirm those two host-only paths work; VMnet8/NAT ingress to them is denied. TCP/1514 is bound on VMnet1 but filtered; TCP/1515 has no listener.
- Guest default routing still uses NAT; no full egress-isolation claim is made. No firewall or service change was needed or performed. The separate Windows Agent still requires elevated install and a specifically scoped enrollment/transport gate.
## Runtime state refresh — 2026-12-22 15:27 UTC

- `dedicated Wazuh VM` đang chạy một instance; Manager 4.14.11-1 và gateway active. SSH key-only với pinned host key pass. Guest root volume/`/var/ossec` có khoảng 46.4 GB trống.
- Firewall hiện chưa cho host tới 1514; 1515 không listen. Port 55000 cho gateway hoạt động; internal 55001 loopback. `sudo -n` fail do cần owner authentication; không có guest firewall/listener change.
- Host Agent chưa cài vì shell không elevated. Đã verify MSI signature tại staging ngoài repo; package chưa execute. Việc tiếp tục đòi hỏi duyệt collection scope và quyền Admin/sudo.
