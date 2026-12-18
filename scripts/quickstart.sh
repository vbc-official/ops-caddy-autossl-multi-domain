#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="428"
SKILL_SLUG="ops-caddy-autossl-multi-domain"
REPO_URL="https://github.com/vbc-official/ops-caddy-autossl-multi-domain.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Tên miền chính & kịch bản SaaS" "Tên miền hệ thống và yêu cầu hỗ trợ Custom Domain của khách hàng hay Wildcard SSL."
  printf '  - %s: %s\n' "API xác thực tên miền (ask endpoint)" "URL nội bộ (ví dụ http://127.0.0.1:3000/internal/caddy-check?domain=) trả HTTP 200 nếu tên miền hợp lệ."
  printf '  - %s: %s\n' "Upstream Backend" "Địa chỉ ứng dụng backend (IP:Port) và chính sách health check."
  printf '  - %s: %s\n' "Email quản trị ACME" "Email nhận thông báo kỹ thuật từ Let's Encrypt/ZeroSSL khi có sự cố gia hạn."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Tệp /etc/caddy/Caddyfile đã qua kiểm tra caddy validate và caddy fmt."
  printf '%s\n' "2. [ ] API nội bộ ask endpoint hoạt động chính xác (200 cho domain hợp lệ, 4xx cho domain lạ)."
  printf '%s\n' "3. [ ] Dịch vụ systemd caddy đang active (running) và phục vụ HTTP/2, HTTP/3."
  printf '%s\n' "4. [ ] Nhật ký journalctl -u caddy không có lỗi ACME challenge hoặc permission denied."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
