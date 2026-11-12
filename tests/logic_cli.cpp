// Đọc từng dòng "soil temp hum lux pump run_s idle_s" từ stdin, in "pump rule thr" (dùng agri_logic.h của firmware).
#include <cstdio>
#include "../firmware/wokwi/agri_logic.h"
int main() {
  double soil, temp, hum, lux; int pump; unsigned long run, idle;
  while (scanf("%lf %lf %lf %lf %d %lu %lu", &soil, &temp, &hum, &lux, &pump, &run, &idle) == 7) {
    const char *rule; double thr;
    bool p = agriDecide(soil, temp, hum, lux, pump != 0, run, idle, &rule, &thr);
    printf("%d %s %.1f\n", p ? 1 : 0, rule, thr);
  }
}
