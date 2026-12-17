# Sổ nợ kỹ thuật

Sổ này ghi nhận các vấn đề đã xác minh trong MVP hiện tại. M00 chỉ ghi nhận và phân công xử lý; không thay đổi hành vi ứng dụng hoặc coi vấn đề là đã được giải quyết.

| ID | Vấn đề và bằng chứng | Tình trạng tại M00 | Milestone xử lý |
|---|---|---|---|
| TD-001 | [`AlertsPage.jsx`](../../frontend/src/features/alerts/AlertsPage.jsx) gọi `useState` nhưng chưa import từ React. | **OPEN** — phát hiện khi rà soát source; không sửa trong M00. | M02 |
| TD-002 | [`hypervisors.py`](../../backend/app/integrations/hypervisors.py) có thể báo VM VMware là `poweredOff` khi `vmrun list` chạy thành công nhưng không liệt kê reference của VM đó. Thiếu quan sát có thể bị hiểu nhầm là VM đã tắt. | **OPEN** — phát hiện suy diễn trạng thái; không sửa trong M00. | M04 |
| TD-003 | Chưa có automated test suite cho backend. Backend tests được ghi **NOT RUN**. | **OPEN** — repository hiện không có backend test suite. | M02 |
| TD-004 | `python -m compileall -q backend\app backend\main.py` bị **BLOCKED** khi Windows từ chối ghi `.pyc` vào `__pycache__` (`WinError 5`). Kiểm tra AST riêng trong bộ nhớ đã **PASS** cho 22 file Python; kiểm tra đó không xác minh việc ghi bytecode. | **BLOCKED** — kiểm tra lại sau khi thiết lập môi trường M02. | M02 |

## Mốc xử lý

- M02 xử lý TD-001, bổ sung automated backend tests cho TD-003 và thử lại compileall cho TD-004.
- M04 xử lý TD-002: giữ trạng thái `unknown` hoặc unavailable khi VMware chưa xác nhận được; không coi VM vắng trong listing là bằng chứng VM đã tắt.
- Giữ mỗi mục ở trạng thái mở cho đến khi milestone xử lý có bằng chứng triển khai và kiểm tra phù hợp.
