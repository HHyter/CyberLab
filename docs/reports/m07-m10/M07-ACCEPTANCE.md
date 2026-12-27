# M07 — Wazuh Deployment: kết quả kỹ thuật

## Package-integrity supplement — 2026-12-21 13:14 UTC

- Đã tải Wazuh Manager và Agent 4.14.11 Ubuntu amd64 vào `%TEMP%` để kiểm tra. SHA-512 của cả hai artifact khớp sidecar chính thức; file kích thước 642,427,378 và 13,673,850 byte. Đây là **PASS cho checksum match**, không chứng minh chữ ký GPG độc lập.
- `gpg`/`gpgv` không cài trên host; package signature **NOT RUN**. Không cài Wazuh hoặc verifier. Các file `.deb` công khai vẫn ở `%TEMP%`, không trong repository.
- Các đoạn lịch sử ghi “chưa tải package” vẫn đúng tại thời điểm ghi nhưng được supersede cho bước checksum; Manager live health, guest suitability, topology no-Filebeat, GPG verification và owner acceptance vẫn **BLOCKED/PENDING**.

**Software gate:** VERIFIED cho read-only adapter, configuration, API contract và isolated tests; quyết định phát hành Wazuh để triển khai còn BLOCKED vì chưa xác nhận vòng đời hỗ trợ và target.
**Live gate:** BLOCKED.
**Owner:** PENDING — không tự đánh dấu nghiệm thu.

## Bổ sung tài liệu/package — 2026-12-20 21:15 UTC

- Host refresh chỉ đọc lúc 21:15:41 UTC: RAM trống 5.68/15.19 GiB; CPU 11%, 9%, 22% (mean 14%); D: trống 127.63 GiB; cả VMware và VirtualBox đều báo không có VM đang chạy; Wazuh Windows service không có. Guest-start preflight 6 GiB chưa đạt.
- Winget metadata cho Gpg4win 5.1.2 đã được kiểm tra nhưng chưa cài. Không có GPG/GPGV hiện hữu; OpenPGP signature/package digest verification vẫn NOT RUN. Không đổi VM, service, package, network, database hoặc Git.

## Bổ sung tài liệu/package — 2026-12-20 21:07 UTC

- Hướng dẫn 4.14 mô tả Wazuh Server là Manager + Filebeat; package Manager/Filebeat được cài riêng, Filebeat chuyển alerts/events tới Indexer. Tài liệu cho phép disable Manager Indexer connector và skip bước cấu hình Indexer khi không dùng vulnerability detection. Nó **không nói rõ** rằng Manager không Filebeat là topology được support. Local JSON Collector plan vì vậy vẫn là giả thuyết; cần smoke test Manager không Filebeat trên guest cô lập.
- APT amd64 package index trả metadata `wazuh-manager=4.14.11-1`, size 642,427,378 bytes, SHA256 field `73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167`. Chỉ đọc index trong memory, không tải `.deb`. `gpg`/`gpgv` không có trên PATH hoặc trong các thư mục cài phổ biến đã dò; signature và package digest verification vẫn NOT RUN. Đây chưa phải evidence provenance PASS.
- Host resource snapshot 2026-12-20 21:07:24 UTC: 5.79 GiB RAM free/15.19 GiB, CPU mean 2.41% qua 3 mẫu ngắn, D: còn 127.63 GiB. Guest-start gate 6 GiB chưa đạt; không khởi động VM.

**Cập nhật read-only mới nhất, 2026-12-18 22:58 UTC:** một lần start/soft-stop VMware Ubuntu 64-bit được owner duyệt đã hoàn tất. Console đến GNOME login; VMware Tools báo running và có DHCP lease. Không nhập credentials. Guest release/resources/routes/listeners chưa đọc; NIC config NAT + VMnet1 không chứng minh isolation và NAT có thể cho outbound. Xem TV-40 trong TEST-RESULTS.md. Trạng thái này supersede các dòng “no guest was started” ở các snapshot sớm hơn; không cấp quyền cài service hoặc start lặp lại.

## Scope and evidence

- Working branch: `feature/m07-wazuh`; base fingerprint trước thay đổi: `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`. Các thay đổi vẫn local/uncommitted.
- Wazuh 4.x integration là host-initiated, HTTPS CA-verified Manager API và SFTP host-key-pinned chỉ đọc; Manager version phải khớp version line. Có timeout, page/response/read bounds và generic errors không echo credential.
- Runtime mặc định không bật collector; mẫu `backend/.env.example` để trống credentials/CA/host keys, không có endpoint/path do UI cung cấp.
- `docs/reports/m07-m10/M07-PROVISIONING-GATE.md` có tài nguyên host, service inventory, guest-target gap, nguồn release chính thức và exact approval prerequisites.
- Kiểm thử `tests/test_wazuh_parser.py` bao gồm unsupported major/version, pagination, CA failure, invalid credential redaction, pinned-host policy, read-only bounded SFTP, malformed/partial/oversized parser input và unknown optional agent fields.

## Capacity and compatibility

Resource-gate follow-up: the post-worker-cap frontend test rerun passed 38/38 at 15:42:43 UTC after a 2.43 GiB preflight. RAM then fell to 1.68 GiB at 15:43:02 UTC. The 15:52:33 UTC sample measured 2.18 GiB free and 88.1% mean CPU across three one-second samples. Backend pytest later passed 144 tests + 13 subtests after a 4.90 GiB preflight at 22:16:56 UTC; post-run sample at 22:18:34 UTC showed 5.42 GiB free and 100% CPU. RAM at 22:23:58 UTC was 6.29 GiB; CPU was still 100% at 22:24:39 with `MsMpEng` leading the process counter. Resource-only samples at 22:27:36, 22:29:48, and 22:31:06 UTC showed 6.32, 6.53, and 6.27 GiB free RAM; CPU means were 100%, 99.0%, and 100%. The last sample had three 100% readings. These did not refresh provider/service/disk status or attribute later CPU load. No VM was started or process stopped.
Read-only real-host refresh at 22:34:21 UTC found no running VMware or VirtualBox VM; VirtualBox 7.2.20r175154 had one registered VM; PostgreSQL 18 was Running, no Wazuh Windows service was present, and C:/D: had 25.97/129.72 GiB free. This did not inspect guest OS/resources/routes and caused no state change.
After CPU counter cross-check showed 10.9–11.4% total at 22:35:58–22:36:00 UTC, the clean frontend checks and backend full suite were rerun sequentially and passed. Post-suite at 22:40:04 UTC showed 6.96 GiB RAM free and 2.0% mean CPU. These host measurements still do not establish Manager-only fit in a guest.

Provider/VM inventory metadata was checked at 14:30 UTC (TV-12). Host/provider running-state sample at 2026-12-18 15:14:13 UTC showed Windows 11 Pro, 12 logical CPUs, 15.19 GiB visible RAM, 2.16 GiB free, 78.7% average CPU across five one-second samples, PostgreSQL 18 Running, no Wazuh Windows service, and zero running VMware/VirtualBox VMs (TV-21). A separate resource-only sample at 15:36:58 UTC showed 2.20 GiB free and 80.7% mean CPU across three one-second samples (TV-23); it did not refresh provider/service/disk state. Disk free space was last measured at 15:03 UTC: C: 20.69 GiB and D: 131.71 GiB. No guest was started; guest OS/version, free resources, routes and isolation remain unknown.

### Version decision evidence

| Candidate | Official evidence | Compatibility conclusion |
|---|---|---|
| Wazuh 5.0.0, released 2026-12-15 | Manager startup requires Indexer credentials/certificates. Manager minimum is 8 GiB/4 CPU; all-in-one quickstart for 1–25 endpoints is 4 vCPU/8 GiB/120 GB for 90 days. API is HTTPS/55000; 5.x agents use TCP/1517. | Not deployable through the current 4.x-only adapter without a new, separately tested API and source adapter. Provider sample at 15:14:13 UTC had 2.16 GiB free/78.7% CPU; resource-only sample at 15:36:58 UTC had 2.20 GiB free/80.7% CPU. No headroom proven. |
| Wazuh 4.14.11, latest 4.x release listed 2026-11-25 | Owner prefers a light footprint and does not require newest overall. Docs install `wazuh-manager=4.14.11-1` separately, support disabling the Indexer connector and install Filebeat as a separate package; the server guide nevertheless defines Wazuh Server as Manager + Filebeat and does not explicitly certify a no-Filebeat topology. Quickstart lists 4 vCPU/8 GiB/50 GB for 1–25 endpoints with all central components; this is not a Manager-only sizing floor. JSON alerts default to `/var/ossec/logs/alerts/alerts.json`; Manager API defaults to HTTPS/55000. Current official repo index reports an amd64 package of 642,427,378 bytes, but signature/hash verification has not run. Docs reviewed do not declare a 4.14 maintenance/security duration. | Candidate only. Requires confirmed guest OS/architecture, cryptographic repo/package verification, isolated no-Filebeat smoke test, actual capacity, maintenance/support review and network boundary. |

Official sources: [5.0.0 release notes](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html), [5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html), [5.0 Quickstart](https://documentation.wazuh.com/current/quickstart.html), [4.x release list](https://documentation.wazuh.com/current/release-notes/index-4x.html), [4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [4.14 alert management](https://documentation.wazuh.com/4.14/user-manual/manager/alert-management.html), [4.14 Indexer integration](https://documentation.wazuh.com/4.14/user-manual/manager/indexer-integration.html), [5.0 migration guide](https://documentation.wazuh.com/current/migration-guide/index.html).

## Status

- **PASS:** software settings fail closed while unconfigured; TLS/host-key checks and read bounds covered by fake transport tests; invalid credentials do not appear in errors.
- **PASS:** application’s public health check and existing regression remain operational.
- **PASS — DOCUMENT REVIEW ONLY:** Official docs confirm a separate Manager package, a disable-able Indexer connector and locally written JSON alerts. The Wazuh Server guide describes Manager + Filebeat; no-Filebeat service health is unverified and must not be marked supported yet. The no-Indexer config is documented; the full Manager-only runtime is not proven by this document review. See TV-19/TV-19A.
- **BLOCKED:** Manager installation/live health/API verification. One scoped Ubuntu read-only start/soft-stop completed, but console authentication was unavailable and no guest OS/resource/route evidence was obtained. Wazuh is not installed; package/service approval remains pending. Latest post-stop host sample at 22:58:45 UTC showed 6.88 GiB free RAM and 7.7% brief CPU mean; this does not establish guest or Manager capacity. Configured guest resources below the all-in-one baseline do not prove whether Manager-only will or will not fit.
- **BLOCKED:** 4.14.11 is pinned as a candidate package/version/source, but maintenance duration and a tested lower Manager-only sizing floor are not stated in the official sources reviewed. Guest OS/architecture, current headroom under representative load, isolation and GPG package-signature verification remain open. Manager/Agent package SHA-512 comparisons now PASS (see 2026-12-21 13:14 supplement). No package was installed.
- **BLOCKED:** `M07-006` dry-run installation validation because no target or installation plan/script has been selected. No package install was run.
- **Owner decision:** the light-footprint preference is captured as Manager-only 4.14.11 with Indexer connector disabled and no Indexer/Dashboard/Filebeat. One diagnostic guest start/soft-stop for read-only inspection was separately approved and completed; this does not approve a repeat start, package/service/network changes, agent enrollment or event generation. Defer deployment until a compatible guest, actual capacity/network review, package verification and exact scoped approvals are recorded. See [approval bundle](../../tickets/m07-m10/OWNER-APPROVAL.md) and [blockers](BLOCKERS.md).

## Decision

Software integration is ready for source-level review. M07 is **NOT READY for owner acceptance** until the live Manager gate is approved and verified. No Indexer, Manager, exporter, guest software, firewall, VM configuration or database was changed; the one approved diagnostic guest start/soft-stop is recorded in TV-40.

## Dedicated Manager guest update — 2026-12-21 16:20 UTC

- Later evidence supersedes the earlier statements that GPG/package verification was NOT RUN and that guest OS facts were unknown: Wazuh 4.14.11-1 Manager/Agent package verification is PASS under the official key, and the owner-visible console shows Ubuntu Server 24.04.5 LTS x86_64 booted to a logged-in shell.
- Host-side read-only checks confirm TCP/22 reachability over NAT and VMX topology NAT + VMnet1 with no bridged NIC. WSL OpenSSH's ED25519 key matches the public key shown by cloud-init in the owner console and is pinned in a user-local file outside Git. Client-key setup/authenticated SSH remain NOT RUN. Guest RAM, exact `/` and `/var/ossec` free bytes, VMnet1 interface/address, routes, listeners and isolation are not yet verified.
- Latest host RAM sample is about 2.71 GiB free. No Wazuh package/service, firewall, database or existing VM was changed. Guest root summary reports 27.86 GB versus 60 GiB virtual disk capacity; exact partition/free space must be inspected before Manager first start.
- M07 remains **NOT READY**. Manager-only no-Indexer runtime, API/SFTP least privilege, Collector, genuine FIM event chain, rollback and owner acceptance remain unverified. Wazuh Agent 4.14.11 conflicts with Manager 4.14.11 and requires a separately selected supported guest.

## Current checkpoint — 2026-12-22 03:05 UTC

- **PASS (local):** Wazuh bootstrap regression 20/20, PowerShell syntax, Bash syntax and no-apply provisioning preflight.
- The local management SSH private key now has only current-account/SYSTEM allow entries; the provisioner’s ACL helper has been executed against that exact dedicated key and verified. This is host key-file security evidence, not guest authentication.
- **PASS (guest facts only):** Ubuntu Server 24.04.5 amd64, 2 vCPU/3.8 GiB, 55 GiB root with 48,322,830,336 bytes free, NAT + VMnet1, no bridge. NAT egress remains; full egress isolation is not claimed.
- **BLOCKED:** host-only SSH/22 is reachable, but the pinned-key-only login failed. No guest credentials from chat were replayed and no interactive password login or sudo operation was attempted.
- **NOT RUN:** Manager service, SFTP jail/mount, Collector API identity/live RBAC checks, Agent, genuine alert, PostgreSQL event ingestion, notification/incident/audit/CSV chain, live VM lifecycle and final owner acceptance.
- M07 remains **NOT READY**. No database, guest service/firewall, network, other VM or Git history was changed in this checkpoint.

## Current live acceptance status — 2026-12-22 04:42 UTC

- **PASS:** Wazuh Manager 4.14.11 is running behind the verified TLS gateway. API returned internal manager agent `000:active`. Host-key-pinned SFTP returned metadata only and skipped old alert history. These are source-connectivity checks, not event-ingestion acceptance.
- **PASS:** production database head check is read-only at `20261221_03`; Wazuh/backend tests 58/58 and local Wazuh policy/helper tests 28/28 passed.
- **BLOCKED:** no external endpoint Agent is installed; Windows elevation is unavailable and guest 1514/1515 remain closed. No FIM event or real alert reached PostgreSQL. Collector stays disabled to preserve production data until one-event ingestion is explicitly approved.
- **NOT RUN:** full genuine event chain and owner acceptance. M07 remains **NOT READY**; no M15 work.

### Current guest facts — 2026-12-22 04:49 UTC

- Strict pinned key-only SSH passed. Guest has 3.20 GB available RAM and 46.48 GB free on `/`/`/var/ossec`; Manager and gateway units are active.
- Listener review shows 1514 host-only, 55000 host-only, 55001 loopback and no 1515. Latest UFW read requires sudo authentication and is NOT RUN; no firewall change was made.

## Genuine isolated FIM and Manager verification — 2026-12-22 05:44 UTC

- **PASS:** Manager 4.14.11-1 is active on Ubuntu Server 24.04.5. Read-only guest sample: 3,244,658,688 bytes available RAM, 46,479,396,864 bytes free on root/`/var/ossec`; Manager unit cgroup memory was 251,367,424 bytes in one light-load sample. TCP/1514 and gateway/55000 bind only to VMnet1; raw API/55001 is loopback-only; 1515 is absent. These are observed bindings, not a peak-load test.
- **PASS — one genuine event in isolated UAT:** FIM observed a benign test-file create under `/var/tmp/cyberlab-fim-uat`; Wazuh alert 562/rule 554/level 5 was read by the host-initiated Collector and persisted only in `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a`. The schema stayed at `20261221_03`; runtime role was non-superuser.
- **PASS — downstream API evidence:** alert detail, Dashboard, linked incident 1, notification, `security.incident.auto_create` audit and both CSV exports returned expected content. The test policy was disabled afterward. A year-9999 `lastKeepAlive` sentinel from Manager agent `000` had previously caused detail endpoints to return 503; `_parse_timestamp` now maps it to unknown and catches timestamp conversion overflow. Regression: **59 passed**, one existing Starlette/httpx deprecation warning; Ruff PASS.
- **PASS — rollback:** temporary FIM file removed, original Manager config hash restored byte-for-byte to `79e438c1d0cc6ffbfcb6e35ee83bb2d79d0e9428ff55fddcd2bc2e5a20141988`, temporary backup removed after verification, Manager active after restart. Current-source UAT ports 8012/5175 were stopped. Production and older UAT services remain untouched.
- **BLOCKED:** M08 external Agent remains uninstalled because Windows elevation is unavailable; 1514 is filtered and 1515 absent. M08-006 is not met by built-in manager agent `000`.
- **BLOCKED:** production Collector ingestion remains off; no UAT/fixture rows were copied to `cyberlab`. Owner acceptance remains pending.

### Runtime source reload follow-up — 2026-12-22 05:58 UTC

- **PASS:** the approved project scripts restarted production UI/API from current local source. Startup database/least-privilege guard and health/OpenAPI checks passed; production remains at `20261221_03`, Collector disabled, loopback-only.
- This deploys the sentinel timestamp recovery to the current process but does not close the separate Windows Agent, production event, real VM lifecycle, or owner acceptance gates.
## Runtime follow-up — 2026-12-22 15:27 UTC

- **PASS — Manager runtime:** `wazuh-manager 4.14.11-1` và API gateway active trên VM riêng; `/var/ossec` còn khoảng 46.4 GB trống. Manager 1514 host-only bind, API gateway 55000 host-only, internal API 55001 loopback.
- **BLOCKED — endpoint Agent:** host Windows VMnet1 là source trên host-only network; Windows PowerShell không elevated, chưa cài Agent. Manager 1514 chưa reachable từ host; enrollment 1515 chưa listen. Guest sudo cần owner nhập mật khẩu/duyệt thao tác. Package Agent MSI có Authenticode hợp lệ; chưa cài.
- **NOT RUN:** production ingest, owner acceptance, live VM lifecycle và Narrator speech. Manager acceptance không đồng nghĩa M07–M14 được owner nghiệm thu.

### Current acceptance evidence — 2026-12-23 04:54 UTC

- **PASS:** Manager 4.14.11-1 and API gateway active; strict pinned SSH, guest identity/resources and host-only versus NAT TCP probes reverified. Exact current UFW policy remains NOT RUN because noninteractive guest sudo requires authentication.
- **PASS — local recovery regression:** the Agent retry guard handles a previously applied approved-scope config while rejecting unrecognized drift; failed connection output is bounded/redacted. PowerShell test and syntax checks pass.
- **FAIL — external Agent runtime:** `WazuhSvc=Stopped`; no state file or client key. The protected Windows log/config could not be read by the current process. Stop root cause remains unknown, so no endpoint heartbeat is claimed.
- **NOT RUN:** genuine production FIM event, production Collector/database chain, real VM lifecycle, spoken Narrator acceptance and owner sign-off. M07 is **NOT READY**; M03–M06 remain accepted.

## Windows Agent connected — 2026-12-23 09:54 UTC

- **PASS:** the owner-run elevated wrapper at 09:28 UTC reports Wazuh Agent 4.14.11-1, WazuhSvc Running/Automatic and connection `connected`. The independent read-only Manager API verification at 09:54 UTC reports Manager 4.14.11, two agents and `<registered-windows-agent>=active`.
- **PASS — approved collection scope:** only the FIM test directory is monitored. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response are disabled. No FIM event was generated during installation or this verification.
- **BLOCKED:** production Collector and event-to-incident acceptance remain gated. Current production `cyberlab` has no initial Manager checkpoint or security policy; creating the proposed minimum-level-5 policy would apply to every alert at level 5 or higher. The production write/worker/event approval is still pending.
- **NOT RUN:** Narrator speech, live VM lifecycle through CyberLab, and owner acceptance. M07 remains **NOT READY**.

## Current live-state supplement — 2026-12-23 10:07 UTC

- **PASS — deployed Manager/Agent connectivity:** Wazuh Manager 4.14.11-1 and external Windows Agent 4.14.11-1 are active. Owner wrapper reports `connected`; independent CA-verified API reports `<registered-windows-agent>=active`.
- **PASS — scope containment:** FIM only under the approved test directory; Windows Event Logs, Syscollector, SCA, rootcheck and Active Response disabled. No FIM event or production record was created.
- **BLOCKED — Collector evidence:** production Collector remains disabled; a genuine production event/policy needs scoped owner approval. Narrator, live VM lifecycle and overall M07–M14 owner acceptance are not run/pending. This supplement does not mark M07 accepted.

## Production/current-source refresh — 2026-12-23 10:35 UTC

- **PASS — Manager and external Agent:** Manager 4.14.11-1 and Windows Agent 4.14.11-1 are running; the owner wrapper reports `connected`, and the CA-verified Manager API confirms `<registered-windows-agent>=active`.
- **PASS — source/runtime readiness:** production UI/API are running from current workspace source on loopback `5173/8000`; health, Swagger and 78-path OpenAPI pass. Production database is at `20261221_03`; workers (VM jobs, inventory sync, metrics and Collector) were disabled for this session. No migration or application-data write occurred.
- **NOT RUN/BLOCKED:** no genuine production event was generated or ingested; the production Collector and policy remain disabled pending owner approval. Exact guest UFW state is not verified; no complete guest isolation claim. Real VM lifecycle and Narrator remain NOT RUN. M07 is not owner-accepted.

## Live API gateway route guard — 2026-12-23 10:55 UTC

- **PASS:** CA-verified TLS gateway returned 403 for forbidden `GET /agents/001/key` and 405 for `POST /agents`, using only a syntactically valid dummy bearer token. No key/body was printed and neither request was proxied as an application write.
- This supplements the allowed Manager/Agent read checks; it does not enable Collector or prove the genuine event chain. M07 remains not owner-accepted.

## Current live integration supplement — 2026-12-27

- **PASS — Manager/Agent/Collector:** Manager 4.14.11 and Windows Agent 001 were active; the approved read-only Collector ingested genuine production FIM alerts `9039` and `9053` with a healthy/no-gap source checkpoint. Alert `9039` has the separately verified incident, notification and audit effects; `9053` had no downstream effect while policies were disabled.
- **PASS — five-VM inventory and selected lifecycle evidence:** production inventory has five VM/asset links. VMware Ubuntu Start/Restart/Shut down and VirtualBox Kali saved-state Resume were verified through the application with provider/job/audit evidence.
- **BLOCKED — Linux target/Kali lab:** on 2026-12-28, Kali NAT was persistently disabled and the Ubuntu target's NAT NIC was removed, leaving separate VBox host-only and VMware VMnet1 segments. The target guest has no verified console facts or Wazuh Agent enrollment; no shared Kali-to-target path is proven. Do not represent Windows FIM as Kali activity.
- M07's tested Manager/Windows live paths are verified, but M07–M14 remain pending owner acceptance. The 4.14.11 runtime was not upgraded; no database migration or Wazuh/Manager firewall change occurred in this supplement.
