# Dừng đúng backend do run_demo_local.ps1 bật
$f = Join-Path $PSScriptRoot "backend\server.pid"
if (Test-Path $f) { Stop-Process -Id ([int](Get-Content $f)) -ErrorAction SilentlyContinue; Remove-Item $f; "Da dung backend" } else { "Khong co backend dang chay (khong thay server.pid)" }
