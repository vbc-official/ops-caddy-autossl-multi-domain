---
name: ops-caddy-autossl-multi-domain
description: >-
  Kích hoạt khi: Xây dựng hệ thống SaaS đa khách hàng (Multi-tenant) nơi khách hàng tự trỏ CNAME tên miền riêng về hệ thống. Thiết lập Caddy Server làm Reverse Proxy tự động hoàn toàn việc cấp và gia hạn chứng chỉ HTTPS (Let's Encrypt / ZeroSSL), đặc biệt hỗ trợ tính năng On-Demand TLS cho các nền tảng SaaS cho phép khách hàng trỏ tên miền riêng (Custom Domain). Đầu ra: Tệp /etc/caddy/Caddyfile đã qua kiểm tra caddy validate và caddy fmt.
---

# Triển khai Caddy Server tự động cấp SSL đa tên miền cho SaaS

> **Nhóm chuyên môn:** Hạ tầng Cloud, VPS, DevOps & SecOps | **Repository:** `vbc-official/ops-caddy-autossl-multi-domain`

## 1. Khi nào kích hoạt
- Xây dựng hệ thống SaaS đa khách hàng (Multi-tenant) nơi khách hàng tự trỏ CNAME tên miền riêng về hệ thống.
- Cần một Reverse Proxy gọn nhẹ, cấu hình Caddyfile ngắn gọn và tự động cấu hình HTTPS/HTTP3 mà không cần bảo trì Certbot.
- Cần tích hợp kiểm soát cấp phát chứng chỉ qua API nội bộ (ask endpoint) để chống lạm dụng cạn kiệt hạn mức Let's Encrypt.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Caddy Official Documentation về Automatic HTTPS, Caddyfile Reverse Proxy và On-Demand TLS.
- Let's Encrypt Rate Limits Policy (giới hạn 50 chứng chỉ/tên miền đăng ký/tuần) đòi hỏi cơ chế kiểm duyệt tên miền trước khi cấp.
- RFC 8555 (ACME - Automatic Certificate Management Environment) chuẩn tự động hóa cấp phát chứng chỉ.

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Tên miền chính & kịch bản SaaS** | Tên miền hệ thống và yêu cầu hỗ trợ Custom Domain của khách hàng hay Wildcard SSL. |
| **API xác thực tên miền (ask endpoint)** | URL nội bộ (ví dụ http://127.0.0.1:3000/internal/caddy-check?domain=) trả HTTP 200 nếu tên miền hợp lệ. |
| **Upstream Backend** | Địa chỉ ứng dụng backend (IP:Port) và chính sách health check. |
| **Email quản trị ACME** | Email nhận thông báo kỹ thuật từ Let's Encrypt/ZeroSSL khi có sự cố gia hạn. |

## 4. Quy trình thực hiện từng bước
### Bước 1: Cài đặt Caddy từ kho lưu trữ chính thức
  - Cài đặt Caddy trên Ubuntu bằng apt qua repo chính thức của Cloudsmith/Caddy để chạy như một systemd service (caddy.service).
  - Đảm bảo cổng 80/tcp, 443/tcp và 443/udp (cho HTTP/3) được mở trên UFW và không xung đột với Nginx/Apache.

### Bước 2: Cấu hình Caddyfile cho tên miền chính và Reverse Proxy
  - Khai báo khối global options { email ops@example.com } ở đầu /etc/caddy/Caddyfile.
  - Thiết lập khối tên miền với reverse_proxy 127.0.0.1:3000, bật nén encode zstd gzip và cấu hình Security Headers bằng khối header {}.

### Bước 3: Triển khai On-Demand TLS an toàn cho Custom Domain SaaS
  - Cấu hình khối global on_demand_tls { ask http://127.0.0.1:3000/internal/caddy-check } để Caddy chỉ cấp SSL cho tên miền đã đăng ký trong database.
  - Sử dụng khối https:// { tls { on_demand } reverse_proxy 127.0.0.1:3000 } phục vụ toàn bộ tên miền khách hàng.

### Bước 4: Cấu hình lưu trữ chứng chỉ bền vững (Multi-instance nếu cần)
  - Kiểm tra thư mục /var/lib/caddy/.local/share/caddy để đảm bảo quyền sở hữu thuộc user caddy.
  - Nếu chạy nhiều node Caddy sau Load Balancer, cấu hình storage module dùng chung (như Redis hoặc S3) để đồng bộ chứng chỉ giữa các node.

### Bước 5: Kiểm thử cấu hình và xác minh luồng On-Demand TLS
  - Chạy caddy validate --config /etc/caddy/Caddyfile và systemctl reload caddy.
  - Kiểm thử endpoint ask trả 200 cho domain hợp lệ và 404/403 cho domain lạ để chắc chắn không bị tấn công làm cạn rate limit ACME.

## 5. Công thức & Quy tắc kiểm soát
- Quy tắc An toàn On-Demand TLS: TUYỆT ĐỐI không bật on_demand mà thiếu tham số ask, vì kẻ xấu có thể trỏ hàng nghìn subdomain rác để làm cạn hạn mức Let's Encrypt.
- Caddy mặc định tự động truyền X-Forwarded-For, X-Forwarded-Proto và hỗ trợ WebSocket không cần cấu hình thêm.
- Luôn chạy caddy fmt --overwrite /etc/caddy/Caddyfile trước khi reload để chuẩn hóa định dạng.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Bật On-Demand TLS không có endpoint ask hoặc endpoint ask luôn trả về 200 OK cho mọi domain.
- [!] Cổng 80 bị chặn trên tường lửa khiến ACME HTTP-01 challenge thất bại khi cấp chứng chỉ.
- [!] Chạy song song Nginx và Caddy cùng chiếm cổng 80/443 khiến dịch vụ khởi động lỗi.

### Checklist đầu ra bắt buộc
- [ ] Tệp /etc/caddy/Caddyfile đã qua kiểm tra caddy validate và caddy fmt.
- [ ] API nội bộ ask endpoint hoạt động chính xác (200 cho domain hợp lệ, 4xx cho domain lạ).
- [ ] Dịch vụ systemd caddy đang active (running) và phục vụ HTTP/2, HTTP/3.
- [ ] Nhật ký journalctl -u caddy không có lỗi ACME challenge hoặc permission denied.
