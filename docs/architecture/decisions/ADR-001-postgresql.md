# ADR-001: PostgreSQL là database chính

- **Trạng thái:** Được người dùng phê duyệt
- **Ngày:** 2026-12-17
- **Phạm vi:** M03 và các milestone backend tiếp theo

## Quyết định

CyberLab Manager dùng PostgreSQL làm database chính, SQLAlchemy 2.0 làm ORM, Psycopg 3 làm driver, Alembic quản lý migrations và Pydantic quản lý validation/API schemas. PostgreSQL chạy trực tiếp trên Windows Host, không Docker, không VM bổ sung. App và database chỉ lắng nghe loopback trong môi trường local. Kết nối ứng dụng đọc từ `DATABASE_URL`; role ứng dụng không phải PostgreSQL superuser.

Schema dùng `TIMESTAMPTZ` cho thời gian UTC, `JSONB` cho JSON có truy vấn, `INET`/`CIDR` cho địa chỉ mạng, cùng foreign keys, constraints và indexes native khi phù hợp. Pool ban đầu cho một tiến trình local là 5 kết nối, tối đa thêm 5, timeout 5 giây, recycle sau 30 phút và pre-ping. Runtime role `cyberlab_app` chỉ nhận DML theo bảng; role non-superuser `cyberlab_migrator` riêng sở hữu database/schema và chỉ được dùng cho migrations tường minh qua `MIGRATION_DATABASE_URL`.

SQLite không còn là database runtime. File SQLite legacy được giữ nguyên làm nguồn import read-only. Importer mặc định dry-run, nhận file nguồn rõ ràng và chỉ ghi khi có cờ tường minh. M03 kiểm thử importer trên bản sao SQLite vào database PostgreSQL test riêng. Import vào database chính hoặc sửa/xóa file SQLite gốc không được thực hiện nếu chưa có phê duyệt riêng.

## Bối cảnh và lý do

Đặc tả cũ chọn SQLite, nhưng M03 cần persistence thật cho users, roles, permissions, sessions và audit; các milestone kế tiếp cũng cần transaction và ràng buộc quan hệ. Người dùng quyết định chuyển database chính sang PostgreSQL ngay trong M03 để tránh triển khai auth trên một backend tạm thời rồi chuyển lại lần nữa.

PostgreSQL cung cấp foreign keys, transaction isolation, JSONB, kiểu mạng và indexes phù hợp với schema CyberLab. Hệ thống hiện tại đã có PostgreSQL 18.7 service trên host. Psycopg 3 upstream hỗ trợ Python 3.14 và PostgreSQL 18; SQLAlchemy 2 có dialect Psycopg 3. Tương thích package vẫn phải được xác minh bằng cài đặt và test trong venv của repo.

## Tác động

- Mọi persistence runtime hiện tại phải đi qua SQLAlchemy/PostgreSQL; không để endpoints tiếp tục ghi vào SQLite song song.
- Các route MVP cũ vẫn giữ URL và response shape; M03 ánh xạ các bảng `vms`, `alerts`, `audit_logs` cũ sang các bảng PostgreSQL `legacy_vms`, `legacy_alerts`, `legacy_audit_logs` cho tới khi domain milestone thay thế chúng.
- Auth dùng bảng canonical `users`, `roles`, `permissions`, `role_permissions`, `sessions`, `audit_logs`; sessions lưu hash token, không lưu token rõ. Password lưu Argon2id hash.
- SQLite importer bảo toàn IDs, dữ liệu legacy audit, timestamp và row counts. Có fingerprint nguồn để nhận biết import lặp. Nguồn SQLite được mở read-only; importer không tự chạy lúc startup.
- Database chính và test DB có URL riêng. Test runner kiểm tra tên database `_test` trước thao tác có khả năng xóa/tạo schema.
- `.env`, PostgreSQL dumps, password files, SQLite files và dữ liệu thật không được đưa vào Git.

## Lợi ích

- Test gần với database runtime và kiểm tra được FK, unique constraints, JSONB, timestamps, transaction và concurrency.
- Tránh logic khác nhau giữa SQLite phát triển và PostgreSQL production/local.
- Cung cấp schema native cho alert JSON, IP/network và truy vấn lọc/sắp xếp.
- Các bảng legacy cho phép chuyển runtime mà giữ API cũ trong khi domain migrations diễn ra theo milestone.

## Hạn chế và rủi ro

- Cần vận hành service PostgreSQL, role/database, credential local, backup và migration; setup phức tạp hơn SQLite.
- Python dependencies mới cần cài và compatibility phải được kiểm chứng trên Python 3.14.3/Windows.
- Tại thời điểm ADR được soạn, PostgreSQL service lắng nghe wildcard dù host rules đã giới hạn loopback. Trước khi ứng dụng dùng database, listener được giới hạn về `127.0.0.1`/`::1`; acceptance review kiểm tra lại service/config hiện hành.
- Dữ liệu SQLite có kiểu lỏng và không có foreign keys. Importer phải kiểm tra schema, kiểu, timestamp, duplicate IDs và row counts; không thể tự suy diễn quan hệ không tồn tại.
- `legacy_*` tăng chi phí bảo trì tạm thời; cần thay thế theo domain milestones sau, không xóa trước khi có kiểm tra đối chiếu.

## Kế hoạch triển khai và chuyển dữ liệu

1. Cập nhật schema/docs và chuyển code runtime sang SQLAlchemy/PostgreSQL, giữ API cũ.
2. Giới hạn PostgreSQL `listen_addresses` vào localhost/loopback; chỉ dùng `127.0.0.1`/`::1` trong host rules. Không mở firewall hoặc guest-network access.
3. Tạo `cyberlab` và `cyberlab_test`; dùng `cyberlab_app` non-superuser cho runtime/test, `cyberlab_migrator` non-superuser riêng cho migrations và giới hạn quyền runtime theo bảng.
4. Chạy Alembic trên `cyberlab_test`; kiểm tra schema và auth.
5. Tạo bản sao nhất quán của SQLite, chạy importer dry-run, sau đó apply vào `cyberlab_test`; so sánh counts, IDs, timestamps, audit fields và fingerprint.
6. Giữ database SQLite gốc nguyên vẹn. Chỉ import file gốc vào `cyberlab` sau khi người dùng duyệt kết quả trên bản sao.

Không có dữ liệu thật được migrate trong phạm vi quyết định này.

## Tham khảo tương thích

- [PostgreSQL 18 documentation](https://www.postgresql.org/docs/18/)
- [Psycopg 3 supported systems](https://www.psycopg.org/psycopg3/docs/basic/install.html)
- [SQLAlchemy 2.0 PostgreSQL/Psycopg dialect](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html)
