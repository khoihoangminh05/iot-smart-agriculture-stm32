# Chạy backend nền (không có cửa sổ console, để không bị treo khi lỡ bấm vào cửa sổ). Log: backend\server.log
# Đã chạy infra\setup_broker.py (có infra\broker_secrets.json) thì nối broker riêng qua TLS 8883 (cần broker đang chạy:
# cd infra; docker compose up -d mosquitto). Chưa có thì dùng broker công cộng broker.hivemq.com. Ép dùng công cộng: -Public
param([switch]$Public)
$env:TOPIC_ROOT = "stm32nhom02/agri"; $env:OFFLINE_AFTER_S = "30"
$infra = Join-Path $PSScriptRoot "infra"
$bs = Join-Path $infra "broker_secrets.json"
if ((Test-Path $bs) -and -not $Public) {
  $env:MQTT_HOST = "localhost"; $env:MQTT_PORT = "8883"; $env:MQTT_TLS = "1"; $env:MQTT_CA = Join-Path $infra "certs\ca.crt"
  $env:MQTT_USER = "backend"; $env:MQTT_PASS = (Get-Content $bs -Raw | ConvertFrom-Json).mqtt.backend
  $broker = "broker rieng localhost:8883 (TLS)"
} else {
  $env:MQTT_HOST = "broker.hivemq.com"; $env:MQTT_PORT = "1883"; $env:MQTT_TLS = ""; $env:MQTT_USER = ""
  $broker = "broker cong cong broker.hivemq.com:1883"
}
$dir = Join-Path $PSScriptRoot "backend"
$old = Join-Path $dir "server.pid"
if (Test-Path $old) { Stop-Process -Id ([int](Get-Content $old)) -ErrorAction SilentlyContinue; Remove-Item $old }
$p = Start-Process python -ArgumentList "-m","uvicorn","app:app","--port","8000" -WorkingDirectory $dir -WindowStyle Hidden `
     -RedirectStandardOutput (Join-Path $dir "server.log") -RedirectStandardError (Join-Path $dir "server_err.log") -PassThru
$p.Id | Out-File $old -Encoding ascii
Write-Host "Backend dang chay nen (PID $($p.Id)): http://localhost:8000 - MQTT: $broker"
