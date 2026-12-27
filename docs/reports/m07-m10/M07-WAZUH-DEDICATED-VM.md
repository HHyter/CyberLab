# M07 — Chuẩn bị VM Wazuh riêng

## Owner-provided firewall evidence and runtime recheck — 2026-12-25 11:01 UTC

- Owner-provided guest-console output confirms `wazuh-manager` active after restart; TCP/1514 listens on the host-only address with queue `0/128`.
- UFW is active, default deny incoming/allow outgoing/forwarding disabled. The only listed inbound rules are restricted to the Windows host-only source and `ens193`, TCP/22, 55000, 1514 and 1515. VMware NAT remains the default route, so full egress isolation is not proven.
- Read-only production validation confirms database `cyberlab/public`, runtime role `cyberlab_app`, loopback; Wazuh Agent 001 active at 4.14.11; cursor healthy/no-gap at EOF with no pending bytes. Production and isolated UAT API/UI health returned HTTP 200.
- The alert count is now 8,958, nine higher than the 10:52 snapshot; no current quiet-window claim. RAM is not a gate per the owner's later instruction. Owner selection of an exact VM/action, Narrator speech and M07–M14 acceptance remain open.

## Guest and inbound-boundary recheck — 2026-12-25 10:47 UTC

- Read-only pinned SSH confirms Ubuntu Server 24.04.5 LTS amd64; Manager service active; 2 vCPU/3.8 GiB guest RAM; root LV 55 GiB with 43 GiB free on `/var/ossec`; public host key fingerprint matches the previously reviewed value.
- Windows host-only TCP checks to 22, 1514, 1515 and 55000 succeed; the same checks to the guest's VMware NAT address fail. Listener 1514 and API 55000 bind host-only; 1515 and SSH 22 bind wildcard. The alerts source bind mount is read-only.
- UFW config defaults are readable as input DROP/output ACCEPT/forward DROP. The active rule list/status is not verified in this pass because interactive sudo is required. NAT remains the guest default route; full egress isolation is not claimed and no network change was made.
- Host has 2.54 GiB RAM available in the latest one-shot read, below the active goal's ≥4 GiB stable guest-start gate. No VM job or power action was submitted.

## Live integration revalidation — 2026-12-25 10:36 UTC

- **PASS — deployed services:** the approved Ubuntu Server guest still runs Wazuh Manager `4.14.11-1`; the Windows Agent `cyberlab-windows-host` is connected. No Wazuh package was reinstalled or upgraded.
- **PASS — Collector:** production `cyberlab/public` remains on Alembic `20261221_03`; target, loopback and runtime-role guards passed. The read-only Collector is enabled and its gap-rebaseline cursor is healthy at verified source EOF, with historical rows preserved and no source-history import.
- **PASS — genuine event:** the approved benign Windows FIM marker produced production alert `8521` (rule 554, level 5), linked Incident `1`, matching notification and audit. The temporary acceptance policy is disabled; the marker was retained to avoid a delete event.
- **FIX/PASS — SSH churn:** Collector reuses a pinned read-only SFTP session and cleans up/reconnects on failure or shutdown. Parser/SFTP 37/37 and isolated PostgreSQL Collector tests 43/43 passed; Ruff/Mypy passed. The production alert count remained stable after restart.
- **OPEN:** Wazuh is one 4.14 patch behind the 4.14 release index; no update was authorized or attempted. Current Windows host free RAM was 2.41 GiB at 10:36 UTC, below the active goal's 4 GiB guest-start gate. No additional VM was started. Narrator speech, an owner-selected app-mediated VM action and owner acceptance remain open.

**Cập nhật:** 2026-12-25 10:36 UTC
**Phạm vi:** chuẩn bị VM `dedicated Wazuh VM` và xác minh nguồn Wazuh Manager 4.14.11. Không cài lên Ubuntu 26.04 hiện có, không cài Indexer/Dashboard, không thay đổi database, VM khác hoặc cấu hình host network.

## Trạng thái hiện tại

- Guest đã chạy Ubuntu Server 24.04.5 amd64, 2 vCPU/3.8 GiB RAM. Owner-provided read-only facts xác nhận NAT + VMnet1, không có bridge, root LV 55 GiB và 48,322,830,336 bytes trống. NAT vẫn cho outbound traffic; không gọi đó là full network isolation.
- Host key được pin và đối chiếu. TCP/22 trên host-only reachable; key-only login bị từ chối. Bootstrap có thể dùng prompt SSH/sudo tương tác nhưng chưa chạy vì chưa có phiên xác thực an toàn.
- Local provisioning preflight PASS; Wazuh bootstrap tests **20/20 PASS**, PowerShell parse/Bash syntax PASS. No-apply preflight không kết nối hoặc ghi vào guest.
- SFTP configuration has been prepared: unique reader key, verified guest key mapped to the host-only guest IP, `from=` restriction, public-key-only forced `internal-sftp -R`, root-owned chroot and read-only bind mount for the existing alerts directory. These are implementation/test results only; no chroot, mount or SSH drop-in exists on the guest yet.
- Dedicated Wazuh API Collector identity, credential rotation, effective RBAC and live gateway denial checks are still **NOT RUN**. The 20 unit tests validate the local gateway route allowlist, not live Wazuh RBAC.
- **Live Manager install/start, SFTP/API checks, Agent, Collector, PostgreSQL ingestion, genuine FIM alert and owner acceptance: NOT RUN/BLOCKED.**

## Quyết định và tương thích

- Dùng Ubuntu Server 24.04.5 LTS amd64. Tài liệu phiên bản Wazuh 4.14 liệt kê Ubuntu 24.04 trong hệ điều hành hỗ trợ cho server; Ubuntu 26.04 không nằm trong danh sách đó. Xem [Wazuh 4.14 server requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html).
- `wazuh-manager=4.14.11-1` là gói Manager 4.x mới nhất được release notes liệt kê, phát hành ngày 2026-11-25. Wazuh 5.0.0 đã phát hành ngày 2026-12-15 và là dòng hiện hành; 4.14.11 vì vậy được chọn vì Collector CyberLab yêu cầu contract Wazuh 4.x và file `/var/ossec/logs/alerts/alerts.json`, không phải vì đây là dòng mới nhất. Tài liệu 5.0 yêu cầu deployment mới khi chuyển từ 4.x, đổi các đường dẫn cài đặt và hướng dẫn migration riêng từ Wazuh 4.14; không nên dùng 5.0 với Collector hiện tại trước khi cập nhật và kiểm thử contract. Tài liệu công khai đã kiểm tra không nêu ngày EOL cụ thể cho 4.x, do đó báo cáo chỉ xác nhận release-list status, không tuyên bố thời hạn hỗ trợ. Xem [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [current release notes](https://documentation.wazuh.com/current/release-notes/index.html) và [migration guide](https://documentation.wazuh.com/current/migration-guide/index.html).
- Tài liệu công khai xác nhận Manager tối thiểu 2 GB RAM/2 CPU, khuyến nghị 4 GB/8 CPU, và yêu cầu ít nhất 20 GB trống trên volume chứa `/var/ossec` trước lần Manager start đầu tiên. VM 4 GB/2 CPU đạt mức tối thiểu, nhưng CPU thấp hơn mức khuyến nghị. Cấu hình Manager-only và tải một Collector nhẹ vẫn cần smoke test thật; không suy luận hiệu năng chỉ từ thông số cấu hình.
- Quickstart 4.14 khuyến nghị 4 vCPU/8 GiB/50 GB cho 1–25 agents vì đó là Manager + Indexer + Dashboard. Đây không phải sizing trực tiếp cho VM Manager-only.
- Wazuh 4.14 cài Manager và Filebeat riêng. Manager ghi alert mặc định vào `alerts.json`; tài liệu cho phép bỏ cấu hình Indexer khi không dùng vulnerability detection. Phương án dự kiến là chỉ cài package Manager, không cài Filebeat, đặt Indexer connector và vulnerability detection ở trạng thái disabled trước first start. Điều này phù hợp dữ liệu mà Collector đọc, nhưng topology Manager không Filebeat chưa được vendor mô tả là một deployment profile có SLA riêng. Chỉ live smoke test mới xác nhận Manager thực sự khởi động độc lập trên VM này. Không bật vulnerability detection vì nó cần Indexer.
- Trạng thái hỗ trợ: release và tài liệu 4.14.11 vẫn được Wazuh công bố; 5.0.0 là N hiện hành và 4.14 là N-1. [Support terms hiện hành trên website Wazuh (bản September 2024)](https://wazuh.com/legal-resources/support-terms/) quy định Professional Support/Maintenance áp dụng cho N hoặc N-1 nếu có hợp đồng/Subscription phù hợp. Không có bằng chứng môi trường này có entitlement đó; không tìm thấy ngày OSS EOL công khai riêng. Vì vậy 4.14.11 là release được phát hành và còn nằm trong dải N-1 của điều khoản thương mại công bố, nhưng không thể khẳng định dự án này được Wazuh hỗ trợ thương mại.

## Xác minh package và ISO

| Assertion | Kết quả | Evidence |
|---|---|---|
| Ubuntu ISO provenance | **PASS** | Official `SHA256SUMS.gpg` xác minh bằng Ubuntu CD Image Automatic Signing Key (2012); SHA-256 ISO khớp signed manifest: `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8`; 4,080,486,400 bytes. |
| Wazuh signing-key identity | **PASS** | Official key fingerprint `0DCF CA55 47B1 9D2A 6099 5060 96B3 EE5F 2911 1145`, matching Wazuh package documentation. |
| Wazuh repository metadata signature | **PASS** | `gpgv` verified official 4.x APT `InRelease` with the above key. |
| Exact Manager package metadata | **PASS** | Signed APT metadata identifies package `wazuh-manager`, version `4.14.11-1`, amd64, 642,427,378 bytes, SHA-256 `73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167`; downloaded artifact matched size and digest. |
| Embedded DEB signature and member integrity | **PASS** | `gpgv` validated `_gpgbuilder`; all member SHA-1 values matched the signed member list. No package was installed or executed. |
| Manager-only runtime | **BLOCKED** | Ubuntu guest has not been installed or started. Package signatures establish provenance, not successful startup or no-Indexer compatibility. |

The signing procedure follows Wazuh's [DEB signature verification instructions](https://documentation.wazuh.com/4.14/deployment-options/offline-installation/step-by-step.html). Manager package and verification artifacts remain outside the Git repository. No credentials or private keys were used.

## VM và tài nguyên

- VMware Workstation 26.0.0 executables were found at the host's installed location and verified by read-only version/inventory commands.
- Created a new VM definition named `dedicated Wazuh VM` with 2 vCPU, 4096 MiB RAM, EFI Secure Boot, and one 60 GB growable/sparse SCSI disk. The disk maximum is 60 GB; its initial host allocation is about 7.6 MiB. It is stored outside the CyberLab repository on D:.
- Attached the official Ubuntu Server 24.04.5 ISO. NIC 1 is VMware NAT (VMnet8); NIC 2 is existing host-only VMnet1. No bridged adapter is configured. Existing virtual-network definitions were read only and were not changed.
- Host preflight: D: initially had 127.61 GiB free; after ISO download and VM files it had 123.8 GiB free. Host RAM samples were 6.17/6.16/6.17 GiB during the initial preflight and 5.75/5.79/5.79 GiB after the transfer. Latest single sample was 5.92 GiB. The 6 GiB stable launch threshold is not currently met, so the new VM was **not powered on**. `vmrun list` showed 0 running VMware VMs at the latest inventory check.
- No Wazuh Manager service, guest package, firewall rule, network setting, existing VM, production database, or Git history was changed.

## Thiết kế kết nối Manager–Collector

- NAT supplies outbound package/update access. Host-only provides a private host-to-guest path; no physical LAN bridge.
- Before first Manager start, verify the actual free bytes on the volume containing `/var/ossec` are at least 20 GiB. A 60 GB thin virtual capacity does not prove guest free space.
- Bind Wazuh API HTTPS on TCP/55000 only to the verified host-only guest address. Keep TLS verification enabled and make the certificate SAN match the Collector URL. Permit the Windows host only; do not open the API to NAT/physical networks.
- Use a separate key-only SSH/SFTP identity for Collector, pin the SSH host key, and limit reads to active/rotated `alerts.json`. Do not grant shell, forwarding, or broad root access. Confirm actual file/directory permissions before enabling Collector.
- Do not open Agent ports 1514/1515 in this Manager-only phase. No Wazuh Agent is included in this VM preparation. A genuine alert test requires a separately approved, installed agent/event source later; do not fabricate one.

## Owner steps còn bắt buộc — cập nhật 2026-12-21 16:20 UTC

Guest đã boot Ubuntu Server 24.04.5 và console cho thấy shell đăng nhập; không cần cài desktop. Host TCP/22 trả lời qua NAT, nhưng SSH host key chưa được pin. Lần chụp tự động mới nhất bị lệch: cây accessibility báo VMware nhưng ảnh trả về cửa sổ ChatGPT; không có phím/lệnh nào được gửi. Vì vậy guest-side facts vẫn cần chạy trực tiếp từ console.

Tại dấu nhắc Ubuntu đang mở, chạy nguyên block chỉ đọc dưới đây. Chia sẻ output để xác minh; có thể che public address/gateway nếu xuất hiện, nhưng giữ quan hệ interface/route. Không gửi mật khẩu, private key hay dữ liệu đăng nhập. Không có lệnh nào cài gói hoặc sửa cấu hình.

```bash
cat /etc/os-release
dpkg --print-architecture
nproc
free -h
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
findmnt -T /
df -hT /
df -B1 --output=source,size,used,avail,target /
ip -brief address
ip route
ss -lntup
systemctl is-active ssh || true
for key in /etc/ssh/ssh_host_ed25519_key.pub /etc/ssh/ssh_host_ecdsa_key.pub /etc/ssh/ssh_host_rsa_key.pub; do if [ -r "$key" ]; then ssh-keygen -lf "$key"; fi; done
dpkg-query -W -f='${Package} ${Version}\n' 'wazuh-*' 2>/dev/null || true
```

Trước Manager first start, phải xác minh volume tương ứng với `/var/ossec` còn ít nhất 20 GiB trống. Guest login banner hiện báo `/` 27.86 GB, trong khi VM disk cấu hình 60 GiB; exact `df` và partition layout chưa có. Sau guest facts, host-key fingerprint phải được pin trước khi bật SSH automation. Manager/Agent install và API/Collector config vẫn là các bước riêng có approval gate.

## Trạng thái tại checkpoint 2026-12-21 15:35 UTC (đã được cập nhật)

- **PASS:** Ubuntu ISO checksum/signature; Wazuh repository signature; exact Manager package digest and embedded signature; VM definition matches requested CPU/RAM/disk and non-bridged network profile; D: capacity.
- **BLOCKED:** boot/install Ubuntu, guest resource and network facts, first Manager start, Manager-only no-Indexer runtime smoke, secure SSH/SFTP/API setup, genuine event and live Collector integration.
- **NOT RUN:** no production DB writes/migrations, no real alert generation, no Indexer/Dashboard/Prometheus/Grafana install, no Agent install, no existing VM operation, no Git stage/commit/push.
- **Final recommendation:** preparation is ready for the owner's Ubuntu installation. M07 live acceptance is not ready and must remain pending until the new guest and runtime integration are verified.

## PCIe recovery và Ubuntu boot — 2026-12-21 16:04 UTC

- Root cause của hộp thoại VMware là hai VMXNET3 adapters dùng PCI slots 21/22 mà VM chưa khai báo PCIe root ports. Chỉ VM mới `dedicated Wazuh VM` được chỉnh: khai báo root ports `pciBridge4`–`pciBridge7`, chuyển hai NIC sang slot 1184/1216, chuyển USB slot sang 32. Backup VMX trước sửa nằm cạnh VMX ngoài repository.
- Trước khi start, `vmrun list` có 0 VM; host RAM trống 4.07/4.06/4.05 GiB trong ba mẫu 3 giây. Mức này đạt gate 4 GiB của active goal; owner trước đó đã thao tác Power on đúng VM này. Không tác động các VM khác.
- Workstation Settings ghi 4096 MB/2 vCPU, NAT + VMnet1; `vmware.log` xác nhận cấu hình `memsize=4096` và guest memory 4095 MB. Summary pane vẫn hiển thị 1 GB dù field cấu hình và log đúng 4 GiB; đây là UI summary không đồng bộ, không phản ánh cấu hình VM đã nạp.
- VM đã vượt lỗi PCIe và boot ISO chính thức tới Ubuntu Server 24.04.5 LTS installer. Installer hiện dừng tại Profile configuration trước thao tác cài hệ điều hành; chưa nhập credential, chưa xác nhận ghi OS vào virtual disk và không cài Wazuh. Sau boot, host RAM trống 4.84/4.82/4.67 GiB; D: còn 119.8 GiB. Chỉ `dedicated Wazuh VM` đang chạy.
- **PASS:** PCIe startup regression; exact VM dimensions/network attachment; Ubuntu Server 24.04.5 installer boot.
- **BLOCKED:** owner phải tự chọn username/mật khẩu sudo và xác nhận Ubuntu cài lên virtual disk mới 60 GB; bật OpenSSH trong installer. Sau đó cần guest facts, SSH host-key pinning và kiểm tra mạng/storage thật.
- **NOT RUN:** Wazuh Manager/Agent install/start, firewall/API/SFTP config, Collector connection, genuine FIM event, DB write, VM lifecycle UAT và Git operations.
- Wazuh Agent 4.14.11 DEB embedded `_gpgbuilder` signature đã **PASS** với official Wazuh key fingerprint `0DCFCA5547B19D2A6099506096B3EE5F29111145`; gpgv xác nhận Good signature và ba signed member hashes/sizes của `debian-binary`, `control.tar.gz`, `data.tar.gz` đều khớp. Artifact còn ở `%TEMP%`, ngoài Git, chưa cài.
- Version review: official release notes ghi 4.14.11 (25 Nov 2026) là stable 4.x gần nhất trong danh sách; 4.14.12 vẫn là RC2 ở mốc này, còn Wazuh 5.0.0 là latest overall. Giữ candidate 4.14.11 theo Collector 4.x contract; không tuyên bố entitlement thương mại. Wazuh 4.14 Manager floor là 2 GiB/2 CPU, recommendation 4 GiB/8 CPU, 20 GiB free trên volume `/var/ossec` trước first Manager start. Manager-only/no-Indexer/no-Filebeat vẫn cần live smoke test.

## Low-resource follow-up sau installer init — 2026-12-21 16:06 UTC

- Ba mẫu RAM host sau khi Ubuntu installer init xong: 2.14/2.14/2.14 GiB; một mẫu gần nhất 2.27 GiB. Vẫn trên 2 GiB floor nhưng chỉ còn headroom nhỏ. Không chạy build/test nặng hoặc Manager install; không dừng process của owner.
- `dedicated Wazuh VM` là VM duy nhất chạy. VMware giữ `vmem` 4.00 GiB; VMDK mới vẫn khoảng 0.01 GiB, tức chưa có Ubuntu disk install. D: hiện trống 116.39 GiB. Installer đứng chờ owner ở Profile configuration.
- Giữ VM nguyên trạng cho owner hoàn tất credential/storage/OpenSSH bước. Nếu RAM xuống dưới 2 GiB, hoãn workload mới và đánh giá suspend/shutdown an toàn của đúng VM này trước khi làm tiếp.

## Host headroom recovery — 2026-12-21 16:07 UTC

- Host free RAM has recovered to 2.76 GiB while `dedicated Wazuh VM` remains the sole running VM. Installer is still awaiting owner input; no additional workload or installation was started.

## Wazuh package placement constraint — 2026-12-21 16:08 UTC

- Static inspection of the signed 4.14.11-1 DEB control metadata: `wazuh-manager` depends on `libc6 (>= 2.7), lsb-release, debconf, adduser` and **Conflicts: wazuh-agent**; `wazuh-agent` depends on those plus `procps` and **Conflicts: wazuh-manager**. The two packages cannot coexist on one OS instance.
- Keep the dedicated `dedicated Wazuh VM` guest Manager-only for Collector. M08 requires a separate supported agent endpoint; no current VM is inferred suitable from its inventory label. `Metasploitable2` remains excluded, and no other VM/host package was changed.
- No Agent target is selected yet. Before install, verify that target's exact OS/architecture and isolation, decide its host-only path to Manager, and approve only the required 1514/1515 exposure and enrollment changes. Do not install an Agent on the Manager guest.
- This is control-metadata inspection only; no package install, apt dependency resolution, network/firewall change, DB write, or VM action was performed during this check.

## Ubuntu Server first boot and host reachability — 2026-12-21 16:20 UTC

- The owner-visible VMware console now shows a logged-in Ubuntu Server 24.04.5 LTS guest (`x86_64`, kernel `6.8.0-155-generic`); this supersedes the earlier installer-profile and “guest not installed” checkpoints. The VM intentionally has no desktop environment: CyberLab is the management GUI and Wazuh Dashboard is out of this deployment scope.
- Console status shows a 27.86 GB root filesystem with 23.2% used. The VMware virtual disk is configured for 60 GiB, so the guest partition/filesystem layout must be inspected before deciding that Wazuh’s 20 GiB free-space gate is met. The console’s rounded summary is not an exact `df` measurement.
- Read-only `vmrun getGuestIPAddress` returned a guest address on VMware NAT (VMnet8). A host TCP probe to guest port 22 succeeded through the host VMnet8 adapter. VMX readback confirms one NAT NIC and one custom VMnet1 NIC; neither is bridged. WSL OpenSSH `ssh-keyscan` obtained the ED25519 key; it matches the public key printed by cloud-init in the owner console screenshot. Its fingerprint was pinned under alias `cyberlab-wazuh` in the user-local `.ssh/known_hosts.cyberlab-wazuh` outside Git. This does not establish authenticated SSH, the guest’s VMnet1 address, guest routes/listeners, or egress isolation.
- Host free RAM was about 2.71 GiB in the latest sample, below the 4 GiB preflight target. No Wazuh installation or other heavy task was started.
- No guest credential or client private key was received/stored and no SSH login was attempted. Only the public server host key was pinned. No package/service/firewall/network change was made; no Wazuh package was installed; no database or existing VM was changed.
- The owner now explicitly directed completion to continue without waiting for more free host RAM. After the read-only guest facts below, proceed with the Manager installation/configuration in this dedicated VM; do not treat the host RAM threshold as a new approval gate. Agent 4.14.11 cannot coexist with Manager 4.14.11 on one OS due to the signed package’s `Conflicts` metadata.

## Read-only host and package recheck — 2026-12-21 16:37 UTC

- Host RAM is 2.54/15.19 GiB free and D: has 115.32 GiB free. `vmrun list` still shows exactly one running VM, `dedicated Wazuh VM`. The owner has instructed us to continue without waiting for a larger host free-RAM sample; the measurement is retained for diagnosis. No second VM or resource-intensive host workload was started.
- Host listeners remain limited to loopback for PostgreSQL 5432 and CyberLab ports 5173/5174/8000/8011. No host Wazuh service or host listener on 55000/1514/1515 was found. These host-side checks do not establish guest listener state.
- Re-read the already signature/hash-verified Manager 4.14.11-1 DEB, without installing it. Package metadata confirms no Filebeat package dependency and `Conflicts: wazuh-agent`. Its shipped `ossec.conf` enables JSON alerts, vulnerability detection, the indexer connector, agent listener 1514 and enrollment listener 1515 by default; the default file has no explicit guest-interface bind. Therefore first start must remain gated on guest free-space verification and a reviewed minimal config that disables unused indexer/vulnerability functionality and binds any retained listener only to the verified lab interface. No claim is made that no-Indexer runtime is already proven.
- The exact guest facts still need to be read in its logged-in console: partition and free bytes (especially the volume containing `/var/ossec`), RAM, both interface addresses, routes, listeners and SSH status. Host key is pinned, but no SSH user authentication was attempted. No Manager install, service start, firewall/network change, Agent install, database write or real alert occurred.

## Agent endpoint selection and MSI provenance — 2026-12-21 16:45 UTC

- Selected the Windows host as the separate Wazuh Agent endpoint to avoid powering another VM or installing an agent on the Manager guest. `Win32_OperatingSystem` reports Windows 11 Pro x64, build 26300; `Get-ComputerInfo`/registry retain the legacy `Windows 10 Pro` product string while reporting DisplayVersion 26H2. Wazuh 4.14 Windows guidance covers Windows 11 generally; the host remains an endpoint candidate pending the Manager’s verified VMnet1 address and the narrow FIM configuration.
- Downloaded the official `wazuh-agent-4.14.11-1.msi` to the Windows temporary directory only (6,111,232 bytes). Windows Authenticode status **Valid**, signer `Wazuh, Inc`; SHA-512 `ef7416efc09b01267a9fbccb40b64512c57743aa1f7d41800148f61778b2c2757b44fbcc6ee8fe4ab1a4cb32a8fd31712f825f08b62d61ca56e490542072609e`. The MSI has not been installed and no Windows Wazuh service or firewall rule was created.
- Proposed genuine benign FIM source is a dedicated, empty test directory on the Windows host, with the agent configuration narrowed to that path before service start. No host files will be monitored broadly for this acceptance event. Agent enrollment, Manager service, 1514/1515 reachability and the alert path remain NOT RUN until guest facts and Manager setup succeed.

## Guest facts over pinned SSH — 2026-12-21 16:59 UTC

- Owner completed the read-only collection over Windows OpenSSH. The ED25519 fingerprint reported by the guest matches the locally pinned `cyberlab-wazuh` alias. A separate host-only probe succeeds on SSH/22; TCP/1514, 1515 and 55000 are closed, as expected before Wazuh installation. Exact addresses and route details are in Git-ignored `logs/reviews/wazuh-guest-facts-20261221.json`.
- Guest facts: Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM with 3.4 GiB available, and 3.8 GiB swap. The 60 GiB disk uses a 2 GiB `/boot`, EFI, and an LVM root filesystem of 29.91 GB. `/var/ossec` does not exist yet and will share the root volume. Root currently has 21.432 GB free (decimal) / about 19.96 GiB. This is only 1.432 GB above Wazuh 4.14's stated 20 GB free-space requirement.
- `ens161` is on VMware NAT and owns the default route. `ens193` is on VMnet1 host-only, with no default route; the Windows VMnet1 host interface is on the same `/24`. VMX confirms no bridged NIC. This proves the guest is not bridged to the physical LAN, but it still has outbound NAT access. SSH listens on all interfaces; no Wazuh listeners exist. `systemctl is-active ufw` says `active`, but the exact UFW rules could not be read because the noninteractive `sudo -n ufw status` check did not have privilege. **Firewall policy is NOT RUN**, not PASS.
- The signed Manager 4.14.11-1 DEB control archive reports `Installed-Size: 1215163` KiB (about 1.16 GiB); package metadata confirms no Filebeat dependency and a conflict with `wazuh-agent`. Installing onto the current root filesystem would leave little headroom before first Manager start. Before first start, recheck free bytes and, if the margin is below the required threshold, grow the existing LVM root volume within the already provisioned 60 GiB virtual disk. This is a guest filesystem change and has not been run.
- Do not start Wazuh yet. First obtain the exact UFW policy and LVM free extent data, then complete the narrowly scoped host-only firewall/configuration. Versioned Wazuh 4.14 docs support `<remote><local_ip>` for the Agent listener, `host: ['<VMnet1-IP>']` for the HTTPS API, and `<enabled>no</enabled>` for both the unused Indexer connector and vulnerability detection ([remote listener binding](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/remote.html), [Indexer connector flag](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/indexer.html), [API bind](https://documentation.wazuh.com/4.14/user-manual/api/configuration.html)). These settings are a planned profile only; no guest config has been changed.
- No Wazuh package/service, firewall rule, network route, database row, or real alert was changed. Manager-only runtime, Windows Agent, Collector, and live event chain remain NOT RUN.

## Privileged read-only firewall/LVM check — 2026-12-21 17:03 UTC

- `sudo ufw status verbose` returned **Status: inactive**. The earlier `systemctl is-active ufw=active` was only a unit-state observation and did not mean the firewall policy was enabled. No inbound filtering is currently provided by UFW.
- Read-only LVM output: volume group `ubuntu-vg` is 56.95 GiB with 28.47 GiB free; `ubuntu-lv` is 28.47 GiB. Therefore the existing 60 GiB thin virtual disk has enough VG free extents to expand the root LV to 55 GiB, while leaving about 1.95 GiB in the VG. `lvextend` has not been run.
- No package, service, firewall, route, filesystem size, application DB or VM power state changed. Before Manager service start, the intended safe sequence is: expand root LV only if required to preserve the 20 GB free gate; add UFW allow rules for host-only host traffic to TCP 22/1514/1515/55000; set incoming default deny/outgoing allow; then enable UFW and verify SSH remains reachable on VMnet1 and the Wazuh ports are unreachable from NAT. Bind the API and 1514 listener to VMnet1 where supported. This plan has not been applied.

## Root volume preparation — 2026-12-21 17:04 UTC

- Owner executed `lvextend -r -L 55G /dev/ubuntu-vg/ubuntu-lv` over SSH after the preflight showed 28.47 GiB available in `ubuntu-vg`. **PASS:** LVM and online ext4 resize completed; root is 57,940,439,040 bytes total with 48,322,830,336 bytes available. About 1.95 GiB remains free in the volume group. This keeps the Wazuh minimum free-space requirement well clear after package installation.
- UFW remains **inactive**. The next change must first add host-only rules for the verified Windows VMnet1 host and set incoming default deny/outgoing allow; only then enable UFW. Manager has not been installed or started, and no service is listening on 1514/1515/55000.
- Only the dedicated new guest’s LVM/filesystem size changed. No files were deleted; no application database, other VM, host firewall or physical network changed.

## Deployment bootstrap readiness — 2026-12-22 02:25 UTC

- The deployment script now verifies the local Manager DEB digest and pinned SSH host key, then applies a guest-side fail-closed profile only after interactive SSH and sudo authentication. A key-only SSH attempt using the pin was rejected (`Permission denied`); no password authentication, authenticated session, guest command, or guest-side mutation occurred.
- Initial firewall exposure is restricted to host-only SSH/22 and the TLS read-only API gateway/55000. Port 1514 is no longer opened preemptively; the separate Agent endpoint and any required 1514/1515 rules remain unselected.
- The Wazuh API binds to loopback at 55001. A dedicated low-privilege service account runs the host-only TLS gateway on 55000. Its route allowlist covers only authentication, manager information and bounded agent-list reads; key export and all other paths fail closed. Collector credentials are still required to be a non-administrator Wazuh API account and its live RBAC must be verified.
- **PASS (local):** 17 unit tests cover route allowlisting/denial, bounds, duplicate headers, rate limiting, API loopback binding, firewall port scope, actual Wazuh package service-group identity, idempotent configuration and stage cleanup on package-install success/failure. PowerShell parser, Bash syntax, Python compile and local provisioning preflight PASS.
- Host read-only sample: 2.28/15.19 GiB free RAM, average CPU load 27%, D: 115.3 GiB free; only dedicated Wazuh VM is running. The root filesystem still has the owner-reported ~48.3 GB free after expansion.
- **NOT RUN/BLOCKED:** Manager DEB installation/service startup, gateway live TLS/route tests, SFTP chroot and read-only ACL, Collector connection and API RBAC negative tests, Agent deployment/enrollment, genuine event chain, real VM lifecycle acceptance and final owner acceptance. The application database was untouched.

## Windows provisioner recovery — 2026-12-22 03:19 UTC

- Reproduced and fixed the PowerShell 5.1 `ssh-keygen` argument issue locally. Key verification now uses explicit, bounded process arguments with an empty passphrase and cannot fall through to an interactive prompt.
- No-apply preflight **PASS** for the reviewed package checksum and host-key pin; Wazuh helper tests **20/20 PASS**; PowerShell/Bash/Python syntax checks **PASS**.
- A no-password pinned SSH test remains **BLOCKED** because the guest rejects the local key. The guest was not authenticated and has no Wazuh installation change from this attempt. Next acceptance action remains the interactive key bootstrap and sudo confirmation, followed by post-install service and network checks; live success is not asserted.

## Verified Manager and Collector read-only smoke — 2026-12-22 04:42 UTC

- **PASS:** Wazuh 4.14.11 Manager service is live. CyberLab's TLS client verified the configured CA and Manager version, then read the bounded agent inventory. The only reported agent ID is `000`, status `active`; Wazuh 4.14 documents manager-host monitoring as agent 000 ([migration documentation](https://documentation.wazuh.com/current/migration-guide/post-migration-tasks.html)). This is built-in self-monitoring, not the planned Windows endpoint agent.
- **PASS:** the host-initiated SFTP reader accepted the pinned guest host key and read only metadata for `/var/ossec/logs/alerts/alerts.json`; previous history is skipped on first connection. No alert payload was returned or persisted.
- Wazuh Collector code now derives SFTP file generation from a bounded first-complete-line digest because SFTP v3 does not report inode/device metadata. Regression verifies append stability and rotation change. CA-verified API uses TLS 1.2 or newer.
- **PASS:** backend integration tests 58/58, deployment/helper tests 28/28, Ruff and helper `py_compile` passed. Production database head remains `20261221_03`, verified read-only.
- **BLOCKED:** Windows endpoint MSI installation requires an elevated Windows Administrator token; guest 1514/1515 remain closed. **BLOCKED:** production event ingestion remains disabled pending scoped approval for the FIM path and one genuine event.
- The Manager-host agent is active, but no FIM path was modified and no benign event was generated. M07 is not owner-accepted; no database/network/VM/Git mutation occurred in this checkpoint.

## Guest resource/listener read — 2026-12-22 04:49 UTC

- Pinned key-only SSH succeeded without password fallback. Guest is Ubuntu Server 24.04.5 x86_64; 3.20 GB available RAM; root and `/var/ossec` have 46.48 GB free.
- `wazuh-manager.service` and the actual `cyberlab-wazuh-api-gateway.service` are active. Listener 1514 is on VMnet1, 55000 is on VMnet1, 55001 is loopback-only; 1515 is absent. No separate Agent, Indexer, Dashboard or Filebeat package is installed.
- UFW could not be queried noninteractively because sudo requires authentication. Prior privileged evidence records an allowlist for host-only 22/55000 and no 1514 allow. No firewall change or port/enrollment probe was attempted.

### Host-only TCP reachability and FIM-config access — 2026-12-22 04:54 UTC

- Read-only TCP probes confirmed 22 and 55000 reachable from Windows over VMnet1; 1514 and 1515 gave no response; 55001 is unreachable because it binds loopback. No application request was sent to blocked ports.
- Non-privileged SSH cannot read `/var/ossec/etc/ossec.conf`; FIM configuration was not inspected. No FIM path/file/service was changed. A privileged guest session is needed for that check.


## Runtime status — 2026-12-22 15:27 UTC

- Manager 4.14.11-1 and the read-only API gateway are active on the dedicated VM. `/var/ossec` has 46.4 GB free; host-only 1514/55000 are bound, API 55001 is loopback, enrollment 1515 is absent.
- VMware Workstation cannot open a second instance of the same VMX while the headless VMX process is running. Keep the current instance; do not remove `.lck` files or force-stop the guest. The Ubuntu Server image is CLI-only by design.
- Windows Agent package signature is valid but installation is pending elevated Windows access plus an approved, narrowly scoped collection and guest host-only firewall/enrollment change.
## Final live-integration continuation — 2026-12-25 09:13 UTC

- The dedicated guest was already running; host free RAM was about 2.5 GiB, so no start was attempted under the 4 GiB gate. Pinned SSH read-only facts remain Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB guest RAM, 55 GiB root LV with about 46 GiB free. NAT remains the default route alongside host-only ens193; complete egress isolation is not proven and was not changed.
- The installed Manager remains 4.14.11-1. Existing package hash/GPG evidence is preserved; no reinstall or upgrade was performed. Wazuh 4.14.12 was released on 2026-12-21, so the installed package is one 4.x patch behind. The current Wazuh Manager installation guide describes Wazuh 5.0 requirements (8 GB RAM, 4 CPU cores, 20 GB disk) and an Indexer dependency; that is not the deployed Manager-only 4.x architecture and does not authorize migration or installation. No Indexer, Dashboard, agent update or Wazuh 5.0 migration occurred.
- A read-only production review found a source-generation gap and unintended ingestion by the prior Collector path: 7,989 real records from the new generation were already stored (8,336 total alerts at the snapshot). The code now fails closed and the isolated PostgreSQL regression subset passed 18 tests; the cursor recovery remains blocked by its non-empty data guard. Existing alerts and source bytes are preserved.
- No package, VM, guest service, firewall, route, Collector cursor, policy, production migration or event was changed by this continuation. M07–M14 remains NOT READY.
## Version and resource status — 2026-12-25

The deployed standalone Manager is 4.14.11-1 with one Windows Agent. Its previously verified package signature evidence remains valid; no reinstall or upgrade occurred. Wazuh 4.14.12 was released on 2026-12-21, one 4.x patch after the installed build. Current official installation pages describe Wazuh 5.0 and list a Manager minimum of 8 GB RAM and 4 CPU cores, plus Indexer credentials/certificates; those requirements and the Wazuh 5.0 migration are not being substituted into the approved Manager-only 4.x deployment. The guest has 2 vCPU and 3.8 GiB RAM, so do not upgrade or add Indexer/Dashboard services on this host without a separate reviewed plan.

References: [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [Wazuh 4.14.12 release notes](https://documentation.wazuh.com/current/release-notes/release-4-14-12.html), [current Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [package checksum/signature verification](https://documentation.wazuh.com/current/installation-guide/packages-list.html).

## Official 4.14 requirements and release-status recheck — 2026-12-25

- The archived official [Wazuh 4.14 server requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html) support Ubuntu 24.04, set the Manager minimum at 2 GB RAM and 2 CPU cores (the page's recommendation is 4 GB and 8 cores), and require at least 20 GB free on the volume containing `/var/ossec` before first Manager startup. The dedicated guest is Ubuntu Server 24.04.5 amd64 with 2 vCPU and about 3.8 GiB guest-visible RAM: it meets the documented minimum but not the recommended CPU sizing. Its root LV was expanded to 55 GiB and had over 20 GB free before first Manager start; Manager is now running. No sustained-throughput acceptance is claimed. The installed topology remains Manager-only plus API gateway, without Indexer/Dashboard/Filebeat.
- Official [4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html) now list Wazuh 4.14.12 (21 December 2026) after 4.14.11 (25 November 2026). The live Manager and Windows Agent remain 4.14.11-1; their current API/Agent connectivity and Collector contract have been verified. **4.14.11 is not the newest 4.14 patch.** No upgrade was performed. The checked public release index gives release dates but no per-patch end-of-support date; exact support duration cannot be asserted from those pages.
- Wazuh 5.0.0 is a separate release with a documented migration path from 4.14, not an in-place patch update. No Wazuh 5.0 migration, reinstallation, Indexer, Dashboard, package update or new service was started.
- Package signature evidence for the installed 4.14.11 artifacts remains the previously recorded local verification; it was not rerun in this documentation-only recheck.

## Revalidation under active M07–M14 goal — 2026-12-25 11:14 UTC

- Read-only strict-pinned SSH reconfirmed Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, a 55 GiB root LV with about 43 GiB free, active Manager `4.14.11-1`, host-only `ens193` and NAT `ens161`. NAT remains the default route; this guest is not fully egress-isolated.
- Owner-provided UFW output shows inbound default deny, forwarding disabled and only host-only ingress rules for TCP 22, 55000, 1514 and 1515. The alerts source mount is read-only. No firewall, route, service, package or VM power operation occurred.
- Manager API reports the Windows Agent active. Collector cursor state is healthy/no-gap at EOF `8,150,949`; no source bytes remain after the checkpoint at this snapshot.
- The verified 4.14.11 package-signature result is historical evidence, not a new verification in this pass. The official [4.x release index](https://documentation.wazuh.com/current/release-notes/index-4x.html) now lists 4.14.12; the live installation is one patch behind. Current [Wazuh Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) for 5.0 require 8 GB/4 cores, while the existing guest has 3.8 GiB/2 vCPU. Do not upgrade or migrate in this goal.
- **Alternative if a future owner-approved 5.0 migration is selected:** provision a separate Ubuntu 24.04 Manager-only VM with at least 8 GiB RAM, 4 vCPU and at least 20 GiB free on the Manager data volume; keep the 4.14 guest and its backup available for rollback. Use Wazuh's documented new-host migration and verify its tool checksum/signature and backup before a migration gate. This is a sizing plan only; no 5.0 VM, Indexer, Dashboard or migration is authorized or created here.
- **Windows-host capacity check — 2026-12-25 11:24 UTC:** the host reports 15.19 GiB visible RAM, one sample of 2.71 GiB available and 43% CPU load; D: has 111.04 GiB free of 234.84 GiB. The existing `CyberLab-Wazuh` guest is the only VMware VM currently running. Disk capacity is available, but the current RAM headroom cannot support starting an additional 8 GiB guest now. A 5.0 alternative would require a separate higher-headroom host or a later owner-controlled resource window; no new guest was started.
