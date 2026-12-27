# Ghi Serial của ESP32 ra màn hình và file (mỗi dòng kèm giờ máy tính), làm bằng chứng khi thực nghiệm.
# Dùng: powershell -ExecutionPolicy Bypass -File serial_log.ps1 [-Port COM12]   (Ctrl+C để dừng). Bỏ -Port thì tự tìm cổng của mạch CH340/CP210x
# Không mở cùng lúc với Serial Monitor của Arduino IDE (một cổng COM chỉ một chương trình dùng được).
param([string]$Port = "", [int]$Baud = 115200)
if (-not $Port) {
  $dev = Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match '(CH340|CP210|USB-SERIAL).*\((COM\d+)\)' } | Select-Object -First 1
  if ($dev -and $dev.Name -match '\((COM\d+)\)') { $Port = $Matches[1] } else { Write-Host "Khong tim thay cong ESP32, them -Port COMx"; exit 1 }
}
$dir = Join-Path $PSScriptRoot "logs"; New-Item -ItemType Directory -Force $dir | Out-Null
$file = Join-Path $dir ("serial_{0:yyyyMMdd_HHmmss}.txt" -f (Get-Date))
$p = New-Object System.IO.Ports.SerialPort $Port, $Baud
$p.DtrEnable = $false; $p.RtsEnable = $false; $p.ReadTimeout = 500   # không reset ESP32 khi mở cổng
try { $p.Open() } catch { Write-Host "Khong mo duoc $Port. Cam USB ESP32, dong Serial Monitor cua Arduino IDE, xem lai so COM trong Device Manager."; exit 1 }
Write-Host "Dang ghi $Port -> $file (Ctrl+C de dung)"
try {
  while ($true) {
    try { $l = $p.ReadLine().TrimEnd() } catch [TimeoutException] { continue }
    $line = "{0:HH:mm:ss} {1}" -f (Get-Date), $l
    Write-Host $line; Add-Content -Path $file -Value $line -Encoding UTF8
  }
} finally { $p.Close() }
