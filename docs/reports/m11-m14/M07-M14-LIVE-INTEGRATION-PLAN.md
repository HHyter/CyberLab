# Kế hoạch tích hợp live M07–M14

## Availability/resource recheck — 2026-12-25 18:04 UTC

- Production/UAT UI roots and API health endpoints are HTTP 200 on loopback.
- A finite three-sample snapshot measured 0.88/1.02/1.02 GiB available RAM, below the goal's 4 GiB guest-start gate. VMware has only the already-running Wazuh guest; VirtualBox has no running guests.
- No VM operation was issued. Do not repeat the sample loop without an external resource-state change; Narrator speech and owner acceptance remain open.

## Owner Narrator observation — 2026-12-25 18:10 UTC

- Owner reports audible Narrator output and focus return to Notifications after Escape on the UAT Dashboard.
- Exact page/button/panel/live-update words remain unverified. The lifecycle gate remains unmet at the last finite host snapshot; no VM operation was issued.

## Wazuh cipher read-access check — 2026-12-25 18:12 UTC

- A strict host-key-pinned, non-sudo SSH attempt to read only the `<ciphers>` element from `/var/ossec/etc/ossec.conf` returned `Permission denied` for the guest account. No config content was read or changed.
- The effective Manager cipher remains **NOT VERIFIED**. Owner sudo is required for the read-only check; do not weaken file permissions or modify the setting.

## Latest production/Wazuh state — 2026-12-25 18:00 UTC

- Production DB guard: `cyberlab/public`, revision `20261221_03`, loopback and non-superuser migration role. Production UI/API root/health return HTTP 200 on loopback.
- CA-verified Manager API: two active agents; Windows Agent 001 active at 17:59:31 UTC on 4.14.11.
- Read-only Collector cursor: healthy/no-gap/history-skipped, pending 0, offset/EOF `8,193,660`; SFTP has no new bytes. Counts are 9,013 alerts / 1 incident / 1 notification / 0 enabled policies.
- No new event, production write or live VM operation. The guest-start RAM gate remains unmet per the 17:56 snapshot; Narrator/lifecycle/owner acceptance remain open.

## Latest host/lifecycle gate — 2026-12-25 17:56 UTC

- Read-only host samples: available RAM `1.26 / 1.21 / 1.18 GiB` at 5-second intervals; CPU load `42 / 50 / 68%`; D: free `110.9 GiB`.
- Read-only hypervisor inventory: VMware has one running VM, the already-running `CyberLab-Wazuh`; VirtualBox has none running. No guest state changed.
- The goal requires three stable samples at least 4 GiB before any guest start. This sample set is **NOT MET**. Do not submit a start job; lifecycle UAT still needs an exact owner-selected safe VM/action.

## Current pinned guest/Agent status — 2026-12-25 17:38 UTC

- **PASS — read-only verification:** strict pinned SSH identifies Ubuntu Server 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM, 43 GiB available on `/var/ossec`; Manager active with zero restarts; alert SFTP mount is read-only. CA-configured Manager API reports Windows Agent 001 active on Wazuh 4.14.11.
- **PASS — inbound evidence:** owner screenshot shows active default-deny UFW with the four host-only inbound allow rules. The Manager's default route is still VMware NAT and outbound is allowed, so full egress isolation is **not proven**.
- **Current-goal gate:** before starting any guest, collect three consecutive host samples with at least 4 GiB available and require an owner-selected exact VM. The UAT Dashboard showed one reading around 2.6 GB available; this is not a qualifying three-sample result. No VM was started or lifecycle job submitted.
- **Still open:** Narrator's actual spoken output, exact app-mediated lifecycle VM/action and owner acceptance. Existing Wazuh/FIM/Collector evidence is retained; no marker, database write, network change, Wazuh upgrade or M15 work occurred in this refresh.

## Official Wazuh release and support review — 2026-12-25 17:43 UTC

- Official [4.x release index](https://documentation.wazuh.com/current/release-notes/index-4x.html) lists 4.14.12 after the live 4.14.11-1. This is a one-patch lag; the 4.14.12 package was not installed. The public index gives no explicit 4.14 end-of-support date, so do not infer contractual support.
- [Wazuh 5.0.0](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) is a major Indexer-backed architecture. It requires a new deployment/migration from 4.14; 4.14 agents retain only limited capability on 5.x. The [5.0 Manager guide](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) specifies 8 GB RAM/4 cores minimum and Indexer credentials/certificates before Manager startup. Current 3.8 GiB/2-vCPU guest and approved no-Indexer topology make 5.0 infeasible here without an architectural/resource approval.
- 4.14.12 changed the authd default to remove static-RSA key exchange; existing installations retain their `<ciphers>` value. Pinned SSH `sudo -n` was denied for the current read-only config inspection, so the live cipher is **NOT VERIFIED**. Ask the owner to run the single-line read-only check; do not change the setting until reviewed.

**Trạng thái:** M07–M14 chưa nghiệm thu. Cập nhật 2026-12-25 04:25 UTC: lúc 04:20, VMware báo đúng VM `CyberLab-Wazuh` đang chạy; Codex không gửi lệnh start/stop trong lượt này. Pinned SSH xác nhận Ubuntu 24.04.5, Manager 4.14.11-1 active; guest có 3.1 GiB RAM khả dụng và 44 GiB trống trên volume `/var/ossec`. NIC NAT vẫn là default route; không thể tuyên bố egress isolation đầy đủ. Agent 001 disconnected và TCP/1514 queue vẫn đầy `129/128`. Production cursor healthy/no-gap tại EOF `19,222,528`, source không có byte mới. Hai app loopback trả 200; Collector và workers bị tắt trong các tiến trình hiện tại. Chưa tạo event mới, chạy VM lifecycle hoặc đánh dấu nghiệm thu. M03–M06 đã nghiệm thu; M15 chưa bắt đầu.

## Current live status — 2026-12-23 16:00 UTC

- The owner-run Windows Agent wrapper and the current CA-verified Manager API both report `<registered-windows-agent>=active`; Wazuh Manager `4.14.11` and strict pinned SSH pass.
- Host-only ports 22/1514/1515/55000 are reachable, NAT-address probes fail, guest default route still uses NAT, and effective UFW rules remain unverified due to interactive sudo. Do not claim full egress isolation.
- Pinned SFTP metadata reports no `alerts.json`; Collector and production writes remain disabled. Production and UAT app surfaces return HTTP 200 on loopback.
- Owner instructed skipping RAM measurement. Narrator, genuine production event, separate app-mediated VM lifecycle and owner acceptance remain open.
- Continue only after guest resumes: verify Manager/API and agent, then await the separate owner approval before a production policy/Collector/FIM event. No M15, merge, or milestone acceptance.

**Version note — 2026-12-23:** official release notes now list Wazuh 4.14.12 (2026-12-21) after the deployed 4.14.11-1 and Wazuh 5.0.0 (2026-12-15). Keep the already selected 4.14.11 profile for this goal; no patch upgrade has been approved or performed. 4.14.12 package verification and Collector regression are not run. No public OSS EOL date was found. [Wazuh release notes](https://documentation.wazuh.com/current/release-notes/).

## 1. Baseline và giới hạn

- M03–M06 đã được owner nghiệm thu. Giữ nguyên baseline, PostgreSQL cluster, dữ liệu ứng dụng và các máy ảo.
- M07–M10 đã có phần mềm và kiểm thử cô lập; các milestone này chưa được owner nghiệm thu. Chưa có xác minh guest, nguồn Wazuh thật, một event có provenance hay UI owner acceptance.
- M11–M14 software evidence được tổng hợp trong `HANDOVER.md`; owner acceptance vẫn pending. Không có alert/incident/notification giả trong `cyberlab`.
- PostgreSQL `cyberlab` đã ở Alembic revision `20261219_02` theo lần áp dụng đã được phê duyệt trước đó. Kế hoạch này không yêu cầu migration mới hoặc import SQLite.
- Không cài Wazuh, Prometheus, Grafana hay exporter; không thay đổi network/firewall/VM; không publish Git trong kế hoạch này.
- Với host RAM 16 GiB, chạy tuần tự, kiểm tra RAM trống trước mỗi workload; hoãn tải nặng khi còn dưới 2 GiB.

## Latest read-only preflight — 2026-12-20 16:33 UTC

- Host OS reports 15.19 GiB visible memory and 3.63 GiB free. PostgreSQL 18 service is running. No `Wazuh*` Windows service is present. VMware Workstation and VirtualBox read-only running-VM listings are empty. Direct HTTP checks returned 200 for UAT health and UI login; `netstat` confirms the backend/UI listeners are bound to loopback at ports 8011/5174.
- VMware inventory identifies `Ubuntu 64-bit`; its VMX metadata declares Ubuntu guest type, 4 GiB RAM, 2 vCPU, one NAT adapter and one VMnet1 adapter. Because it is stopped, this does not prove the installed OS release, guest disk/RAM headroom, route isolation or listening services.
- Do not boot this guest at the current 3.63 GiB free-memory sample. A conservative next preflight is at least 6 GiB free before boot so a fully allocated 4 GiB guest does not reduce the host below the 2 GiB floor. Then collect the sanitized guest facts in Step 1 and verify route/egress before any installation or event generation.
- Vendor documentation lists Wazuh 4.14.11 as the latest 4.x and 5.0.0 as the latest overall. Wazuh 5.0's Manager-only hardware table lists a minimum of 4 CPU cores and 8 GB RAM; the 1–25 agent all-in-one Quickstart lists the same CPU/RAM plus 120 GB storage. A 4 GiB guest therefore does not meet the published Wazuh 5.0 Manager minimum, regardless of whether the Indexer/Dashboard are installed. Wazuh 4.14.11 remains only a candidate: no Manager-only sizing floor or explicit maintenance end date was found, and the no-Indexer/no-Filebeat topology has not been live-tested. No package/version is approved or installed. Keep the current connector contract unchanged until guest facts, topology, support and a tested adapter/version plan are established.
- No guest was booted; no Wazuh package/service, VM power state, database, network or firewall was changed. Exact sources: [Wazuh release notes](https://documentation.wazuh.com/current/release-notes/), [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [Wazuh Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Wazuh Quickstart sizing](https://documentation.wazuh.com/current/quickstart.html), [agent requirements](https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/requirements.html), [agent compatibility](https://documentation.wazuh.com/current/installation-guide/wazuh-agent/index.html), and [migration guide](https://documentation.wazuh.com/current/migration-guide/index.html).

Resource-only follow-up at 2026-12-20 16:53 UTC measured 3.70 GiB free of 15.19 GiB. This is still below the conservative 6 GiB guest-start threshold. This sample did not refresh service, listener, provider or VM-state observations.

## 2. Thứ tự tích hợp và cổng quyết định

| Bước | Phạm vi | Bằng chứng bắt buộc để chuyển tiếp | Cổng |
|---|---|---|---|
| 0 — Baseline | Xác nhận service PostgreSQL, loopback listeners, Alembic revision, DB roles/grants, backup gần nhất, ứng dụng và tài nguyên host. Chỉ dùng lệnh đọc. | Timestamp, service/listener, revision, row counts hoặc snapshot metadata, dung lượng/RAM; không xuất secrets. | Dừng nếu service, quyền hoặc DB state khác baseline; không tự khôi phục DB. |
| 1 — Guest và isolation | Owner mở console cho đúng guest; thu thập distro/kernel, CPU/RAM/disk, interfaces/routes/listeners và VMware/VirtualBox network mode. Không đăng nhập thay owner và không cài đặt. | Hostname/VM identity đối chiếu inventory; đường đi và listeners đã khử dữ liệu nhạy cảm; NAT/host-only isolation được chứng minh. | Owner chọn guest và chấp thuận package/source/resource plan. Không bridge guest dễ tổn thương ra physical LAN. |
| 2 — Wazuh source | Chỉ sau Bước 1, chọn package/version được hỗ trợ và footprint phù hợp. Xác minh signature/hash và dịch vụ hiện có trước cài. Ưu tiên agent/manager footprint thấp theo OS đã xác minh; host collector chỉ đọc qua trust đã pin. | Version, provenance, health, clock basis, certificate/SSH host key, least-privilege reader và read-only query thử. | Yêu cầu owner phê duyệt cài service cụ thể, đích, tài nguyên và cửa sổ bảo trì. Không cài trước khi duyệt. |
| 3 — Benign event | Chỉ tạo một file event lành tính trong thư mục FIM được owner chọn; không exploit hay scan. Theo dõi cùng source event qua collector, API, persisted security alert và audit. | Source event ID/hash, timestamps UTC và clock source, collector cursor, dedupe evidence; không đưa raw log/secret vào metric hay báo cáo. | Nếu source identity, clock, trust, isolation hoặc kết quả không rõ thì dừng; không tạo synthetic DB record. |
| 4 — Notification | Chọn recipient role với owner; dùng đúng alert thật ở Bước 3. Kiểm tra một notification, toast, unread/read và reconnect qua tài khoản test được duyệt. | Alert ID và notification ID liên kết, actor/recipient, measured source-to-toast latency với clock basis. | Không gửi notification ngoài recipient đã duyệt; không lặp event để đạt SLA. |
| 5 — UI/authorization | Trên app loopback, owner kiểm thử Admin/Operator/Viewer, alert detail redaction, incident link/timeline, policy, audit filters, CSV download, confirm/cancel, keyboard/focus và responsive. | Kết quả từng test case, route/role, không có write ngoài thao tác đã duyệt; Narrator chỉ ghi điều thật sự nghe được. | Browser/screen reader cần phiên hoạt động; không suy diễn từ source tests. |
| 6 — Performance, recovery và delivery | Chạy tải giới hạn trên test DB trước; nếu cần đo live chỉ sau khi có nguồn và phạm vi được owner duyệt. Thử backup/restore trong DB cô lập; hoàn thiện evidence, known issues và owner review. | p50/p95/max theo endpoint/clock basis; backup checksum và restore validation; rollback decision tree; release hash. | Không thử restore lên `cyberlab`, không downgrade schema, không stage/commit/push khi chưa duyệt tập file/branch cụ thể. |

## 3. Database migration, backup và rollback

1. Trước một migration live đã được phê duyệt riêng, xác nhận source revision/head, `DATABASE_URL`/`MIGRATION_DATABASE_URL` roles, schema diff, dung lượng trống, kết nối ứng dụng và không có migration đang chạy. Không in URLs hay mật khẩu.
2. Tạo PostgreSQL custom-format backup vào thư mục local được Git ignore. Ghi hash, `pg_restore --list`, file size và timestamp. Kiểm tra restore vào database cô lập trước khi dựa vào backup; backup được xác minh trước đó không tự động phê duyệt một migration mới.
3. Chạy Alembic chỉ sau phê duyệt của owner cho revision và database đích cụ thể. Ghi revision trước/sau, object/constraint/index changes, runtime grants và số bản ghi liên quan. Migration phải additive và retry-safe; không dùng app runtime role làm migrator.
4. Sau migration, verify `--verify-head`, FK/unique/check constraints, indexes, `cyberlab_app` least privilege, API health và read-only row-count baseline. Tránh đọc hoặc báo cáo payload nhạy cảm.
5. Nếu migration lỗi hoặc ứng dụng hồi quy: ngừng workflow ghi mới theo runbook, giữ nguyên DB và backup, lưu diagnostics đã khử bí mật, chạy phục hồi trên test DB. Không tự chạy downgrade hoặc restore lên production. Khôi phục `cyberlab` cần quyết định/phê duyệt riêng vì sẽ thay đổi dữ liệu thật.
6. Nếu lỗi chỉ ở ứng dụng, quay lại artifact/code đã biết tốt nhưng chỉ khi tương thích với schema mới; không giả định code rollback làm schema rollback. Nếu không tương thích, dừng writes và chờ quyết định phục hồi có kiểm soát.

## 4. Acceptance và bằng chứng

- **M07–M10 live:** guest inventory/isolation, Wazuh source provenance, read-only collector, một event lành tính, ingestion/dedupe/incident/audit; giữ nguyên item NOT RUN nếu workflow gốc khác chưa thực hiện.
- **M11:** recipient được owner chọn; đúng một alert thật đi tới đúng notification/toast; reconnect/unread và latency có clock basis.
- **M12:** role matrix và UI workflows thực trên trình duyệt; dialog cancellation/focus, CSV, keyboard, responsive và screen-reader evidence.
- **M13:** PostgreSQL integration/security regressions, bounded performance, backup/restore rehearsal trong môi trường cô lập, tài nguyên host trước/sau.
- **M14:** operational instructions và rollback được owner walkthrough; kiểm tra package/hash, secrets, Git diff; sign-off từng milestone độc lập.
- Mỗi case có ID, expected/actual, timestamp, environment, sanitized evidence và PASS/FAIL/BLOCKED/NOT RUN. Không chuyển BLOCKED thành PASS bằng fixture; fixture chỉ là evidence software cô lập.
- Ticket/report cập nhật sau mỗi bước. M03–M06 ACCEPTED không bị mở lại; M07–M14 chỉ thành ACCEPTED khi owner ghi nhận.

## 5. Hành động còn thiếu trước live execution

- Owner cung cấp/đăng nhập guest console và chỉ rõ VM đích.
- Owner chọn/duyệt Wazuh version/package/source, target guest, tài nguyên và maintenance scope sau khi sizing thực tế.
- Owner duyệt benign FIM file path, test account/recipient role và cách thu evidence.
- Owner thực hiện browser role/accessibility UAT khi có phiên điều khiển tương tác và Narrator.
- Owner xem handover, quyết định acceptance, rồi riêng biệt duyệt phạm vi Git publication.

Cho đến khi các cổng trên được đáp ứng, chỉ thực hiện review, kiểm thử cô lập, host probes chỉ đọc và cập nhật tài liệu. Không có thao tác live nào được xem là đã chạy chỉ vì kế hoạch này tồn tại.

## Candidate refresh — 2026-12-21

- Current Wazuh 5.0 Manager documentation lists Ubuntu 24.04/26.04, a minimum of 8 GiB RAM and 4 CPU cores for the Manager, and a requirement for Indexer credentials/certificates before Manager startup. The owner-opened VMware guest is configured for 4 GiB/2 vCPU, so Wazuh 5.0 does not fit this guest as configured.
- VMware's guest label says `Ubuntu 64-bit`, but the console currently shows a Windows-style lock screen. Do not infer the installed OS; owner must unlock locally and report `os-release`/architecture, free RAM/disk, interfaces, routes, listeners and service state before choosing a package.
- The archived official Wazuh 4.14 server guide publishes a Manager minimum of 2 GiB RAM/2 CPU cores and recommends 4 GiB/8 cores. It requires at least 20 GB free on the volume containing `/var/ossec` before the first Manager start. The 4.14 Quickstart recommendation for an all-in-one deployment (server, Indexer and Dashboard) for 1–25 agents is 4 vCPU/8 GiB/50 GB. Therefore this VM's 4 GiB/2 vCPU metadata meets only the published Manager-only minimum; it does not meet the CPU recommendation or the all-in-one recommendation, and actual guest free resources, OS, and `/var/ossec` capacity are unknown.
- Wazuh 4.14 docs list Ubuntu 16.04, 18.04, 20.04, 22.04 and 24.04 for the server. The 4.14.11 package list publishes Ubuntu DEB packages for amd64 and arm64. The server guide permits skipping Indexer connection configuration when vulnerability detection is not used; default alert files remain `/var/ossec/logs/alerts/alerts.log` and `alerts.json`. A proposed Manager + one Agent + local-file Collector with no Indexer/Dashboard is plausible for the existing 4.x alert-file contract, but the exact no-Indexer/no-Filebeat installation must still be smoke-tested in the approved guest before declaring compatibility.
- Wazuh 4.14.11 remains an investigation candidate, not an approved deployment. No actual package was downloaded or verified: published checksum/signature instructions are known, but package hash and GPG verification remain NOT RUN. Do not install until guest OS/resources/isolation and the exact package/topology plan are verified and the owner approves the live changes.
- Official package documentation publishes SHA-512 checksums and GPG-signature verification; verifying the documentation's key fingerprint alone is not package verification. A real package must be checked against its published checksum and Wazuh signing key before installation.
- Current host snapshot after isolated UAT cleanup: 3.34/15.19 GiB RAM free. No additional VM or Wazuh service was started. Wazuh installation, SSH enablement/firewall changes, and benign FIM generation remain separate scoped approval gates.

References: [Wazuh 4.14 Manager requirements](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/index.html), [Wazuh 4.14 Quickstart sizing](https://documentation.wazuh.com/4.14/quickstart.html), [Wazuh 4.14 package list](https://documentation.wazuh.com/4.14/installation-guide/packages-list.html), [Wazuh 4.14 alert files](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html), [Wazuh 4.14 Indexer connector](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), and [Wazuh 5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html).

## Transport and package hardening review — 2026-12-21

- The current Collector client already enforces HTTPS CA validation for the Wazuh API and strict SSH known-host verification for SFTP. It calls only authentication plus manager-info/agent-read API routes and reads the bounded `alerts.json` stream. Collector startup remains opt-in and rejects incomplete API/SFTP trust configuration. Live reachability and authorization are still unverified.
- Wazuh 4.14's API defaults to listening on every interface at TCP/55000. A future approved configuration must bind to the actual host-only guest address, keep TLS enabled, use a certificate whose SAN matches the API URL, and firewall the API to the Windows host only. The Wazuh 4.14.11 Manager and Agent DEB packages declare Conflicts with each other; one host cannot install both packages. Select a separate supported monitored endpoint. If it is on VMnet1, expose only the required Manager agent-listener port(s) to that exact endpoint using a host-only bind and explicit guest firewall allowlist; never expose them through NAT or a bridged physical LAN. This listener/firewall change needs scoped approval and route verification first.
- API access must use a dedicated account and be verified against effective RBAC before enabling the Collector. A 4.14.11 RBAC review found that `GET /agents/{agent_id}/key` is covered by `agent:read`, and `GET /manager/info` is covered by the broad `manager:read` action. Those actions alone are wider than the Collector contract. Keep the Wazuh API inaccessible directly from the host and use a tested path allowlist or an equivalent control that exposes only authentication, manager-info and bounded agent-list reads; reject key-export and other routes. Do not claim least privilege before negative tests prove those denials. SFTP should use a separate key-only identity constrained to read-only `internal-sftp`, with no shell or forwarding and access limited to active and rotated alert files. Pin the SSH host key; keep the host private key and API credential in ignored local configuration only.
- The downloaded Manager DEB has a PGP clear-signed `_gpgbuilder` member. Published SHA-512 checks passed, but signature and signed member-hash verification remain **NOT RUN** because no GPG verifier is available on the host. Follow Wazuh's documented `gpgv` verification before installation; do not treat APT or the SHA-512 sidecar alone as the requested embedded-signature check.
- References: [4.14 API configuration](https://documentation.wazuh.com/4.14/user-manual/api/configuration.html), [4.14 API security](https://documentation.wazuh.com/4.14/user-manual/api/securing-api.html), [4.14 RBAC configuration](https://documentation.wazuh.com/4.14/user-manual/api/rbac/configuration.html), [4.14 RBAC reference](https://documentation.wazuh.com/4.14/user-manual/api/rbac/reference.html), [Wazuh package verification](https://documentation.wazuh.com/current/installation-guide/packages-list.html), [offline package signature procedure](https://documentation.wazuh.com/current/deployment-options/offline-installation/step-by-step.html).

## Owner-directed continuation — 2026-12-21 16:45 UTC

This checkpoint supersedes the earlier lines above that described an unknown guest OS, no downloaded package, or the host RAM sample as a deployment stop.

- Owner console now confirms Ubuntu Server 24.04.5 LTS x86_64 booted to a logged-in shell. The Manager guest is `dedicated Wazuh VM` with a 60 GiB thin disk and 2 vCPU/4 GiB configured RAM; the guest reports a rounded 27.86 GB root filesystem. Exact partition free bytes and guest network facts are still pending. Owner instructed completion to continue without waiting for additional host RAM; latest host free RAM was 2.54 GiB.
- Wazuh Manager 4.14.11-1 package SHA-512, repository signature, embedded DEB signature, and signed member hashes/sizes have been verified in earlier evidence. Re-reading its metadata/config shows no Filebeat dependency, but the shipped config enables Indexer/vulnerability functions and 1514/1515 listeners. The package maintainer scripts do not explicitly start the Manager on a fresh install; configure and validate a VMnet1-only no-Indexer profile before the explicit first service start.
- Selected the Windows host as the separate Agent endpoint (Windows 11 Pro x64 as reported by CIM, build 26300). Official Agent 4.14.11-1 MSI is downloaded outside the repository; Authenticode is **Valid** for `Wazuh, Inc` and SHA-512 is `ef7416efc09b01267a9fbccb40b64512c57743aa1f7d41800148f61778b2c2757b44fbcc6ee8fe4ab1a4cb32a8fd31712f825f08b62d61ca56e490542072609e`. No service or host firewall change has occurred.
- The next required evidence is the owner's read-only guest block (`free`, `lsblk`, exact `df` for root and `/var/ossec`, interface addresses, routes, listeners, SSH/firewall and host-key fingerprint). After verifying the >=20 GiB free-space requirement and VMnet1 path, proceed with in-scope Manager setup, then the host Agent on the private path and a dedicated benign FIM test directory. No Wazuh service is running yet; no Agent is enrolled, no genuine alert exists, and no PostgreSQL event has been written by this integration.

## Verified live continuation — 2026-12-22 04:42 UTC

The prior plan-only statements above are historical and superseded by the following read-only live evidence:

- Wazuh Manager 4.14.11 responds through the TLS/CA-verified gateway; internal agent `000` is `active`. Host-key-pinned SFTP to the approved alerts file succeeds and first attachment skips existing history.
- Production PostgreSQL remains at `20261221_03`; API health returns 200. The Wazuh collector worker is still disabled and has not written to `cyberlab`.
- Windows endpoint MSI is verified but not installed because no elevated Windows Administrator token is available. Guest agent/enrollment ports are still closed.
- Existing Browser UAT evidence remains; spoken screen reader and live VM lifecycle assertions are still NOT RUN. No Wazuh alert was fabricated and no owner acceptance is claimed.

### Guest capacity and port review — 2026-12-22 04:49 UTC

- Key-only SSH with strict host-key pin passed. Guest available RAM is 3.20 GB; root/`/var/ossec` free space is 46.48 GB. Manager and gateway units are active.
- 1514 listens on VMnet1, 55000 on VMnet1, 55001 on loopback, and 1515 is not listening. Latest UFW read needs sudo authentication; no allow rule was added. Prior privileged policy evidence remains the firewall record.
- No endpoint was enrolled or alert generated. Production Collector remains disabled.

## Genuine Manager-local FIM and Collector UAT — 2026-12-22 05:44 UTC

- A bounded, dedicated Manager FIM watch was temporarily enabled for one benign file create under `/var/tmp/cyberlab-fim-uat`. The genuine Wazuh event was alert 562/rule 554/level 5 from built-in manager agent `000`, then persisted only to guarded `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a` at head `20261221_03`.
- Host-initiated Collector validation passed CA-verified API and pinned read-only SFTP. Dashboard, alert detail, incident linkage, notification, audit and both CSV API checks passed. UAT policy was disabled after the test; no event was written to production `cyberlab`.
- The integration exposed a year-9999 manager timestamp sentinel that caused PostgreSQL decoding failures on joined alert/incident details. Parser fix and PostgreSQL/Wazuh regression: **59 passed**, one existing deprecation warning; Ruff passed.
- Rollback restored the verified original Manager config hash, removed only the known test file, restarted and verified the Manager, and stopped temporary API/UI ports 8012/5175. Current production and older UAT processes remain untouched.
- Wazuh 4.14.11 is runtime-tested for the Manager-local JSON/SFTP contract, not stress-tested. Guest Manager memory was about 240 MiB cgroup / 157 MiB process RSS at one read-only sample. Windows Agent, production one-event ingestion, exact live VM operation, spoken screen reader and owner acceptance remain open.

## Current gate refresh — 2026-12-22 17:05 UTC

- Production DB target was re-read without writes: `cyberlab.public`, `cyberlab_migrator`, revision `20261221_03`. No additional migration is planned in this goal.
- The existing Ubuntu Manager guest remains active. The owner-approved 1514/1515 host-only enrollment setup is in place; host-only probes pass and guest-NAT probes fail. NAT egress remains available. Manager certificate pin/CA validation passed during the failed-before-MSI Windows install attempt.
- Windows route parsing is fixed and covered by a targeted regression; actual host route and package checks passed. The owner must rerun the exact elevated PowerShell command in `OWNER-UAT.md`; until then no endpoint heartbeat is proven.
- Current-source notification keyboard/focus UAT passed without changing notification state. Spoken Narrator output is NOT RUN because system-audio capture is unavailable to this model; the owner must listen directly.
- Host has about 3.28 GiB free RAM, below the 4 GiB gate for starting a guest. The already-running Wazuh guest was not restarted, and no other VM was started. Collector remains disabled for production; a production event and live VM lifecycle remain separate, unperformed gates.
- Git is unchanged from baseline commit `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 54 local candidate paths remain unstaged. No commit, push, merge, M15, or owner acceptance is claimed.

## Continuation evidence — 2026-12-23 05:43 UTC

- No-action preflight for the already approved `dedicated Wazuh VM` VM returned 6.43/6.43/6.45 GiB available host RAM. VMware auth service is stopped and no VM is running; the guest has not been started by this non-elevated process.
- Focused regressions passed: backend Wazuh parser 30/30 and frontend API/route 13/13. Current isolated UAT health at `127.0.0.1:8012` returned 200; this health check did not repeat the DB target guard. Production and older UAT ports 5173/8000 and 5174/8011 were not listening.
- SYSTEM and BUILTIN\Administrators have Full Control on the Agent config. Error `(1226)` is still unexplained; the live read-only config hash/XML/log diagnostic must run elevated before any Agent start. No production event chain or live lifecycle was claimed.
- Computer Use could not activate Chrome after one refreshed retry and performed no UI action. Previously recorded browser assertions remain; Narrator, real VM lifecycle, production event ingestion and owner acceptance remain open.

## Wazuh Windows parser contract review — 2026-12-23 05:52 UTC

- The tagged [4.14.11 Windows Agent default `ossec.conf`](https://raw.githubusercontent.com/wazuh/wazuh/v4.14.11/src/win32/ossec.conf) has one root element and the expected client/server nesting. The versioned [4.14 client reference](https://documentation.wazuh.com/4.14/user-manual/reference/ossec-conf/client.html) lists `server_ca_path` under enrollment and accepts a full CA path.
- These primary sources support the intended schema but cannot validate the protected installed file or the Windows native parser's result. Keep `(1226)` unresolved and await the elevated read-only diagnostic; no Agent service or config change was attempted.

## Current integration checkpoint — 2026-12-23 10:07 UTC

- **PASS — Manager/Agent:** read-only API with the configured CA returned Manager `Wazuh v4.14.11`, two agents, and `<registered-windows-agent>=active`; owner wrapper previously confirmed connected and retained the narrow FIM-only configuration. No MSI reinstall or FIM event.
- **PASS — isolated UI health:** current-source owner UAT UI/API `127.0.0.1:5176/8013` both returned HTTP 200. A disposable `5175/8012` current-source smoke used the target guard for `cyberlab_test` / schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, with Collector/jobs disabled; Admin login, persisted dashboard render and logout passed. That pair was stopped after the smoke. Any records shown were existing isolated UAT data, not Wazuh evidence.
- **Resource/topology:** Windows sample at 10:07 UTC: 2.65 GiB available / 15.19 GiB, CPU average 8%. Guest: Ubuntu 24.04.5, 2 vCPU, ~3.8 GiB RAM, ~46.5 GB free on `/var/ossec`, host-only plus NAT interfaces, NAT default route. UFW exact rules were not read because sudo requires interactive authentication; complete egress isolation is not claimed.
- **Version:** deployed Wazuh is 4.14.11-1; official 4.x release index now lists 4.14.12 after it. No update was performed. Agent/Manager same-version compatibility is verified; no explicit public OSS EOL date was identified in the reviewed official docs. Keep this support-status limitation in the final report.
- **Still gated:** do not enable the production Collector, add the broad minimum-level policy, create a production FIM event, change VM power, or publish Git. Await the previously requested one-event approval; exact VM lifecycle target/action and spoken Narrator acceptance remain owner-only.

## Host resource and provider refresh — 2026-12-23 10:08 UTC

- Read-only `VMAuthdService` status is Running/Automatic. `vmrun list` reports one VM, `dedicated Wazuh VM`; VirtualBox reports none. Host RAM is 2.94 GiB, below the 4 GiB guest start gate. No VM power or configuration operation was performed.

## Live continuation state — 2026-12-23 10:24 UTC

The Windows Wazuh Agent is now independently verified active on Manager 4.14.11. It remains FIM-only under the approved test directory; no event was created. Read-only SQL reconfirms production Collector disabled, with no policy or checkpoint in `cyberlab`. Production event ingestion remains gated because a minimum-level-5 policy would affect all alerts at or above that level. Host memory is 3.12 GiB available, and no additional VM was started. This update does not claim end-to-end production acceptance.

## Host-only firewall and UAT checkpoint — 2026-12-23 16:31 UTC

- Owner-supplied UFW output verifies inbound source restriction from host-only peer <WINDOWS_HOST_ONLY_IP> to guest <WAZUH_MANAGER_HOST_ONLY_IP> for SSH/API/Agent/enrollment ports 22/55000/1514/1515; routed traffic is disabled. Outbound is still allowed and the guest has a NAT default route, so network egress remains available.
- Production API/UI and current-source isolated UAT API/UI pass HTTP health checks. Use UAT only on 5177/8014, with test database cyberlab_test, schema m12_test_164f760d21a644baa506437ee4b6ab8a, and revision 20261221_03. No production or test database write was made in this refresh.
- A separate 5175/8012 loopback pair remains listening but its database/schema target is unverified; it was left untouched. vmrun list supplied by the owner shows only dedicated Wazuh VM running.
- Remaining gates: owner Narrator speech; an explicitly approved production policy plus genuine benign event and full event chain; a safe, exact live VM lifecycle selection; final Git review authorization. No Collector, VM, database, or Git mutation was performed here.

## Wazuh signature, support and current host checkpoint — 2026-12-23 16:47 UTC

- Revalidated the installed-source 4.14.11-1 DEB. SHA-256 matches the pinned provisioning value; the embedded signature and all three member hashes pass with the Wazuh key fingerprint 0DCFCA5547B19D2A6099506096B3EE5F29111145. No package changed on the guest.
- The Manager is active at 4.14.11-1 on Ubuntu 24.04.5 x86_64, 2 vCPU, with about 44 GiB free on the volume containing /var/ossec. Host now has only 0.93 GiB available, so do not start another VM or run an intensive workload. The dedicated Manager VM is already running.
- Owner UFW output verifies inbound host-only rules to guest <WAZUH_MANAGER_HOST_ONLY_IP> from <WINDOWS_HOST_ONLY_IP> for TCP 22/55000/1514/1515 and routed traffic disabled. Guest NAT interface/default route and outbound allowance remain; this is inbound restriction, not full egress isolation.
- Current official release notes list Wazuh 4.14.12 after 4.14.11 and Wazuh 5.0.0 as the new major release. No public OSS EOL date was found in the reviewed official docs. The current 4.14.11 Manager/Agent pair and alerts.json Collector contract have live evidence; no upgrade was performed.
- The local cyberlab_migrator credential was rotated after a failed read-only diagnostic printed its SQLAlchemy URL in tool output. The owner approved rotation. Production and test migration logins plus runtime-role login checks pass, and no schema/data changed.
- **Still gated:** Collector activation plus policy level 5 and one genuine FIM event can write production alert/incident/notification/audit data and may process any alert at level 5+. Do not proceed until explicit owner approval. Narrator speech and a safe selected app-mediated VM action remain outstanding.

## Current continuation revalidation — 2026-12-23 18:32 UTC

- No Manager, Agent, database, network or VM deployment was repeated. The exact `CyberLab-Wazuh` VM was already running; current host RAM is 6.49 GiB available. Guest identity is verified by strict pinned SSH as Ubuntu 24.04.5, 2 vCPU, ~3.0 GiB guest-available, and 44 GiB free on the volume containing `/var/ossec`.
- Host-only probes to TCP 22/1514/1515/55000 pass, and probes to the corresponding NAT address fail. The guest still has a NAT default route and outbound allow, so this does not establish egress isolation. No firewall change was made.
- Live API confirms Manager 4.14.11 and two active agents. `alerts.json` is missing from the pinned SFTP view, although the owner reports it exists in the root view. Read-only production guard confirms `cyberlab/public` at Alembic `20261221_03`, 0 Wazuh alerts, one disabled policy, and cursor sentinel `sftp-v3:source-not-created`, offset/file-size 0.
- The existing guest `alerts.json` is reported as 2,641,640 bytes. If SFTP visibility is repaired, Collector catch-up from byte zero may process historical lines. The one-event approval does not settle that backfill scope; inspect the marker and decide a bounded ingest/cursor plan before any live visibility mutation.
- Official Wazuh release notes list 4.14.12 (2026-12-21) after deployed 4.14.11 (2026-11-25), and 5.0.0 (2026-12-15). The current 5.0 Manager guide specifies 8 GB/4 cores minimum, above this guest's 4 GB/2 vCPU; it requires Indexer credentials/certificates and uses 1517/TCP for 5.x agent traffic, unlike the tested 4.14.11 profile. The tested 4.14.11 Manager/Agent pair is active and meets the approved 4.14 lab resource profile. No upgrade was made; the official release notes do not state an OSS EOL date. Sources: [release list](https://documentation.wazuh.com/current/release-notes/), [4.14.12 notes](https://documentation.wazuh.com/current/release-notes/release-4-14-12.html), [current Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [Agent compatibility](https://documentation.wazuh.com/current/installation-guide/wazuh-agent/index.html).
- Current production and guarded UAT health GETs are HTTP 200; UAT remains on `cyberlab_test` and no fixture was copied. Narrator speech and exact owner-approved live VM lifecycle remain NOT RUN. No M15, migration, event, merge or acceptance was performed.

### Collector cursor risk review — 2026-12-23 18:46 UTC

- Code-path review confirmed that a source appearing after the persisted `source-not-created` sentinel is read from offset zero and parsed by the live Collector. This matches the isolated first-file regression test. The guest-root alert file is approximately 2.64 MB, so making it visible can ingest existing history.
- Do not repair or expose the SFTP mount until the historical-line handling and cursor start point have a bounded, explicitly approved procedure. No operational change was made.

### SFTP ordering root cause — 2026-12-23 19:00 UTC

- Owner output confirms Manager JSON output and guest-root alert files. A pinned read-only check confirms the SFTP bind unit is inactive but enabled, its target is an unmounted directory, and the current-boot systemd journal records an ordering cycle with `local-fs.target`.
- A guarded repair script is prepared and locally validated. It backs up and corrects only the known mount unit, disables automatic activation, runs `systemd-analyze verify`, and daemon-reloads. It does not mount the source or restart Manager/Collector. Owner must run it because sudo is interactive.
- The first visible source would still start at byte zero. Do not start the mount until the production cursor/history handling is separately bounded; no second marker is approved or needed for diagnosis.

### Continuation checkpoint — 2026-12-24 15:26 UTC

- **Completed live gates:** owner confirmed the alert mount active and read-only; the guarded cursor baseline skipped existing history at verified EOF; one approved marker generated real alerts 145/146 and the Collector persisted them. Production snapshot: 305 alerts, 0 incidents, 0 notifications, one disabled policy. No DB migration or source deletion occurred.
- **Current availability:** `vmrun list` is empty and one host RAM sample showed 3.35 GiB available. This is below the goal's 4 GiB guest-start gate. Manager ports are unreachable, while the production app UI/API remain healthy on loopback. The Collector is configured enabled and reports source unavailable; persisted cursor remains at its verified offset with no gap.
- **Remaining acceptance:** authenticated browser review of the already-ingested alert and its CSV; a scoped way to exercise incident/notification creation without the current global policy; Narrator speech; safe app-mediated lifecycle on a specifically approved test VM; final owner review. Do not repeat the marker, enable the global threshold policy, import history, or start a VM while the stated resource gate fails.

### Read-only continuation checkpoint — 2026-12-24 18:19 UTC

- The exact `CyberLab-Wazuh` VM was already running; no power action was issued. A single host sample showed 6.25 GiB available, but the VM-start gate was not invoked. Production and isolated UAT UI/API health checks returned HTTP 200.
- Strict pinned SSH confirmed Manager active and the SFTP alerts path mounted `ro` (the systemd unit status query said inactive; `findmnt` is the source-of-truth for the actual mount). NAT is still the guest default route; do not claim complete network isolation.
- Read-only production cursor check confirms `cyberlab/public`, `cyberlab_app`, healthy/no-gap at EOF 19,222,528, history skipped, zero pending bytes, and no bytes after the cursor. Counts remain 347 alerts / 0 incidents / 0 notifications / 0 enabled policies.
- Manager API still reports the Windows endpoint disconnected. No second marker or broad policy activation was performed. Local HMAC helper tests pass, but no live key-match result exists because the current process lacks Administrator elevation and the owner-run attempt returned a Python syntax error.
- Chrome activation failed after one refreshed-window retry; no Browser UAT occurred in this refresh. Existing UAT evidence remains dated and unchanged. Narrator, second event, incident/notification chain, file-save confirmation, lifecycle test, and owner acceptance remain open; M07–M14 is **NOT READY**.

### Thời điểm policy và phần downstream còn thiếu — 2026-12-24 18:31 UTC

- Audit DB production xác nhận policy ngưỡng 5 số 1 bị tắt lúc 2026-12-23 17:28:15 UTC. Alert FIM endpoint thật 145 (rule 554, level 5) được tiếp nhận lúc 2026-12-24 09:23:37 UTC; vì vậy điều kiện policy sai tại thời điểm tiếp nhận và không dự kiến tự tạo incident/notification.
- Nội dung này đính chính cách hiểu thời điểm trước đây; không chứng minh lỗi tạo incident. Số liệu chỉ đọc hiện vẫn là 347 alerts, 0 incidents, 0 notifications và 0 policy đang bật.
- Endpoint vẫn mất kết nối. Không bật policy rộng hoặc tạo marker khác khi chưa có lượt event được owner duyệt mới. Policy giới hạn phạm vi cần thiết kế được duyệt riêng và migration production riêng trước khi dùng trực tiếp.

### Agent transport — kết quả mới nhất

- Windows service chạy, cấu hình XML/FIM hợp lệ; TCP/1515 tới Manager kết nối được nhưng TCP/1514 không kết nối được. Agent log cho biết enrollment bị từ chối vì IP trùng và không kết nối được server.
- SSH guest không sudo xác nhận Manager service active, process `wazuh-remoted` tồn tại, listener 1514 có mặt nhưng loopback connect probe thất bại. Không có quyền sudo để chạy status/log diagnostics hoặc sửa dịch vụ.
- Chưa restart, chưa đổi firewall/registration/key. Đây là blocker trước khi tái xác minh Agent và một event end-to-end mới được duyệt.

### Kiểm tra guarded start do owner chạy — 2026-12-25 04:14 UTC

- **BLOCKED — khởi động guest:** owner chạy `logs/uat/start-wazuh-manager-vm.ps1` bằng PowerShell Administrator. Script báo `Available RAM fell below the 4 GiB guest-start gate` và dừng trước thao tác khởi động VM. Output không có từng mẫu RAM nên không suy diễn số cụ thể.
- Không khởi động VM, đổi power state, thử SSH, thao tác Manager/Agent, ghi database/cursor/Collector/policy/source, đổi firewall hoặc network.
- Không bắt đầu vòng đo RAM lặp lại. Trong lúc chờ, chỉ dựa vào bằng chứng UAT cô lập đã có; tiếp tục guest khi một lần guarded start sau này vượt qua gate hiện hành.

### Xác minh chỉ đọc sau khi guest sẵn sàng — 2026-12-25 04:25 UTC

- **PASS — guest identity/resource:** `vmrun list` hiện thấy đúng `CyberLab-Wazuh`; strict pinned SSH thành công. Guest là Ubuntu 24.04.5 LTS amd64, 2 vCPU, 3.8 GiB RAM (3.1 GiB available), root volume 54 GiB với 44 GiB available. Không gửi lệnh start/stop VM.
- **PASS — Wazuh package/service:** `wazuh-manager` 4.14.11-1; `systemctl status` là active. Journal chỉ hiển thị lần service start, chưa xác định nguyên nhân queue.
- **FAIL — Agent transport:** API read-only báo hai agent; `cyberlab-windows-host` vẫn disconnected, last seen `2026-12-24T15:49:46Z`. TCP/1514 listener queue vẫn `129/128`.
- **BLOCKED — isolation:** guest có NIC NAT và host-only; default route vẫn đi qua NAT. Không thay đổi firewall hay route và không khẳng định đã cô lập egress.
- **PASS — production cursor:** read-only preflight xác nhận `cyberlab/public`/`cyberlab_app`, 347 alerts, 0 incidents, 0 notifications, 0 policy bật; cursor ở EOF `19,222,528`, no-gap, không byte mới.
- **PASS — app availability:** production 8000/5173 và UAT 8014/5177 trả HTTP 200. UAT startup guard xác nhận schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, runtime non-superuser; Collector/job workers tắt. Production Collector, VM job worker, inventory sync và metrics worker cũng được ép tắt trong lần khởi động.
- Không restart Wazuh, không đổi config/firewall, không tạo event hoặc ghi production database. Event chain, Narrator, VM lifecycle qua ứng dụng và owner acceptance vẫn mở.

### Owner-run sudo transport diagnosis — 2026-12-25 04:31 UTC

- Manager daemon status and recent journal were read with interactive sudo. Required daemons are running and the warning/error journal is empty. Manager log shows duplicate-IP enrollment rejection for existing Agent 001 while force replacement is disabled.
- Windows elevated diagnostics show `WazuhSvc=Running`, state disconnected, XML/scope PASS, prior key HMAC match PASS, and local duplicate-IP/TCP-1514 timeout errors. The host-only TCP/1514 kernel accept queue remains `129/128`.
- Diagnosis is partial: the rejected repeated enrollment is established, but the remoted accept-loop cause is not. Preserve Agent 001 and its key. Do not enable force, re-enroll, restart services, change firewall/network, or create another event based on this evidence alone. The next read-only check should capture `wazuh-remoted` process/thread state, socket counts and only allowlisted `<remote>` settings; no full configuration or keys should be emitted.
