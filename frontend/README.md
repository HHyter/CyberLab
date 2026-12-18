# Frontend — cài đặt trên Windows

Frontend hiện dùng React, JavaScript/JSX, Vite và cấu trúc feature-based. TypeScript compiler kiểm tra JavaScript bằng `allowJs`, `checkJs` và `strict`; source chưa được chuyển sang `.ts`/`.tsx`.

## Điều kiện và dependency

Cần Node.js và npm. Xác minh bằng `node --version` và `npm --version`. Cài đúng phiên bản trong lockfile từ thư mục gốc:

```powershell
npm.cmd ci --prefix frontend
```

Nếu Windows trả `EPERM` khi xóa file cache dưới `frontend\node_modules\.vite`, dừng mọi Vite dev server còn chạy rồi thử lại trong PowerShell thông thường ngoài tiến trình Codex bị giới hạn. Nếu lỗi vẫn còn sau khi đã dừng Vite, chạy lại cài đặt lockfile từ PowerShell trên host; tiến trình Codex có thể không được phép xóa file cache đã sinh. Cache Vite nằm trong `node_modules` bị Git ignore; không xóa source, cấu hình hoặc lockfile để khắc phục.

`frontend/.env.example` ghi rõ ranh giới cấu hình; frontend không chứa database credential hay secret. API request dùng path cùng origin `/api`; Vite proxy chỉ chuyển tiếp `/api` và `/api/v1` tới loopback `http://127.0.0.1:8000`.

## Chạy và build

Khởi chạy cả backend và frontend từ thư mục gốc bằng launcher có kiểm tra database role và readiness:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Launcher bind vào `127.0.0.1` và chỉ báo URL sau khi API health cùng frontend root trả thành công. Dừng bằng `scripts\stop.ps1`. Build production bundle bằng:

```powershell
npm.cmd run build --prefix frontend
```

Frontend không proxy tới guest hoặc mạng công cộng.

## Automated test, lint và type-check

Chạy từ thư mục gốc:

```powershell
npm.cmd test --prefix frontend
npm.cmd run lint --prefix frontend
npm.cmd run typecheck --prefix frontend
npm.cmd run build --prefix frontend
```

Node built-in test runner kiểm tra same-origin cookies, CSRF, lỗi API, timeout/cancellation, confirmation, duplicate submissions, polling cleanup, route behavior và Vite proxy. `eslint src` lint toàn bộ React/JSX source. `tsc --noEmit` kiểm tra toàn bộ production JavaScript/JSX, declarations và Vite config với `allowJs`, `checkJs`, `strict`; test files chạy qua Node test runner. Luồng cần backend/PostgreSQL được kiểm tra thêm bằng PostgreSQL integration suite và browser acceptance trên database thật đã phê duyệt.
