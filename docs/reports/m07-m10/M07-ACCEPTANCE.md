# M07 — Wazuh Deployment: kết quả kỹ thuật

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
- **BLOCKED:** 4.14.11 is pinned as a candidate package/version/source, but maintenance duration and a tested lower Manager-only sizing floor are not stated in the official sources reviewed. The guest OS/architecture, current headroom under representative load, isolation and package-signature verification remain open. No package was downloaded or installed.
- **BLOCKED:** `M07-006` dry-run installation validation because no target or installation plan/script has been selected. No package install was run.
- **Owner decision:** the light-footprint preference is captured as Manager-only 4.14.11 with Indexer connector disabled and no Indexer/Dashboard/Filebeat. One diagnostic guest start/soft-stop for read-only inspection was separately approved and completed; this does not approve a repeat start, package/service/network changes, agent enrollment or event generation. Defer deployment until a compatible guest, actual capacity/network review, package verification and exact scoped approvals are recorded. See [approval bundle](../../tickets/m07-m10/OWNER-APPROVAL.md) and [blockers](BLOCKERS.md).

## Decision

Software integration is ready for source-level review. M07 is **NOT READY for owner acceptance** until the live Manager gate is approved and verified. No Indexer, Manager, exporter, guest software, firewall, VM configuration or database was changed; the one approved diagnostic guest start/soft-stop is recorded in TV-40.
