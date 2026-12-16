# Vận hành cục bộ

MVP hiện có hướng dẫn setup và môi trường riêng tại [backend/README.md](../backend/README.md) và [frontend/README.md](../frontend/README.md). M02 không gồm migration database, bootstrap authentication, triển khai Wazuh hoặc cấu hình hypervisor thật.

## Phát triển trên Windows

1. Nếu chưa có, tạo backend virtual environment bằng `py -3.14 -m venv backend\.venv`. Python 3.14.3 và phiên bản FastAPI/Pydantic/Uvicorn đang cài đã được kiểm tra trên host hiện tại.
2. Chỉ copy `backend/.env.example` sang `backend/.env` khi file local chưa tồn tại. Biến của tiến trình được ưu tiên hơn backend `.env`; `.env` ở repo root còn được giữ làm fallback tương thích.
3. Chỉ cài package backend/frontend sau khi được duyệt. `scripts/setup.ps1` cài dependency nếu operator chạy script; ứng dụng không tự chạy cài đặt.
4. Khởi chạy backend và frontend riêng. Lệnh backend là `python -m app.run` từ thư mục `backend`; Vite chạy `npm run dev -- --host 127.0.0.1` từ `frontend`.
5. Vite bind `127.0.0.1:5173` và chỉ proxy `/api`, `/api/v1` tới `http://127.0.0.1:8000`. Backend khóa `CYBERLAB_HOST` ở `127.0.0.1`; host hoặc port sai bị từ chối trước khi server khởi chạy.
6. Kiểm tra liveness route tại `http://127.0.0.1:8000/api/v1/health`. Response chỉ có `{"status":"ok"}`, không lộ host, mode, paths hay secrets. Path legacy `/api/health` trả cùng response tối giản.

Chạy backend tests bằng `python -m unittest discover -s tests -v` từ thư mục `backend`. Cùng các `unittest` case có thể được pytest thu thập sau khi cài development requirements. Kiểm tra cú pháp bytecode dùng cache nằm trong `.cache` đã ignore:

```powershell
$cache = Join-Path (Get-Location) '.cache\python-bytecode'
New-Item -ItemType Directory -Force -Path $cache | Out-Null
backend\.venv\Scripts\python.exe -X "pycache_prefix=$cache" -m compileall -q backend\app backend\main.py
```

## Nghiên cứu tương thích Wazuh (2026-12-17)

Rà soát chỉ đọc [yêu cầu Wazuh Manager chính thức](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html) và [yêu cầu quickstart chính thức](https://documentation.wazuh.com/current/quickstart.html) cho thấy tài liệu Wazuh 5.0.0 hiện liệt kê Ubuntu 24.04 và 26.04 cho Manager. Tài liệu đưa mức tối thiểu Manager là RAM 8 GB, 4 CPU cores và 20 GB disk; quickstart all-in-one yêu cầu RAM 8 GB, 4 vCPU và 120 GB storage cho 1–25 agents. Đây không phải hướng dẫn cài cho CyberLab.

Tài liệu Manager hiện tại cũng nói Manager cần indexer credentials/certificates và kết nối Wazuh Indexer. Điều này mâu thuẫn với quyết định MVP chỉ triển khai Manager, không có Indexer. Guest Ubuntu và dung lượng trống chưa được xác minh bên trong guest; inventory/config local không chứng minh trạng thái guest. Ghi nhận mâu thuẫn về tương thích và tài nguyên để người dùng quyết định trước M07. Nghiên cứu này không cài package và không thay đổi VM hoặc mạng.

## An toàn và inventory cục bộ

Giữ `.env`, database, VM inventory, VMX paths, UUID và báo cáo host-specific ở local. `infrastructure/assessment.md` được ignore vì chứa inventory host/VM; progress chia sẻ chỉ ghi giới hạn xác minh và quyết định còn mở. Không mở backend ra guest network, không bridge máy dễ tổn thương ra mạng vật lý và không đổi VM/mạng/firewall nếu chưa được duyệt.
