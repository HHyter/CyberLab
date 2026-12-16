# Frontend — cài đặt trên Windows

Frontend MVP hiện dùng React, JavaScript và Vite. Việc chuyển sang TypeScript và cây feature đích để ở milestone đã được duyệt tương ứng.

## Điều kiện và dependency

Node.js 24.14.0 và npm 11.9.0 có sẵn trên host hiện tại. `frontend/node_modules` đã tồn tại. Không cài hoặc cập nhật package khi chưa được duyệt.

Sau khi dependency installation được duyệt, chạy từ thư mục gốc repo:

```powershell
npm.cmd ci --prefix frontend
```

`frontend/.env.example` ghi rõ ranh giới cấu hình; frontend hiện không cần biến môi trường hay secret. API request dùng path cùng origin `/api`. Vite proxy chỉ chuyển tiếp `/api` và `/api/v1` tới `http://127.0.0.1:8000`.

## Chạy và build

Khởi chạy backend riêng trước, sau đó mở cửa sổ PowerShell thứ hai để chạy frontend:

```powershell
Push-Location frontend
try { npm.cmd run dev -- --host 127.0.0.1 } finally { Pop-Location }
```

Mặc định Vite bind vào `127.0.0.1:5173`. Build production bundle bằng lệnh:

```powershell
npm.cmd run build --prefix frontend
```

Frontend không chứa credential backend và không proxy tới guest hoặc mạng công cộng.
