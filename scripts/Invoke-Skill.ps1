<#
.SYNOPSIS
PowerShell runner for standalone skill repository ops-caddy-autossl-multi-domain.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/ops-caddy-autossl-multi-domain'
)

$ErrorActionPreference = 'Stop'
$SkillId = '428'
$SkillSlug = 'ops-caddy-autossl-multi-domain'
$RepoUrl = 'https://github.com/vbc-official/ops-caddy-autossl-multi-domain.git'

$RequiredInputs = @(
    @{ Field = 'Tên miền chính & kịch bản SaaS'; Detail = 'Tên miền hệ thống và yêu cầu hỗ trợ Custom Domain của khách hàng hay Wildcard SSL.' },
    @{ Field = 'API xác thực tên miền (ask endpoint)'; Detail = 'URL nội bộ (ví dụ http://127.0.0.1:3000/internal/caddy-check?domain=) trả HTTP 200 nếu tên miền hợp lệ.' },
    @{ Field = 'Upstream Backend'; Detail = 'Địa chỉ ứng dụng backend (IP:Port) và chính sách health check.' },
    @{ Field = 'Email quản trị ACME'; Detail = 'Email nhận thông báo kỹ thuật từ Let''s Encrypt/ZeroSSL khi có sự cố gia hạn.' }
)
$Checklist = @(
    'Tệp /etc/caddy/Caddyfile đã qua kiểm tra caddy validate và caddy fmt.',
    'API nội bộ ask endpoint hoạt động chính xác (200 cho domain hợp lệ, 4xx cho domain lạ).',
    'Dịch vụ systemd caddy đang active (running) và phục vụ HTTP/2, HTTP/3.',
    'Nhật ký journalctl -u caddy không có lỗi ACME challenge hoặc permission denied.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Triển khai Caddy Server tự động cấp SSL đa tên miền cho SaaS'
            Category = 'Hạ tầng Cloud, VPS, DevOps & SecOps'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
