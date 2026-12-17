# Backend — cài đặt trên Windows

Backend là tiến trình FastAPI chạy cục bộ và chỉ bind vào `127.0.0.1`. Cấu hình sẽ từ chối địa chỉ bind từ xa trước khi ứng dụng khởi động. PostgreSQL là database runtime duy nhất; SQLite cũ chỉ được đọc bởi importer.

## Điều kiện

- Python 3.14.3 đã được kiểm tra trên host hiện tại cùng FastAPI 0.168.1, Pydantic 2.14.4 và Uvicorn 0.57.0.
- PostgreSQL 18.7 đã được phát hiện trên Windows Host. Ứng dụng kết nối loopback bằng `cyberlab_app`, không dùng role superuser; `cyberlab_test` là database automated test riêng.
- SQLAlchemy 2.0, Psycopg 3, Alembic và Argon2id được khai báo trong `requirements.txt`.
- Chỉ cài hoặc cập nhật dependency sau khi được duyệt. Repo hiện đã có virtual environment; hướng dẫn này không tự cài package.

## Cấu hình và chạy

Từ thư mục gốc repo, tạo môi trường nếu chưa có:

```powershell
py -3.14 -m venv backend\.venv
```

Sau khi dependency installation được duyệt, cài requirements runtime và development:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-dev.txt
```

Từ thư mục gốc repo, chạy `powershell -ExecutionPolicy Bypass -File .\scripts\provision-local-postgres.ps1`. Mặc định script hỏi mật khẩu role `postgres` trong prompt ẩn; có thể truyền `-AdminUser <role>` cho PostgreSQL superuser khác. Script chỉ tạo database còn thiếu, từ chối database hiện hữu có owner khác `cyberlab_app`, sinh password ngẫu nhiên cho role ứng dụng và ghi URL vào `backend/.env` bị Git ignore. Script xác minh server PostgreSQL 18.7/cổng 5432/listener loopback và không in hay lưu mật khẩu quản trị.

Áp dụng schema một cách tường minh. Trước hết migrate database test, chạy tests, rồi migrate app database:

```powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.tools.db_migrate --target test
    .\.venv\Scripts\python.exe -m pytest tests -v
    .\.venv\Scripts\python.exe -m app.tools.db_migrate --target app
} finally { Pop-Location }
```

`--target test` chấp nhận đúng database `cyberlab_test`; Alembic kiểm thử trong schema ngẫu nhiên tạm thời rồi xóa schema đó. Integration suite cũng tạo schema riêng và chỉ xóa schema của lượt chạy; dữ liệu/schemas đã tồn tại trong `cyberlab_test` được giữ nguyên. `--target app` chấp nhận đúng `cyberlab`. Migration không tự chạy khi server khởi động. Nếu không có `TEST_DATABASE_URL`, PostgreSQL integration test được báo skip, không được coi là PASS.

Sau khi unit/integration tests pass, có thể kiểm thử importer trên bản sao SQLite bằng PostgreSQL test DB:

```powershell
Push-Location backend
try { .\.venv\Scripts\python.exe -m app.tools.import_legacy_sqlite --source '..\.cache\m03-legacy-copy.sqlite3' --apply } finally { Pop-Location }
```

`--apply` nhận credential chỉ từ `TEST_DATABASE_URL`, từ chối mọi database trừ `cyberlab_test`, và không mở SQLite nguồn theo chế độ ghi. Không thêm `--apply` khi trỏ tới file nguồn thật; không chuyển dữ liệu thử nghiệm sang `cyberlab`.

Sau khi migration app thành công, tạo administrator lần đầu bằng prompt ẩn, không có mật khẩu mặc định. Để thuận tiện kiểm thử local, bootstrap ban đầu chấp nhận 6–256 ký tự (bạn có thể chọn 6–12); tạo user và đổi mật khẩu qua API vẫn yêu cầu tối thiểu 12 ký tự:

```powershell
Push-Location backend
try { .\.venv\Scripts\python.exe -m app.bootstrap_admin } finally { Pop-Location }
```

Sau migration app và bootstrap Admin, khởi động API cùng frontend từ thư mục gốc repo:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Launcher bind cả hai server vào loopback, lưu PID/log trong `logs/` bị ignore và in URL frontend, Swagger, health. Dừng bằng `powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1`. Port backend mặc định là `8000`. `CYBERLAB_HOST` chỉ nhận `127.0.0.1`; `CYBERLAB_PORT` phải là số nguyên từ 1 đến 65535. Biến môi trường của tiến trình được ưu tiên, tiếp theo là `backend/.env`; `.env` ở thư mục gốc chỉ được giữ làm fallback legacy.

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

Chạy toàn bộ automated test bằng pytest. PostgreSQL integration suite chỉ chạy với `TEST_DATABASE_URL` trỏ chính xác tới `cyberlab_test`; tests auth/CRUD không dùng SQLite. Fixture chạy trong schema tạm và không truncate dữ liệu có sẵn. Nếu DB test chưa cấu hình, integration suite hiển thị skip/BLOCKED và không được tính đạt.

```powershell
Push-Location backend
try {
    $cache = Join-Path (Get-Location) '..\.cache\python-bytecode'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    .\.venv\Scripts\python.exe -X "pycache_prefix=$cache" -m compileall -q app tests main.py
} finally { Pop-Location }
```

Frontend dev server mặc định chạy tại `http://127.0.0.1:5173`; backend là `http://127.0.0.1:8000`. Sau khi tạo first admin, đăng nhập và kiểm tra Overview, Users, Roles & permissions, My profile, Audit logs. VM lifecycle controls chưa thuộc M03 và không mô phỏng trạng thái.

Từ thư mục `backend`, chạy lint/type-check trên code M03:

```powershell
.\.venv\Scripts\ruff.exe check app\api\v1 app\core\config.py app\core\rate_limit.py app\core\security.py app\database app\models app\repositories app\schemas\auth.py app\services\auth.py app\services\users.py app\tools migrations tests\test_m03_postgres_integration.py tests\test_m03_security.py
.\.venv\Scripts\mypy.exe
```

`npm run lint` trong `frontend` kiểm tra JavaScript/JSX của slice M03. TypeScript type-check không áp dụng vì frontend chưa có source TypeScript.

Giữ cấu hình local trong `backend/.env`. Không đặt credential trong biến frontend hoặc sample được chia sẻ.
