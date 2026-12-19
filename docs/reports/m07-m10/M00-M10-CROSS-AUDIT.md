# Rà soát chéo Milestone M00–M10

**Thời điểm:** 2026-12-19 (bổ sung tiếp nối; các chi tiết cũ giữ nguyên như lịch sử)

**Nhánh kiểm tra:** `feature/m07-wazuh`

**Phạm vi:** đối chiếu TASKS/PROGRESS/CHANGELOG, báo cáo nghiệm thu, nợ kỹ thuật, test evidence và host/app state đã kiểm tra trong lượt này. M03–M06 được giữ nguyên trạng thái owner-accepted; không bắt đầu M11.

## Kết quả theo milestone

| Milestone | Trạng thái giữ lại | Rà soát và kết quả | Việc còn lại |
|---|---|---|---|
| M00 | Hoàn tất/nghiệm thu | Tài liệu, lịch sử và debt register được đối chiếu. Các lỗi M00 từng ghi NOT RUN đã có kiểm tra regression mới hơn ở các milestone sau; không ghi đè lịch sử ban đầu. | Không còn việc triển khai M00. |
| M01 | Khảo sát hạ tầng hoàn tất; guest/network acceptance còn BLOCKED | Inventory host-side và VM config được phân biệt với dữ liệu bên trong guest. Một lần đọc-only đã duyệt khởi động VMware Ubuntu 64-bit; guest tới GNOME login, Tools chạy, có DHCP lease, VMX khai báo NAT + VMnet1, không thấy bridged NIC; sau đó soft-stop thành công. | Guest OS version, RAM/disk khả dụng, route, listeners và egress chưa lấy được vì không có guest login. Topology Metasploitable2 còn xung đột giữa tài liệu. NAT không chứng minh isolation. Cần đăng nhập cục bộ, chạy lệnh chỉ đọc trong `M07-PROVISIONING-GATE.md`, và owner chốt topology trước khi dùng lab. |
| M02 | Bootstrap hoàn tất; clean-room gap được đóng bổ sung | Python 3.14.3 venv tạm cài thành công `requirements-dev.txt`; `pip check`, Ruff, Mypy 56 files, compileall với cache ngoài repo và toàn bộ pytest PASS. Frontend copy cô lập cài từ lockfile bằng `npm ci`, typecheck/lint/tests/build PASS. | Các dòng NOT RUN trong báo cáo M02 phản ánh đúng thời điểm đó; bằng chứng mới không thay đổi lịch sử M02. Không cần cài phần mềm hệ thống. |
| M03 | **ACCEPTED** bởi owner | Giữ nguyên baseline đã duyệt. Full regression hiện hành dùng test database riêng và không migrate/ghi `cyberlab`. | Historical final browser retry từng BLOCKED sau hardening không mở lại nghiệm thu. |
| M04 | **ACCEPTED** bởi owner | VMware/VirtualBox adapter, API/RBAC/audit và regression fake-provider đã được nghiệm thu. VirtualBox read-only checks thấy VBoxSDS/VBoxSVC hoạt động và không thấy lại mã RPC cũ. Một lần VBoxManage GUI start Kali thành công; ACPI shutdown không được guest xử lý, nên VM được lưu trạng thái thay vì hard-off. Ubuntu cũng được start/soft-stop một lần cho guest-read-only inspection. | CyberLab Start button/API không được gọi vì sẽ tạo job/audit trên production DB; real UI lifecycle acceptance vẫn NOT RUN. Kali hiện ở trạng thái saved (không chạy) và sẽ resume ở lần mở tiếp theo. |
| M05 | **ACCEPTED** bởi owner | Migration M05 đã được owner duyệt, áp dụng và row counts/grants xác minh trước đó. Lượt này không thay đổi database. | Real SQLite legacy import vẫn NOT RUN; không có phê duyệt import vào dữ liệu thật. |
| M06 | **ACCEPTED** bởi owner | Current frontend regression: clean `npm ci`, 38 tests, strict JS/JSX typecheck, ESLint và production build PASS. | Spoken screen-reader output NOT RUN vì công cụ không cung cấp audio input. Real-data import không chạy. Các mục này không làm mất nghiệm thu M06. |
| M07 | Software VERIFIED; live BLOCKED; owner PENDING | Adapter/config/API tests PASS. Wazuh Manager chưa cài. Ubuntu guest chỉ tới login và chưa có sizing/resource/network evidence. Kali startup smoke kết thúc bằng saved state; hiện không VM nào chạy. | Guest login and OS/network facts are missing; no safe unattended method can infer them. |
| M08 | Software VERIFIED/IMPLEMENTED; live BLOCKED; owner PENDING | Agent/asset/API/RBAC software được kiểm tra bằng PostgreSQL test schema và fake source. | Chưa enroll agent hoặc tạo alert thật; topology/isolation, package/service và benign test path cần được xác minh/duyệt. |
| M09 | Software VERIFIED; live BLOCKED; owner PENDING | Reader/parser/collector/cursor/dedup tests dùng fake source và `cyberlab_test`; M09-010 frontend evidence is verified. Production schema exists at `20261218_03`; no alert was fabricated. | Chưa có source thật, CA/SSH host key, read-only reader credential/path hoặc live ingestion. |
| M10 | Software VERIFIED/IMPLEMENTED; live BLOCKED; owner PENDING | Incident/policy/history/RBAC integration được kiểm tra trong schema tạm; M10-003 CRUD/RBAC/persistence assertions pass and is now VERIFIED. Production incident/policy tables exist but are empty. | Chưa có genuine alert hoặc authenticated owner UAT; migration approval is complete. |
| M11 | Chưa bắt đầu | Không tạo implementation hoặc migration thuộc M11. | Chỉ xem xét sau khi owner nghiệm thu M07–M10. |

## Kiểm tra và khôi phục thực hiện trong lượt này

| ID | Kiểm tra / hành động | Kết quả |
|---|---|---|
| CA-01 | Cài backend dependencies vào Python 3.14.3 venv dùng một lần ngoài repo; chạy `pip check` | PASS; không sửa venv dự án hoặc requirements. |
| CA-02 | Ruff `app tests migrations`; Mypy; compileall dùng bytecode cache ngoài repo | PASS; Mypy không có issue trong 56 source files. |
| CA-03 | Full backend pytest, với URL được nạp trong process từ env file ignored; test guards xác nhận đúng `cyberlab_test`, loopback và runtime/migration role khác nhau | PASS: 144 tests + 13 subtests, 0 failed/skipped, 1 deprecation warning, 35.73 giây. |
| CA-04 | Frontend clean install và check từ copy cô lập | PASS theo TV-33–TV-35: `npm ci`, strict typecheck, lint, 38 tests, build 1,612 modules. Không thay lockfile hoặc `node_modules` hiện hành. |
| CA-05 | Ubuntu guest inspection đã được duyệt | PASS cho start/soft-stop; guest shell facts BLOCKED. Running VM list sau cleanup bằng 0. Không đổi VM config, mạng, package, service, DB hoặc dữ liệu. |
| CA-06 | VirtualBox startup diagnostic and cleanup | Host VBoxManage startvm exit 0. ACPI power button did not stop Kali after about 60 seconds; VBoxManage savestate exit 0 and released the host resources without hard-off. Final VMState=saved, running list 0. Saved state is preserved and resumes next start. |
| CA-07 | Host/app state after VM cleanup | PASS: 6.94 GiB RAM free after savestate; VMware and VirtualBox running lists 0; API/UI ports 8000/5173 closed; VBoxSDS still Running. PostgreSQL unchanged; no Wazuh service installed. |
| CA-08 | Git/diff boundary | Mọi thay đổi hiện còn local, unstaged/uncommitted. Không commit/push vì M07–M10 owner publish approval còn PENDING; không merge/force-push. |
| CA-09 | Final read-only host confirmation | 7.22 GiB RAM free; VMware and VirtualBox running lists 0; Kali remains saved; PostgreSQL/VBoxSDS Running; Wazuh absent; app ports closed. No state changed by this final query. |
| CA-10 | Current provider and service read-only recheck; ticket evidence alignment | VBoxManage 7.2.20r175154 version, showvminfo and inventories exit 0; Kali remains saved; VMware and VirtualBox running lists 0; 7.18 GiB free; PostgreSQL loopback-only and Running; app ports closed; Wazuh absent. VBoxSDS transitioned from observed Stopped to Running (Manual) during the sequence; no explicit service control or VM power command. Reconciled M09-010 and M10-003 headers to VERIFIED using their passing recorded tests. |

## Việc còn BLOCKED hoặc NOT RUN

| Phân loại | Lý do chính xác | Thủ tục tiếp tục |
|---|---|---|
| BLOCKED — guest facts/isolation | Console dừng ở GNOME login; Codex không có credential guest. Host-side NAT/VMnet1 không cho biết guest routes/listeners và NAT có thể cho egress. | Owner đăng nhập local vào guest; chạy `cat /etc/os-release`, `uname -m`, `free -h`, `df -h`, `ip -brief address`, `ip route`, `ss -lntup`; chia sẻ output đã lọc thông tin nhạy cảm. Không gửi credential. |
| BLOCKED — topology | Tài liệu còn hai topology khác nhau cho Metasploitable2; không có quyền chọn một thay cho owner. | Owner xác nhận intended topology; sau đó kiểm tra route/bridge/egress ở guest trước khi agent enrollment. |
| BLOCKED — Wazuh/agent/live alert | Manager/agent chưa có; OS/support/capacity và exact signed artifact chưa xác minh. | Sau guest checks, đánh giá footprint/support và package signature; nhận approval riêng cho service/package/network/agent/event; mới cài và xác minh Manager/API, rồi tạo một benign real FIM event theo scope duyệt. |
| BLOCKED — production database/live workflow | `cyberlab` chưa có M07–M10 tables; không có approval hiện hành cho migration/write/live incident. | Review exact DDL/grants, verified backup/restore and data-write plan; nhận approval; migrate bằng migration role; verify rows/grants; sau đó owner thực hiện real alert-to-incident UAT. |
| NOT RUN — Narrator speech | Audio capture/tool không hỗ trợ audio input; tree/keyboard checks không chứng minh spoken names. | Owner hoặc audio-capable session xác minh focus/name/role/state trên login và authenticated pages. |
| NOT RUN — M04 real lifecycle / M05 real SQLite import | M04–M06 đã được nghiệm thu; thao tác thật vẫn có approval/data-preservation boundary riêng. | Không cần để giữ acceptance hiện tại. Chỉ chạy sau approval nêu đúng VM/action hoặc exact import target and rollback. |
| BLOCKED — M07–M10 Git publish | Owner-approval record còn PENDING cho exact reviewed diff/file set và push. | Review final diff/secret scan/file list rồi duyệt chính xác stage/commit/push. Không merge main, force-push hay rewrite history. |

## Tổng kết

Không phát hiện lỗi regression M00–M06 cần sửa trong source; current clean backend/frontend suites pass. M02 setup/tooling gap đã được khép bằng kiểm tra cô lập. M01 guest/topology facts và M07–M10 live deployment/data/UAT/publish vẫn cần prerequisite của owner; không thể thay bằng fixture hoặc dữ liệu suy diễn. Không có migration lên `cyberlab`, dữ liệu thật không bị thay đổi, hiện không VM nào đang chạy; Kali VirtualBox đang ở trạng thái `saved` và sẽ resume ở lần mở tiếp theo. M11 chưa bắt đầu.
