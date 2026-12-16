# Tiến độ CyberLab Manager

## Trạng thái hiện tại

- **Milestone hiện tại:** Hoàn tất phần tài liệu M00; đang hoàn thiện GitHub publication theo yêu cầu mới.
- **Trạng thái triển khai:** Nội dung M00 đã được người dùng nghiệm thu ngày 2026-12-17. Nhánh đã dựa trên `origin/main`; 67 file M00 đã stage và rà soát. Commit/push đang chờ bước cuối.
- **Branch:** feature/m00-architecture. **Remote:** origin = https://github.com/HHyter/CyberLab.git.
- **Commit/push:** chưa thực hiện; 67 file M00 đã stage, `infrastructure/assessment.md` vẫn untracked và không nằm trong index. Không force-push/merge.
- **M01:** đã được người dùng phê duyệt; khảo sát được tạm dừng để xử lý Git M00. Báo cáo M01 hiện là file cục bộ và không thuộc thay đổi M00.
- **Source ứng dụng:** source MVP hiện có được giữ nguyên hành vi và đưa vào snapshot baseline; chỉ bỏ dòng trống dư ở cuối 8 file JSX để `git diff --check` đạt. Rà soát ghi nhận `AlertsPage.jsx` đang thiếu import `useState` và VMware list có thể suy diễn VM vắng mặt là đã tắt; không sửa các vấn đề ngoài phạm vi M00.
- **Hạ tầng:** không cài dependency/phần mềm; không thao tác VM, mạng, firewall hoặc Wazuh.

## M00 đã thực hiện

- Tạo docs/architecture/project-structure.md làm nguồn chuẩn cho cây repo, layer responsibilities, dependency direction, domain mapping và naming.
- Đồng bộ AGENTS.md, PROMPT.md, README.md, TASKS.md, PROGRESS.md, CHANGELOG.md và các architecture/UI/roadmap/legacy integration references.
- Chuẩn hóa Backend Layered Architecture, Frontend Hybrid Feature-based Architecture, modular monolith, Repository/Service/Adapter patterns và internal events.
- Giữ nguyên business requirements trong docs/01-product.md, API contract trong docs/04-api.md, database schema trong docs/03-database.md và các giá trị hạ tầng đã ghi nhận.
- Cập nhật .gitignore, .gitattributes và .editorconfig; cấu hình local branch và origin.
- Không tạo cây source đích, không đổi API/schema, không cài package; 67 file M00 đã stage và rà soát, báo cáo M01 giữ local. Commit/push chưa thực hiện.

## Kết quả kiểm tra thực tế

- **PASS — Markdown consistency:** audit ban đầu kiểm tra 20 Markdown files; lần rà soát sau thay đổi kiểm tra 21 files, 77 tham chiếu tới 13 file docs/infrastructure, không có đường dẫn hỏng hoặc code fence mất cặp.
- **PASS — Frontend build qua thư mục output mới:** `npm run build -- --configLoader runner --outDir .build-verification --emptyOutDir=false`; Vite 6.4.6, 1,587 modules, built in 3.81s. Thư mục output tạm đã được xóa.
- **FAIL — Lệnh build mặc định trong sandbox:** npm run build dừng với EPERM khi Node ghi file tạm trong frontend/node_modules/.vite-temp. Build với runner và output directory mới đạt như trên.
- **NOT RUN — Backend tests:** repository hiện chưa có backend test suite; kiểm thử M02 tạm đã bị xóa khi đổi phạm vi.
- **PASS — Backend syntax:** Python AST parsed 22 file bằng `python -` trong bộ nhớ, không ghi bytecode. `python -m compileall` không hoàn tất do Windows từ chối ghi `.pyc` trong `__pycache__`.
- **NOT RUN — Lint/type check ứng dụng:** frontend MVP hiện là JavaScript; package scripts chỉ có dev/build/preview, không có lint hoặc typecheck. markdownlint-cli2, TypeScript compiler và ESLint không được cài; không cài tool trong M00.
- **Không có kiểm thử VM, mạng hoặc tấn công.**

## Git và GitHub

- Git 2.52.0.windows.1 và GitHub CLI 2.106.1 đã được xác minh; `gh auth login --web` hoàn tất, credential được lưu bởi GitHub CLI ngoài repository.
- `origin` đúng. `git ls-remote` và `git show origin/main` xác nhận remote main có một commit `d3ad9c0d0c19147dfcd4dcfc27551387c8fb0a8b`, chỉ chứa README.md. Quyền ghi repository được xác minh; remote chưa bị thay đổi.
- Git identity (`user.name=HHyter`) đã được lưu cục bộ trong `.git/config`; email không ghi vào tài liệu.
- Quyền ghi Git metadata được kiểm tra thành công qua quyền nâng cao. `feature/m00-architecture` hiện trỏ trực tiếp tới `origin/main` tại `d3ad9c0d0c19147dfcd4dcfc27551387c8fb0a8b`; working tree không bị checkout/reset.
- 67 file M00 đã stage; báo cáo M01 vẫn local. `git diff --cached --check` PASS, secret marker scan PASS, file ignored không bị stage. Chưa commit/push/merge.
- Rà soát 67 file M00 không bị ignore (loại báo cáo M01 khỏi commit dự kiến): không thấy private-key marker hoặc prefix token phổ biến. Database `backend/data/cyberlab.sqlite3` và các JSON inventory local đều được `.gitignore` loại trừ.
- Đã loại absolute host paths/VM UUID khỏi `docs/02-architecture.md` và `.env.example`; mẫu executable path/ingest token để trống. `.gitignore` bổ sung VM config, disk và state artifacts.
- Chưa commit/push; staged diff đã qua rà soát. Bước kế tiếp là commit Conventional Commit và push nhánh feature không force; tuyệt đối không merge main.

## Mâu thuẫn còn mở

1. **Metasploitable2:** docs/02-architecture.md ghi 192.168.200.10 trên segment cô lập, còn topology ảnh và infrastructure/network-topology.md ghi 192.168.184.30 trên VMnet1. Cần người dùng quyết định trước M08; không thay đổi mạng/VM trong M00.
2. **Wazuh:** endpoint push hiện có được giữ trong source và ghi rõ là legacy. Kiến trúc đích dùng collector host-initiated/read-only theo docs/02, docs/06 và docs/07; không mở backend ra guest network.
3. **GitHub synchronization:** remote main đã được đọc và giữ nguyên; GitHub CLI đã cài/đăng nhập, Git identity đã lưu cục bộ và 67 file M00 đã stage. Commit/push chưa thực hiện; không force-push hoặc merge main.

## Nhật ký

| Ngày | Milestone | Kết quả | Trở ngại / bước tiếp |
|---|---|---|---|
| 2026-12-17 | M00 — Architecture Standardization / GitHub setup | M00 đã được nghiệm thu; identity và nhánh feature được thiết lập an toàn trên remote main; 67 file M00 đã stage, secret scan/build/AST/diff checks đã ghi nhận. | Commit/push đang chờ bước cuối. Topology Metasploitable2 vẫn cần quyết định; M01 chưa triển khai. |

## Cổng phê duyệt

M00 tài liệu đã được nghiệm thu; GitHub publication còn chờ commit/push nhánh feature. M01 đã được phê duyệt nhưng đang tạm dừng, chưa triển khai hạ tầng và báo cáo M01 không nằm trong staged diff.
