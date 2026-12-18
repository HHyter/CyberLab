# Sổ nợ kỹ thuật

Sổ theo dõi vấn đề tồn đọng và bằng chứng xử lý. M00 ghi nhận ban đầu; milestone xử lý cập nhật trạng thái khi có thay đổi và kiểm tra xác minh.

| ID | Vấn đề và bằng chứng | Trạng thái hiện tại | Milestone xử lý |
|---|---|---|---|
| TD-001 | Trước M02, [`AlertsPage.jsx`](../../frontend/src/features/alerts/AlertsPage.jsx) gọi `useState` nhưng chưa import từ React. | **RESOLVED tại M02** — đã import hook; frontend production build PASS. | M02 |
| TD-002 | [`hypervisors.py`](../../backend/app/integrations/hypervisors.py) từng có thể báo VMware là `poweredOff` chỉ vì VM vắng trong `vmrun list`. | **RESOLVED tại M04** — [`hypervisor_adapters.py`](../../backend/app/integrations/hypervisor_adapters.py) chỉ báo `running` khi được liệt kê; trạng thái stopped/suspended cần inventory, VMX/checkpoint và lock evidence đã xác thực. Thiếu listing đơn lẻ không chứng minh VM đã tắt; mơ hồ vẫn là `unknown`. Regression/provider smoke PASS. | M04 |
| TD-003 | Trước M02 chưa có automated test suite cho backend. | **RESOLVED tại M02** — thêm 6 test settings/health; cả 6 PASS bằng `unittest`. Pytest chưa cài và không được chạy. | M02 |
| TD-004 | Lệnh mặc định `python -m compileall -q backend\app backend\main.py` bị **BLOCKED** khi Windows từ chối replace `.pyc` trong `__pycache__` (`WinError 5`). | **MITIGATED tại M02** — compileall toàn bộ module PASS khi chuyển bytecode sang thư mục `.cache` được ignore bằng `-X pycache_prefix`; ACL của cache mặc định không bị thay đổi. | M02 |

## Mốc xử lý

- M02 đã xử lý TD-001, bổ sung automated backend tests cho TD-003 và xác minh workaround compileall cho TD-004. Lệnh mặc định vẫn bị Windows chặn khi replace cache trong source tree.
- M04 xử lý TD-002: giữ trạng thái `unknown` hoặc unavailable khi VMware chưa xác nhận được; không coi VM vắng trong listing là bằng chứng VM đã tắt. Regression test xác minh configured VMware VM ngoài running list vẫn `unknown`.
