import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
