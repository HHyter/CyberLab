# Kế hoạch tích hợp live M07–M14

**Trạng thái:** Kế hoạch để owner duyệt trước khi thao tác trên guest, nguồn Wazuh hoặc dữ liệu ứng dụng. Không phải bằng chứng triển khai live.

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
