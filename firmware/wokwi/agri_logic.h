// Thuật toán tưới tiêu động (ngưỡng động + 6 luật). Không phụ thuộc Arduino, nên biên dịch được cả trên PC
// để đối chiếu với bản Python simulator/dynamic_threshold.py (xem tests/compare_logic.py).
#pragma once
#include <math.h>

#ifndef AGRI_BASE_THR
#define AGRI_BASE_THR 35.0      // % độ ẩm đất cơ sở
#endif
#ifndef AGRI_HYST
#define AGRI_HYST 5.0           // tắt bơm khi soil > ngưỡng + HYST
#endif
#ifndef AGRI_CRITICAL
#define AGRI_CRITICAL 15.0      // dưới mức này bơm bật bất kể luật khác
#endif
#ifndef AGRI_MAX_RUN_S
#define AGRI_MAX_RUN_S 600      // bơm chạy tối đa 10 phút liên tục
#endif
#ifndef AGRI_MIN_GAP_S
#define AGRI_MIN_GAP_S 900      // nghỉ tối thiểu 15 phút giữa 2 lần bơm
#endif

inline double agriClamp(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }

// Ngưỡng kích hoạt tưới (% độ ẩm đất) theo nhiệt độ và độ ẩm không khí.
inline double dynamicThreshold(double temp, double hum) {
  double thr = AGRI_BASE_THR;
  if (temp > 30) thr += agriClamp((temp - 30) * 0.8, 0, 8);      // nóng -> bốc hơi nhiều -> tưới sớm hơn
  else if (temp < 20) thr -= agriClamp((20 - temp) * 0.4, 0, 4);
  if (hum < 50) thr += agriClamp((50 - hum) * 0.15, 0, 5);       // không khí khô -> tưới sớm hơn
  else if (hum > 80) thr -= agriClamp((hum - 80) * 0.25, 0, 5);  // ẩm cao -> giảm tưới
  thr = agriClamp(thr, 25, 60);
  return floor(thr * 10 + 0.5) / 10;                             // làm tròn 1 chữ số thập phân
}

// Trả về bơm bật/tắt; *rule là Rule ID (chuỗi hằng), *thrOut là ngưỡng đang dùng.
inline bool agriDecide(double soil, double temp, double hum, double lux, bool pumpOn,
                       unsigned long runS, unsigned long idleS, const char **rule, double *thrOut) {
  double thr = dynamicThreshold(temp, hum);
  *thrOut = thr;
  if (pumpOn && runS >= AGRI_MAX_RUN_S) { *rule = "R4_MAX_RUNTIME"; return false; }
  if (soil < AGRI_CRITICAL) {                                    // rất khô: bỏ qua luật nắng gắt, nhưng vẫn phải nghỉ đủ (nếu không R4 vừa tắt thì R1 bật lại ngay)
    if (!pumpOn && idleS < AGRI_MIN_GAP_S) { *rule = "R5_MIN_GAP"; return false; }
    *rule = "R1_CRITICAL_DRY"; return true;
  }
  if (pumpOn) {
    if (soil > thr + AGRI_HYST) { *rule = "R3_REACHED_TARGET"; return false; }
    *rule = "R2_DYNAMIC_KEEP"; return true;
  }
  if (soil < thr) {
    if (idleS < AGRI_MIN_GAP_S) { *rule = "R5_MIN_GAP"; return false; }
    if (lux > 80000) { *rule = "R6_AVOID_NOON_SUN"; return false; }
    *rule = "R2_DYNAMIC_ON"; return true;
  }
  *rule = "R0_IDLE"; return false;
}
