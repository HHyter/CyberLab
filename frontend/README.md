# Frontend — cài đặt trên Windows

Frontend MVP hiện dùng React, JavaScript và Vite. Việc chuyển sang TypeScript và cây feature đích để ở milestone đã được duyệt tương ứng.

## Điều kiện và dependency

Node.js 24.14.0 và npm 11.9.0 có sẵn trên host hiện tại. `frontend/node_modules` đã tồn tại. Bộ test API client dùng Node built-in test runner, không cần cài thêm package.

Sau khi dependency installation được duyệt, chạy từ thư mục gốc repo:

```powershell
npm.cmd ci --prefix frontend
```

`frontend/.env.example` ghi rõ ranh giới cấu hình; frontend hiện không cần biến môi trường hay secret. API request dùng path cùng origin `/api`. Vite proxy chỉ chuyển tiếp `/api` và `/api/v1` tới `http://127.0.0.1:8000`.

## Chạy và build

Khởi chạy cả backend và frontend từ thư mục gốc bằng:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Mặc định Vite bind vào `127.0.0.1:5173`. Build production bundle bằng lệnh:

```powershell
npm.cmd run build --prefix frontend
```

Frontend không chứa credential backend và không proxy tới guest hoặc mạng công cộng.

## Automated test

```powershell
npm.cmd test --prefix frontend
```

Các test bao phủ same-origin cookies, CSRF header, lỗi xác thực và xử lý lỗi mạng của API client. Luồng trang cần backend/PostgreSQL được xác minh riêng bằng PostgreSQL integration suite và browser acceptance.

## Lint và type-check

`npm.cmd run lint --prefix frontend` kiểm tra các trang React/JSX thuộc slice M03, app shell và API client. Frontend hiện là JavaScript/JSX, không có `.ts`/`.tsx`, do đó TypeScript type-check không áp dụng. Python backend M03 có Ruff lint và Mypy type-check theo hướng dẫn trong `backend/README.md`.
