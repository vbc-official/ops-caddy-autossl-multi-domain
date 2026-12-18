#!/usr/bin/env python3
"""Python runner and input validator for ops-caddy-autossl-multi-domain."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "428",
  "slug": "ops-caddy-autossl-multi-domain",
  "title": "Triển khai Caddy Server tự động cấp SSL đa tên miền cho SaaS",
  "description": "Thiết lập Caddy Server làm Reverse Proxy tự động hoàn toàn việc cấp và gia hạn chứng chỉ HTTPS (Let's Encrypt / ZeroSSL), đặc biệt hỗ trợ tính năng On-Demand TLS cho các nền tảng SaaS cho phép khách hàng trỏ tên miền riêng (Custom Domain).",
  "category": "Hạ tầng Cloud, VPS, DevOps & SecOps",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Tên miền chính & kịch bản SaaS",
      "detail": "Tên miền hệ thống và yêu cầu hỗ trợ Custom Domain của khách hàng hay Wildcard SSL."
    },
    {
      "field": "API xác thực tên miền (ask endpoint)",
      "detail": "URL nội bộ (ví dụ http://127.0.0.1:3000/internal/caddy-check?domain=) trả HTTP 200 nếu tên miền hợp lệ."
    },
    {
      "field": "Upstream Backend",
      "detail": "Địa chỉ ứng dụng backend (IP:Port) và chính sách health check."
    },
    {
      "field": "Email quản trị ACME",
      "detail": "Email nhận thông báo kỹ thuật từ Let's Encrypt/ZeroSSL khi có sự cố gia hạn."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Cài đặt Caddy từ kho lưu trữ chính thức",
      "actions": [
        "Cài đặt Caddy trên Ubuntu bằng apt qua repo chính thức của Cloudsmith/Caddy để chạy như một systemd service (caddy.service).",
        "Đảm bảo cổng 80/tcp, 443/tcp và 443/udp (cho HTTP/3) được mở trên UFW và không xung đột với Nginx/Apache."
      ]
    },
    {
      "stepTitle": "Cấu hình Caddyfile cho tên miền chính và Reverse Proxy",
      "actions": [
        "Khai báo khối global options { email ops@example.com } ở đầu /etc/caddy/Caddyfile.",
        "Thiết lập khối tên miền với reverse_proxy 127.0.0.1:3000, bật nén encode zstd gzip và cấu hình Security Headers bằng khối header {}."
      ]
    },
    {
      "stepTitle": "Triển khai On-Demand TLS an toàn cho Custom Domain SaaS",
      "actions": [
        "Cấu hình khối global on_demand_tls { ask http://127.0.0.1:3000/internal/caddy-check } để Caddy chỉ cấp SSL cho tên miền đã đăng ký trong database.",
        "Sử dụng khối https:// { tls { on_demand } reverse_proxy 127.0.0.1:3000 } phục vụ toàn bộ tên miền khách hàng."
      ]
    },
    {
      "stepTitle": "Cấu hình lưu trữ chứng chỉ bền vững (Multi-instance nếu cần)",
      "actions": [
        "Kiểm tra thư mục /var/lib/caddy/.local/share/caddy để đảm bảo quyền sở hữu thuộc user caddy.",
        "Nếu chạy nhiều node Caddy sau Load Balancer, cấu hình storage module dùng chung (như Redis hoặc S3) để đồng bộ chứng chỉ giữa các node."
      ]
    },
    {
      "stepTitle": "Kiểm thử cấu hình và xác minh luồng On-Demand TLS",
      "actions": [
        "Chạy caddy validate --config /etc/caddy/Caddyfile và systemctl reload caddy.",
        "Kiểm thử endpoint ask trả 200 cho domain hợp lệ và 404/403 cho domain lạ để chắc chắn không bị tấn công làm cạn rate limit ACME."
      ]
    }
  ],
  "rules": [
    "Quy tắc An toàn On-Demand TLS: TUYỆT ĐỐI không bật on_demand mà thiếu tham số ask, vì kẻ xấu có thể trỏ hàng nghìn subdomain rác để làm cạn hạn mức Let's Encrypt.",
    "Caddy mặc định tự động truyền X-Forwarded-For, X-Forwarded-Proto và hỗ trợ WebSocket không cần cấu hình thêm.",
    "Luôn chạy caddy fmt --overwrite /etc/caddy/Caddyfile trước khi reload để chuẩn hóa định dạng."
  ],
  "pitfalls": [
    "Bật On-Demand TLS không có endpoint ask hoặc endpoint ask luôn trả về 200 OK cho mọi domain.",
    "Cổng 80 bị chặn trên tường lửa khiến ACME HTTP-01 challenge thất bại khi cấp chứng chỉ.",
    "Chạy song song Nginx và Caddy cùng chiếm cổng 80/443 khiến dịch vụ khởi động lỗi."
  ],
  "checklist": [
    "Tệp /etc/caddy/Caddyfile đã qua kiểm tra caddy validate và caddy fmt.",
    "API nội bộ ask endpoint hoạt động chính xác (200 cho domain hợp lệ, 4xx cho domain lạ).",
    "Dịch vụ systemd caddy đang active (running) và phục vụ HTTP/2, HTTP/3.",
    "Nhật ký journalctl -u caddy không có lỗi ACME challenge hoặc permission denied."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
