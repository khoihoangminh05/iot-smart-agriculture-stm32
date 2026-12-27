# Mở dashboard ra Internet cho điện thoại (iPhone/Android) qua Cloudflare Quick Tunnel. Laptop phải đang chạy.
# Vì ai có link cũng vào được, backend dùng mật khẩu ngẫu nhiên (lưu ở backend\public_secrets.json, KHÔNG đưa lên git),
# không dùng admin/admin. Tắt: stop_public.ps1
$ErrorActionPreference = "Stop"
$dir = Join-Path $PSScriptRoot "backend"
$sec = Join-Path $dir "public_secrets.json"
if (-not (Test-Path $sec)) {
  $abc = "abcdefghjkmnpqrstuvwxyz23456789"                       # bỏ ký tự dễ nhầm (l, 1, o, 0, i) cho dễ gõ trên điện thoại
  $pw  = -join (1..10 | ForEach-Object { $abc[(Get-Random -Maximum $abc.Length)] })
  $jwt = [Convert]::ToBase64String((1..32 | ForEach-Object { [byte](Get-Random -Maximum 256) }))
  @{ admin_password = $pw; jwt_secret = $jwt } | ConvertTo-Json | Out-File $sec -Encoding utf8
}
$s = Get-Content $sec -Raw | ConvertFrom-Json
$env:ADMIN_PASSWORD = $s.admin_password; $env:JWT_SECRET = $s.jwt_secret
$env:PROTECT_READ = "1"                                            # công khai ra Internet: xem dữ liệu cũng phải đăng nhập
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
  Write-Host "Cong 8000 da co backend (vd docker compose trong infra): chi mo tunnel."
} else {
  & (Join-Path $PSScriptRoot "run_demo_local.ps1")                # backend nền, cổng 8000, nhận mật khẩu ở trên
}

$cf = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
if (-not $cf) { $cf = "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe" }
if (-not (Test-Path $cf)) { throw "Chưa có cloudflared: winget install Cloudflare.cloudflared" }
$old = Join-Path $dir "tunnel.pid"
if (Test-Path $old) { Stop-Process -Id ([int](Get-Content $old)) -ErrorAction SilentlyContinue; Remove-Item $old }
$log = Join-Path $dir "tunnel.log"; if (Test-Path $log) { Remove-Item $log }
$p = Start-Process $cf -ArgumentList "tunnel","--no-autoupdate","--url","http://localhost:8000" -WindowStyle Hidden `
     -RedirectStandardError $log -RedirectStandardOutput (Join-Path $dir "tunnel_out.log") -PassThru
$p.Id | Out-File $old -Encoding ascii
$url = $null
for ($i = 0; $i -lt 60 -and -not $url; $i++) {
  Start-Sleep 1
  if (Test-Path $log) { $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
                        if ($m) { $url = $m.Matches[0].Value } }
}
if (-not $url) { throw "Không lấy được link tunnel, xem $log" }
$url | Out-File (Join-Path $dir "public_url.txt") -Encoding ascii
Write-Host ""
Write-Host "Link cho dien thoai : $url"
Write-Host "Tai khoan           : admin"
Write-Host "Mat khau            : $($s.admin_password)"
Write-Host "Link doi moi lan chay lai script. Doi 10-30 giay cho link hoat dong."
