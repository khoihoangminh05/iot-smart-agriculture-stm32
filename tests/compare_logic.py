"""Đối chiếu thuật toán trong firmware (C++, firmware/wokwi/agri_logic.h) với bản Python (simulator/dynamic_threshold.py).
Sinh ngẫu nhiên nhiều ca, chạy cả hai, so quyết định + Rule ID + ngưỡng. Cần g++ (hoặc truyền tên trình biên dịch khác).
Chạy: python tests/compare_logic.py"""
import os, random, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "simulator"))
from dynamic_threshold import decide

cxx = os.environ.get("CXX", "g++")
exe = os.path.join(tempfile.mkdtemp(), "logic_cli")
subprocess.run([cxx, "-O1", "-o", exe, os.path.join(HERE, "logic_cli.cpp")], check=True)

random.seed(1)
cases = []
for _ in range(30000):
    cases.append((round(random.uniform(0, 100), 1), round(random.uniform(-5, 50), 1), round(random.uniform(10, 100), 1),
                  random.choice([0, 500, 30000, 79999, 80001, 100000]), random.randint(0, 1),
                  random.choice([0, 30, 599, 600, 700]), random.choice([0, 100, 899, 900, 5000])))
inp = "\n".join(" ".join(str(v) for v in c) for c in cases) + "\n"
out = subprocess.run([exe], input=inp, capture_output=True, text=True, check=True).stdout.split("\n")

bad = 0
for c, line in zip(cases, out):
    soil, temp, hum, lux, pump, run, idle = c
    p, rule, thr = decide(soil, temp, hum, lux, bool(pump), run, idle)
    cp, crule, cthr = line.split()
    if (int(p), rule, round(thr, 1)) != (int(cp), crule, round(float(cthr), 1)):
        bad += 1
        if bad <= 5: print("KHÁC:", c, "py=", (int(p), rule, thr), "cpp=", (cp, crule, cthr))
print(f"{len(cases)} ca, {bad} ca khác nhau")
sys.exit(1 if bad else 0)
