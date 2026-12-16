# Changelog

Project changes are recorded by milestone. Entries describe committed or locally prepared work only; they do not imply a milestone has been accepted.

## Unreleased

### Milestone 02 — Project Bootstrap

- Tách hướng dẫn setup Windows và environment samples backend/frontend; thêm settings validation, runner backend và kiểm tra cấu hình trước khi listen.
- Thêm health route tối giản `/api/v1/health`, giới hạn backend/Vite ở loopback, cố định Vite proxy vào backend local.
- Sửa thiếu import `useState` trong trang alerts; thêm automated tests cho settings và health.
- Ghi nhận compileall mặc định bị Windows chặn và workaround bytecode cache đã kiểm chứng; thêm kết quả nghiên cứu tương thích Wazuh chính thức.
- Không cài dependency, sửa schema/database hoặc thay đổi VM/mạng/firewall.

### Milestone 01 — Infrastructure

- Rà soát báo cáo hạ tầng chỉ đọc hiện có và ghi giới hạn xác minh cùng xung đột topology chưa giải quyết vào tiến độ.
- Thêm ignore rule cho inventory host/VM chi tiết để dữ liệu local không bị stage mặc định.
- Không thay đổi VM, mạng, firewall hoặc cấu hình guest.

### Milestone 00 — Architecture Standardization

- Added the canonical v2.0 project tree and layer responsibilities.
- Synchronized agent instructions, prompts, README, system architecture, UI architecture, roadmap, and legacy integration/network references.
- Added Git ignore, line-ending, editor, branch, review, and Conventional Commit guidance.
- Added automatic per-milestone identity, authentication, staged-file review, commit, and feature-branch push steps; merges to `main` still require user acceptance.
- Sanitized host-specific executable/VM paths from shared samples and ignored local hypervisor configuration, disks, and VM state files.
- Normalized Markdown metadata and trailing blank lines in the existing JSX snapshot so `git diff --cached --check` passes; no runtime behavior changed.
- Published M00 on `feature/m00-architecture` as commit `5a58d48`, preserving the `origin/main` parent and leaving M01 assessment local.
- Added `docs/development/technical-debt.md` with TD-001–TD-004, verification states, and follow-up milestones M02/M04.
- Preserved the existing product requirements, API contract, database schema, and observed infrastructure values.
- No application behavior, dependency, database schema, VM, or network configuration was changed.
