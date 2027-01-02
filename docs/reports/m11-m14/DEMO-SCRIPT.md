# Kịch bản demo CyberLab Manager M00–M14

## Phạm vi và trạng thái dữ liệu

Runbook này tách rõ bằng chứng live hiện có với các bước chưa thể demo end-to-end. Không tạo alert giả, không chép fixture vào production, không chạy attack tool và không đổi network/VM state trong walkthrough mặc định.

Snapshot production browser gần nhất (2027-01-02 04:49 UTC): PostgreSQL `cyberlab/public`, revision `20261221_03`; Dashboard 9.083 `security_event`, 4 `system_status`, 0 `unclassified`. Alert 9081 là Wazuh rule 554, level 5, FIM “File added to the system.” CSV lọc có 42 dòng, chứa alert 9081 và audit `report.export` thành công. Alert 9081 chưa có incident/notification liên kết.

Inventory provider refresh khi đó thấy 5 VM, một đang chạy (`CyberLab-Wazuh`), bốn stopped; cả VMware và VirtualBox đều available và có 5 asset links. Refresh không gửi lifecycle command.

## Mở ứng dụng

- UI: `http://127.0.0.1:5173`
- Health API: `http://127.0.0.1:8000/api/v1/health`
- Swagger: `http://127.0.0.1:8000/docs`
- Đăng nhập bằng tài khoản Admin hiện có; không ghi mật khẩu vào screenshot, log hoặc tài liệu.
- Database production đã ở revision `20261221_03`; demo này không chạy migration.

## Walkthrough live an toàn

1. **Dashboard:** mở Dashboard và xem category breakdown. Snapshot gần nhất: 9.083 security events, 4 system-status events, 0 unclassified. Trạng thái Wazuh source đang degraded vì Collector bị pause trong lúc giữ cursor an toàn.
2. **VM inventory:** mở Virtual machines, bấm `Refresh providers` nếu cần cập nhật observation. Kỳ vọng VMware/VirtualBox trả inventory và trạng thái; refresh chỉ đọc/truy vấn provider, không đổi power state. Snapshot gần nhất là 5 VM, một running và bốn stopped.
3. **Agent và Alert:** mở Agents, chọn Windows Agent đang active, sau đó Alerts và mở alert 9081. Xác nhận rule 554, medium/level 5, category `security_event` và description “File added to the system.” Không suy luận alert này đã tạo incident.
4. **CSV/Audit:** trên Reports chọn Security alerts, lọc category `security_event` và severity `medium`, rồi tải CSV. Thao tác export tạo audit row `report.export`; lần kiểm tra live gần nhất tải 42 dòng, trong đó có alert 9081.
5. **Audit:** mở Audit logs và lọc `report.export`; lần gần nhất PostgreSQL ghi success với `row_count=42`.
6. **Notifications:** có thể xem notification center hiện tại. Badge unread không tự chứng minh một notification thuộc alert 9081; kiểm tra quan hệ alert/incident cụ thể trước khi khẳng định.
7. **Incidents:** alert 9081 hiện chưa liên kết incident/notification. Không bật policy global theo rule level trong demo mặc định; policy như vậy có thể ảnh hưởng nhiều alert mới.
8. **Simulation:** giới thiệu luồng metadata thủ công, evidence suggestions và xác nhận liên kết. Workflow này không chạy lệnh hoặc tấn công VM. Chưa có live scenario được xác minh xuyên qua Kali và target vì lab network giữa hai hypervisor chưa chứng minh dùng chung một segment cô lập.

## Gate còn mở trước demo detection-to-incident hoàn chỉnh

- Manager source có `alerts.json`, nhưng snapshot guest mới nhất cho thấy bind mount SFTP chưa hoạt động; SFTP target không thấy file. Production cursor ở `degraded/source_unavailable`, không gap và không partial record.
- Collector đang paused. Cursor recovery mode mới đã có regression PASS; live read-only preflight chưa đạt vì target file chưa hiện. Chỉ sau khi owner bật lại mount `ro`, xác nhận SFTP metadata và preflight báo READY mới cân nhắc `--apply` trong phạm vi đã duyệt.
- Sau đó mới tạo đúng một FIM marker lành tính và kiểm tra event thật qua Dashboard, Notification, Incident, Audit và CSV. Alert 9081 là evidence thật đã tồn tại, nhưng chưa có incident/notification chain.
- Real VM lifecycle cần chọn đúng VM an toàn và xác nhận hành động trước khi power state thay đổi. Không dùng VM vulnerable cho thử nghiệm tự động.

## Regression đã chạy

- Từ thư mục `backend`: `.\.venv\Scripts\python.exe -m pytest -q tests\test_m07_security_postgres.py`: 49 passed trên `cyberlab_test`; một cảnh báo deprecation Starlette/httpx. Test không chạy trên `cyberlab`.
- Ruff check, cursor-file format check và targeted MyPy đều PASS. Đây là regression evidence, không thay thế live acceptance.

## Kết thúc

Không dừng process của owner. Chỉ dùng `scripts\stop.ps1` khi chủ động kết thúc các service CyberLab do dự án quản lý và đã kiểm tra PID ownership. M07–M14 vẫn **NOT READY** cho nghiệm thu cuối; M03–M06 đã accepted; không mở M15.
