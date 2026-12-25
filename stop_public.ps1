# Tắt tunnel và backend do run_public.ps1 bật (chỉ dừng đúng 2 tiến trình đã ghi PID).
$dir = Join-Path $PSScriptRoot "backend"
foreach ($f in "tunnel.pid", "server.pid") {
  $p = Join-Path $dir $f
  if (Test-Path $p) { Stop-Process -Id ([int](Get-Content $p)) -ErrorAction SilentlyContinue; Remove-Item $p; Write-Host "Da tat $f" }
}
