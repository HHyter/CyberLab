# Backend — cài đặt trên Windows

Backend là tiến trình FastAPI chạy cục bộ và chỉ bind vào `127.0.0.1`. Cấu hình sẽ từ chối địa chỉ bind từ xa trước khi ứng dụng khởi động.

## Điều kiện

- Python 3.14.3 đã được kiểm tra trên host hiện tại cùng FastAPI 0.168.1, Pydantic 2.14.4 và Uvicorn 0.57.0.
- Chỉ cài hoặc cập nhật dependency sau khi được duyệt. Repo hiện đã có virtual environment; hướng dẫn này không tự cài package.

## Cấu hình và chạy

Từ thư mục gốc repo, tạo môi trường nếu chưa có:

```powershell
py -3.14 -m venv backend\.venv
```

Chỉ sao chép mẫu nếu chưa có file cấu hình local:

```powershell
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
```

Sau khi dependency installation được duyệt, cài requirements runtime và development:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-dev.txt
```

Mở một cửa sổ PowerShell để chạy API:

```powershell
Push-Location backend
try { .\.venv\Scripts\python.exe -m app.run } finally { Pop-Location }
```

Port mặc định là `8000`. `CYBERLAB_HOST` chỉ nhận `127.0.0.1`; `CYBERLAB_PORT` phải là số nguyên từ 1 đến 65535. Biến môi trường của tiến trình được ưu tiên, tiếp theo là `backend/.env`; `.env` ở thư mục gốc chỉ được giữ làm fallback legacy.

Từ cửa sổ PowerShell khác, kiểm tra health endpoint công khai, tối giản:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

Kết quả mong đợi: `status: ok`. Response không trả host name, mode, paths hoặc secrets. Route legacy `/api/health` cũng trả cùng response tối giản.

## Test và kiểm tra cú pháp

Từ thư mục gốc repo:

```powershell
Push-Location backend
try { .\.venv\Scripts\python.exe -m unittest discover -s tests -v } finally { Pop-Location }
```

Pytest được khai báo là runner development tùy chọn và có thể thu thập cùng các case `unittest` sau khi cài requirements development đã được duyệt. Test không khởi tạo database local thật và không thao tác VM.

```powershell
$cache = Join-Path (Get-Location) '.cache\python-bytecode'
New-Item -ItemType Directory -Force -Path $cache | Out-Null
backend\.venv\Scripts\python.exe -X "pycache_prefix=$cache" -m compileall -q backend\app backend\tests backend\main.py
```

Giữ cấu hình local trong `backend/.env`. Không đặt credential trong biến frontend hoặc sample được chia sẻ.
