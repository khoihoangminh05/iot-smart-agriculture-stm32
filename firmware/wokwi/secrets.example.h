// Chép file này thành secrets.h (cùng thư mục) rồi điền Wi-Fi 2.4 GHz của bạn. secrets.h không đưa lên git.
#pragma once
const char WIFI_SSID[] = "TEN_WIFI";
const char WIFI_PASS[] = "MAT_KHAU";
// Tùy chọn: mạng thứ hai (vd router nhà khi hotspot tắt). Mất mạng thì ESP32 lần lượt thử từng mạng.
// #define WIFI_SSID2 "TEN_WIFI_2"
// #define WIFI_PASS2 "MAT_KHAU_2"
