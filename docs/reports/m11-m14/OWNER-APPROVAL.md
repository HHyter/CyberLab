# Gói quyết định của chủ dự án — M07–M14

Đây là danh sách việc cần người sở hữu dự án tự thực hiện hoặc quyết định khi có điều kiện. Không mục nào được xem là đã phê duyệt chỉ vì xuất hiện trong tài liệu. Không cần trả lời Codex cho các bước kiểm tra phần mềm đã chạy; các mục dưới đây cần truy cập nguồn thật, thao tác trên host hoặc nghiệm thu thủ công.

**Ngày lập:** 2026-12-19 UTC
**M03–M06:** ACCEPTED theo xác nhận trước đây
**M07–M14:** chưa được nghiệm thu
**Database:** `cyberlab` hiện ở Alembic head `20261219_02`; không chạy migration/restore/import thêm trong gói này.

| Decision ID | Requested (UTC) | Quyết định / thao tác cụ thể | Bằng chứng hoặc điều kiện cần | Owner decision/date |
|---|---|---|---|
| O-01 | 2026-12-19 | Chọn guest Linux được hỗ trợ và xác nhận có thể đăng nhập console để đọc OS, RAM/disk, route, DNS và listener | Hiện chỉ có host inventory và ảnh UI; không suy ra trạng thái guest từ VMware inventory | PENDING — no owner decision received |
| O-02 | 2026-12-19 | Phê duyệt hay từ chối cài Wazuh Manager phiên bản nhẹ trên guest đã xác minh; chỉ cài Manager, không tự thêm Indexer/Dashboard/exporter | Cần OS/version, nguồn gói/chữ ký, disk/RAM headroom, network isolation, exact target và rollback | PENDING — no owner decision received |
| O-03 | 2026-12-19 | Xác nhận isolation trước một sự kiện FIM benign được giới hạn vào file thử nghiệm | Guest route/interface, host-only/NAT/firewall evidence; không bridge vulnerable VM ra mạng vật lý | PENDING — no owner decision received |
| O-04 | 2026-12-19 | Chọn recipient role/group cho notification và cho phép kiểm thử một alert thật không gây hại | Wazuh source/agent khỏe, verified trust, nguồn event, thời điểm và đường audit/notification | PENDING — no owner decision received |
| O-05 | 2026-12-19 | Thực hiện browser UAT với tài khoản/role phù hợp: login/session, navigation, incident/policy, simulation metadata, CSV download, dialog cancel/double submit, keyboard/focus/responsive | Dùng hướng dẫn trong `OWNER-UAT.md`; không gửi mật khẩu/ảnh chứa dữ liệu nhạy cảm vào chat | PENDING — no owner decision received |
| O-06 | 2026-12-19 | Kiểm tra thực tế với Narrator hoặc screen reader khác | Kiểm tra accessible name, live region, dialog focus, status/denied announcement; ghi nhận điều nghe được, không suy từ DOM | PENDING — no owner decision received |
| O-07 | 2026-12-19 | Review checkpoint `../m07-m10/GIT-CHECKPOINT.md` và quyết định riêng việc publish | Repo `https://github.com/HHyter/CyberLab.git`; branch `feature/m07-wazuh`, HEAD `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`; `origin/main` `ea542de524a27b832b0d0b09d6425cf0a84c2565`; HEAD là ancestor; remote feature ref chưa tồn tại; working tree có thay đổi M07–M14 dùng chung file; 0 staged. Checkpoint liệt kê đúng path và kết quả diff/secret scan. Active goal cấm stage/commit/push; chưa thực hiện. | PENDING — no owner decision received; no Git mutation |
| O-08 | 2026-12-19 | Xem xét kết luận phần mềm và quyết định M07–M14 ACCEPTED hay yêu cầu sửa | Tách rõ BLOCKED live gates khỏi phần mềm; chỉ owner mới nghiệm thu | PENDING — no owner decision received |
| O-09 | 2026-12-19 | Giải quyết xung đột bộ lọc audit M12-004 giữa `docs/05-ui.md` và `docs/04-api.md` | Chủ dự án chỉ đạo tự xử lý các mục BLOCKED và tự cập nhật khi cần; đã thêm GET filters `actor_id`, `from`, `to` có timezone, kiểm thử trên schema PostgreSQL cô lập, không migration/ghi dữ liệu thật. | RESOLVED — 2026-12-19; implementation authorized, milestone acceptance remains pending |

## Quy trình sau khi điều kiện sẵn sàng

1. Hoàn tất O-01 trước khi cài package hoặc bật VM; dừng nếu guest network có bridge/route không được phép.
2. Ghi kết quả O-02 và O-03 trước khi chạy collector hoặc tạo bất kỳ event nào.
3. Dùng đúng một benign event cho O-04; lưu provenance ID/timestamps, kiểm tra DB notification/incident/audit và xóa/rollback chỉ dữ liệu thử được xác định rõ.
4. Thực hiện O-05/O-06 trong browser; dùng disposable account/data nếu workflow ghi dữ liệu.
5. Review code và báo cáo; quyết định O-07 và O-08 độc lập. Không có commit, push, merge, tag, live install hoặc M15 tự động.
