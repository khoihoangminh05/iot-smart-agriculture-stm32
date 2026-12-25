"""Thuật toán ngưỡng tưới động (bản tham chiếu Python).
Cùng logic sẽ được port sang C++ trên ESP32. Mỗi quyết định trả về Rule ID để ghi nhật ký."""

import math

BASE_THR = 35.0      # % độ ẩm đất cơ sở
HYST = 5.0           # trễ: tắt bơm khi soil > ngưỡng + HYST
CRITICAL = 15.0      # dưới mức này bơm bật bất kể luật khác
MAX_RUN_S = 600      # bơm chạy tối đa 10 phút liên tục
MIN_GAP_S = 900      # nghỉ tối thiểu 15 phút giữa 2 lần bơm


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def dynamic_threshold(temp, hum):
    """Ngưỡng kích hoạt tưới (% độ ẩm đất) theo nhiệt độ & độ ẩm không khí."""
    thr = BASE_THR
    if temp > 30:
        thr += clamp((temp - 30) * 0.8, 0, 8)      # nóng -> bốc hơi nhiều -> tưới sớm hơn
    elif temp < 20:
        thr -= clamp((20 - temp) * 0.4, 0, 4)
    if hum < 50:
        thr += clamp((50 - hum) * 0.15, 0, 5)      # không khí khô -> tưới sớm hơn
    elif hum > 80:
        thr -= clamp((hum - 80) * 0.25, 0, 5)      # ẩm cao -> giảm tưới
    return math.floor(clamp(thr, 25, 60) * 10 + 0.5) / 10     # làm tròn giống firmware C++ (agri_logic.h)


def decide(soil, temp, hum, lux, pump_on, run_s, idle_s):
    """Trả về (pump_on_mới, rule_id, ngưỡng). run_s: đã chạy bao lâu; idle_s: đã nghỉ bao lâu."""
    thr = dynamic_threshold(temp, hum)
    if pump_on and run_s >= MAX_RUN_S:
        return False, "R4_MAX_RUNTIME", thr
    if soil < CRITICAL:  # bỏ qua luật nắng gắt, nhưng vẫn phải nghỉ đủ sau lần bơm trước
        if not pump_on and idle_s < MIN_GAP_S:
            return False, "R5_MIN_GAP", thr
        return True, "R1_CRITICAL_DRY", thr
    if pump_on:
        if soil > thr + HYST:
            return False, "R3_REACHED_TARGET", thr
        return True, "R2_DYNAMIC_KEEP", thr
    if soil < thr:
        if idle_s < MIN_GAP_S:
            return False, "R5_MIN_GAP", thr
        if lux > 80000:
            return False, "R6_AVOID_NOON_SUN", thr
        return True, "R2_DYNAMIC_ON", thr
    return False, "R0_IDLE", thr
