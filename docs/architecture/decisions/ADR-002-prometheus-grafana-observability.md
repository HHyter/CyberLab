# ADR-002 — Đề xuất Prometheus và Grafana cho quan sát hệ thống

- **Trạng thái:** Đề xuất cho M12A; chưa phê duyệt triển khai
- **Ngày:** 2026-12-18
- **Chủ quyết định:** Project owner
- **Milestone liên quan:** M12A, sau M12 và trước kiểm thử hệ thống M13

## Bối cảnh

CyberLab đã đo tài nguyên Windows Host và lưu inventory hypervisor cùng kết quả VM job. Vận hành trong tương lai cần dữ liệu chuỗi thời gian cho Windows, Linux VM, FastAPI, PostgreSQL, hypervisor và Wazuh collector. CyberLab tiếp tục là giao diện quản lý trung tâm; không thêm dịch vụ trước khi đánh giá mức tiêu thụ tài nguyên và phạm vi truy cập tại máy.

## Đánh giá tài nguyên host hiện tại

Các phép đo Windows chỉ đọc ngày 2026-12-18 cho thấy dung lượng trống biến động:

| Thời điểm UTC | CPU logic | RAM nhìn thấy | RAM trống | C: trống | D: trống | Tải CPU |
|---|---:|---:|---:|---:|---:|---:|
| 13:13:41 | 12 | 15.19 GiB | 1.14 GiB | 20.97 GiB | 131.71 GiB | chưa đo |
| 13:33:52 | 12 | 15.19 GiB | 2.60 GiB | 20.70 GiB | 131.71 GiB | trung bình 79% qua 5 mẫu, mỗi mẫu cách 1 giây |
| 14:30:08 | 12 | 15.19 GiB | 1.96 GiB | 20.67 GiB | 131.71 GiB | trung bình 80% qua 5 mẫu, mỗi mẫu cách 1 giây |

Mẫu thứ hai dùng `Get-Counter '\Processor(_Total)\% Processor Time'` và truy vấn CIM chỉ đọc cho RAM và logical disks. Đây là ảnh chụp ngắn, không phải benchmark tải dài hạn hoặc dung lượng đã được giữ riêng cho dịch vụ mới.

Hướng dẫn sizing Grafana hiện nêu baseline cho deployment nhỏ là 2 CPU core, 2–4 GB RAM và 10–20 GB SSD cho máy chủ database của Grafana; mức tối thiểu 512 MB/1 CPU chỉ dành cho đánh giá và không gồm tài nguyên của data source. Lúc 14:30, host còn 1.96 GiB RAM và tải CPU trung bình mẫu ngắn là 80%. Riêng mức RAM thấp nhất trong baseline Grafana đã vượt RAM trống quan sát được, trước khi tính Prometheus, exporters, PostgreSQL, CyberLab hoặc Wazuh guest. Tải CPU hiện tại cũng chưa cho thấy có thể dành thêm năng lực xử lý. Khuyến nghị hiện tại: **NO-GO cho việc đặt chung observability stack trên host này cho đến khi đo tải đại diện và chứng minh được headroom an toàn**. Nguồn: [hướng dẫn cài đặt và sizing Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/installation/).

Chưa thể chốt dung lượng lưu trữ. C: còn 20.67 GiB, gần khoảng 10–20 GB SSD baseline cho Grafana deployment nhỏ; D: còn 131.71 GiB nhưng chưa volume nào được dành riêng và dung lượng trống không tự xác định được retention. Prometheus đưa ra ước lượng TSDB sơ bộ: `samples_per_second × retention_seconds × 1–2 bytes_per_sample`. Kế hoạch thực tế còn phải tính WAL, head chunks, compaction overhead và giới hạn retention. Chưa chọn sample rate, scrape interval, ngân sách active series hoặc thời gian retention nên ước tính disk hợp lý cho Prometheus là **CHƯA CÓ**. Nguồn: [lưu trữ và retention Prometheus](https://prometheus.io/docs/prometheus/latest/storage/).

Trước khi đề xuất triển khai, M12A phải đo lại CPU load và RAM khả dụng/đã commit trong lúc CyberLab cùng workload đại diện đang chạy, đặt giới hạn scrape/cardinality/retention, tính dung lượng Prometheus và xác nhận volume local cùng safety margin trong giới hạn host 16 GB.

## Hướng đề xuất

Đánh giá Prometheus và Grafana OSS tại M12A. Trước tiên, cung cấp metrics tương thích Prometheus từ các số đo CyberLab hiện có và instrumentation cho FastAPI. Chỉ thêm exporter nếu phép đo chứng minh instrumentation hiện hữu không đáp ứng. Đánh giá riêng metrics PostgreSQL, tài nguyên Linux VM, trạng thái provider, thời gian/kết quả VM job và health của Wazuh collector.

## Ràng buộc bảo mật và vận hành

- Đo CPU, RAM và disk thực trên Windows Host 16 GB trước khi triển khai.
- Chỉ bind loopback hoặc giao diện quản trị được phê duyệt; ghi lại port cần mở.
- Giới hạn quyền đọc metrics/dashboard cho local users và scrape targets được duyệt.
- Giới hạn cardinality của labels; không gắn label từ VM ID tùy ý, username, request ID, IP hoặc lỗi văn bản không giới hạn.
- Không đưa credentials, raw security logs, alert payload hoặc dữ liệu nhạy cảm vào metrics.
- CyberLab vẫn là UI quản lý trung tâm; Grafana chỉ bổ sung phần quan sát.
- ADR này chỉ đề xuất đánh giá trong tương lai; không cho phép cài package, service, exporter hoặc đổi firewall/network trong M07–M10.

## Phương án đã cân nhắc

1. Tiếp tục dùng các trang host/resource hiện có và chỉ bổ sung instrumentation — ít tốn tài nguyên nhất, là bước khởi đầu ưu tiên.
2. Thêm Prometheus và Grafana OSS sau khi review capacity — có lịch sử và dashboard tốt hơn nhưng tăng nhu cầu RAM/disk, bảo trì và kiểm soát truy cập.
3. Cài exporters trước khi chứng minh khoảng trống — không chọn làm mặc định vì tăng số service và bề mặt tấn công khi chưa có nhu cầu đo được.

## Tác động

M12A phải đo lại host baseline, xác lập capacity budget, retention, mô hình truy cập local và cardinality trước khi đề xuất triển khai. Phạm vi metrics gồm Windows host, Linux VM, hiệu năng FastAPI, PostgreSQL, hypervisor availability, VM job execution và Wazuh collector health. M13 phải kiểm tra service limits và bảo đảm dữ liệu nhạy cảm không thể xuất hiện trong labels. Cho đến lúc đó, các metrics CyberLab hiện có vẫn là nguồn sự thật cho giao diện quản lý. Không cài Prometheus, Grafana hoặc exporter trong M07–M10.
