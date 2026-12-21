# Đồng bộ môi trường vận hành CyberLab M07–M14 — 2026-12-21

> **Snapshot lịch sử:** Báo cáo này mô tả trạng thái source/RC r14 tại thời điểm kiểm tra. Nó đã được supersede bởi [MVP gap register](MVP-GAP-REGISTER.md) và [live integration results](LIVE-INTEGRATION-RESULTS.md): cập nhật cuối 2026-12-20 21:51 UTC ghi local head `20261221_03`, production `20261219_02`, 91 working-tree paths và runtime OpenAPI chưa đồng bộ với source.

## Kết luận

Phần mềm M07–M14 trong working tree đã đồng bộ với source của release candidate r14; database `cyberlab` đã ở Alembic head và schema khớp metadata hiện tại. Production backend/frontend đã được khởi động lại trên loopback và liveness/API boundary checks đều đạt. **Không chạy migration production** vì không có migration nào còn thiếu.

Wazuh chưa được cài đặt. M07 live deployment vẫn **BLOCKED** bởi thiếu headroom RAM và guest Ubuntu đang tắt; chưa xác minh được OS, disk trống, route, listeners, SSH host key hoặc quyền đăng nhập. Không có alert thật nào được tạo trong lượt này.

## Bằng chứng đồng bộ

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Git source baseline | PASS | Branch `feature/m07-wazuh`, HEAD `2b0de0152915dfd28a9f9b8ce2286cf71a2812d9`. Source files trong working tree khớp r14; 11 khác biệt so với archive chỉ thuộc tài liệu tiến độ/UAT. Không stage, commit hoặc push. |
| Release candidate r14 | PASS | `logs/releases/cyberlab-m11-m14-rc-20261219-r14.zip`; SHA-256 `4f8655955c3cf9b2cfa0ed870adebd1807f088dca92b7bd7682baeaefd79259d` khớp sidecar; 386/386 manifest entries khớp. |
| Alembic graph | PASS | Một head: `20261219_02`. `alembic current` trả `20261219_02 (head)`; `alembic check` trả `No new upgrade operations detected.` |
| Database target và schema | PASS | `DATABASE_URL` và `MIGRATION_DATABASE_URL` đều được xác nhận là loopback PostgreSQL `cyberlab:5432`; server 18.7. 31 ORM tables hiện có đầy đủ trong `public`, cộng `alembic_version`; không có bảng thiếu hoặc thừa. |
| Database privilege boundary | PASS | Runtime role `cyberlab_app`, migration role `cyberlab_migrator`; khác nhau và đều non-superuser, không `CREATEDB`, `CREATEROLE`, replication hoặc `BYPASSRLS`. PostgreSQL bind `127.0.0.1,::1`. |
| Dữ liệu production | PASS | Chỉ đọc: 3 users, 28 audit rows, 0 assets, 0 security agents, 0 security alerts, 0 incidents, 0 notifications, 0 simulation sessions; 2 VM jobs (1 succeeded, 1 uncertain). Không copy fixture từ `cyberlab_test`. |
| Backend/frontend runtime | PASS | `scripts/start.ps1` khởi động production UI `127.0.0.1:5173` và API `127.0.0.1:8000`. UI, Swagger, OpenAPI và Health HTTP 200; protected Users API không session trả 401. Listener chỉ bind `127.0.0.1`. |
| UAT runtime | PASS, cô lập | UAT UI/API `127.0.0.1:5174/8011` tiếp tục trả HTTP 200, theo `logs/uat/start.ps1` dùng riêng `cyberlab_test` và schema UAT. Không dùng UAT làm dữ liệu production. |
| Python runtime dependency | PASS sau sửa | Venv ban đầu có Paramiko 4.0.0 dù source yêu cầu `>=5.0,<6.0`. Đã cài đúng Paramiko 5.1.0 trong `backend/.venv`; `pip check` sạch; `tests/test_wazuh_parser.py`: 28 passed. |
| Frontend dependency | PASS | Node 24.14.0, npm 11.9.0; `npm ls --prefix frontend --depth=0` sạch. Vite/React/TypeScript versions cục bộ khớp lockfile. |

Các truy vấn PostgreSQL trong báo cáo này dùng `BEGIN READ ONLY`; `alembic check/current` không chạy revision. Vì `cyberlab` đã ở head nên không cần tạo backup hoặc migration mới. Không cần phương án rollback cho một thao tác không được thực hiện.

## Trạng thái Wazuh và SSH

- Windows OpenSSH client 9.5p2 (`ssh.exe`, `ssh-keygen.exe`, `ssh-keyscan.exe`) đã có. Windows không cần chạy `sshd` để làm SSH client; dịch vụ `ssh-agent` không được phát hiện.
- Không có Windows Wazuh service hoặc listener 1514/1515/1516/1517/55000. Wazuh API/SSH Collector settings trong `backend/.env` hiện chưa cấu hình.
- VMware báo 0 VM đang chạy. Guest ứng viên `Ubuntu 64-bit` trước đó được ghi nhận cấu hình 4 GiB RAM/2 vCPU; guest facts thực tế chưa được xác minh trong lượt này.
- Host có 3.74 GiB RAM trống ở lần đo mới nhất; ba mẫu CPU gần nhất là 8.8–14.6%. Chưa boot guest 4 GiB vì sẽ làm host xuống dưới biên dự phòng 2 GiB. Cần ít nhất khoảng 6 GiB RAM trống để thực hiện lượt boot/đọc chỉ số guest đã được cho phép trước đó.
- Không tạo SSH key, không tin host key tự động, không thay đổi firewall/network và không đăng nhập guest.

### Kế hoạch SSH an toàn sau khi đạt điều kiện tài nguyên

1. Đăng nhập Ubuntu qua VMware console để đọc OS/release, kiến trúc, RAM/disk, interfaces, routes, listeners và xác minh không có bridge ngoài phạm vi. Chỉ đọc trước, không cài hoặc sửa mạng.
2. Nếu guest có `sshd`, kiểm tra listener và fingerprint host key. So fingerprint lấy trực tiếp trên guest console với `ssh-keyscan` từ Windows trước khi ghi một entry vào file `known_hosts` chuyên dụng; không dùng `StrictHostKeyChecking=no` hoặc TOFU.
3. Tạo SSH key riêng ngoài repository trong profile người dùng Windows, đặt NTFS ACL chỉ cho tài khoản chạy CyberLab và SYSTEM; không lưu private key/passphrase trong Git. Nếu cần encrypted key, trước khi dùng phải bổ sung và kiểm thử hỗ trợ passphrase trong collector; adapter hiện tại chỉ nhận `key_filename`.
4. Tạo tài khoản SFTP không có shell/sudo và quyền chỉ đọc cho nguồn alert cần thiết; tạo Wazuh API user chỉ có quyền đọc agent/manager status. Giới hạn SSH/API vào địa chỉ host-only cần dùng và giới hạn firewall theo host Windows, không thay đổi topology VM.

## Wazuh compatibility và điều kiện cài đặt

Đề xuất giữ Wazuh **4.14.11** cho Manager/API/Agent để khớp collector hiện chỉ hỗ trợ version line 4.14. Official 4.14 docs hướng dẫn pin package `wazuh-manager=4.14.11-1`; tài liệu 4.14 Quickstart công bố 8 GiB RAM, 4 vCPU và 50 GB cho gói central components all-in-one 1–25 agents. Tài liệu không công bố ngưỡng riêng cho Manager-only. Do đó 4 GiB/2 vCPU của guest chưa đủ cơ sở để khẳng định hỗ trợ hoặc ổn định.

Wazuh 5.0 hiện có tài liệu Manager minimum 8 GiB/4 cores và Ubuntu được khuyến nghị là 24.04/26.04; collector hiện không hỗ trợ API contract 5.x. Không chọn 5.x cho deployment hiện tại nếu chưa có source adapter và kiểm thử hợp đồng mới.

Nguồn chính thức: [Wazuh 4.14 Quickstart](https://documentation.wazuh.com/4.14/quickstart.html), [Wazuh 4.14 server install](https://documentation.wazuh.com/4.14/installation-guide/wazuh-server/step-by-step.html), [Wazuh 4.14 agent requirements](https://documentation.wazuh.com/4.14/user-manual/agent/agent-enrollment/requirements.html), [Wazuh 4.x release notes](https://documentation.wazuh.com/current/release-notes/index-4x.html), [Wazuh 5.0 Manager requirements](https://documentation.wazuh.com/current/installation-guide/wazuh-manager/index.html).

## Phân loại

- **PASS:** source/RC integrity, DB revision/schema/roles, no migration needed, dependency alignment, production app liveness, UAT/test DB separation.
- **BLOCKED:** Manager/Agent install, guest SSH identity/connection, Collector live configuration, genuine benign alert-to-CyberLab end-to-end. Prerequisites: host free RAM, guest console/root-or-sudo access, supported Ubuntu facts and confirmed host-only path.
- **NOT RUN:** no Wazuh package install, agent enrollment, collector write, alert ingestion or guest power change was attempted. This is intentional due the resource and identity gate, not missing test effort.
- **Owner acceptance:** M07–M14 remain unaccepted; M03–M06 remain accepted. No Git publication or milestone status change.
