from dynamic_threshold import decide, dynamic_threshold

def test_threshold_rises_when_hot_dry():
    assert dynamic_threshold(38, 30) > dynamic_threshold(25, 60)

def test_threshold_lower_when_cool_humid():
    assert dynamic_threshold(15, 90) < dynamic_threshold(25, 60)

def test_critical():
    assert decide(10, 25, 60, 1000, False, 0, 9999)[:2] == (True, "R1_CRITICAL_DRY")

def test_critical_waits_after_max_runtime():
    assert decide(5, 25, 60, 1000, True, 600, 0)[:2] == (False, "R4_MAX_RUNTIME")
    assert decide(5, 25, 60, 1000, False, 0, 2)[:2] == (False, "R5_MIN_GAP")
    assert decide(5, 25, 60, 90000, False, 0, 900)[:2] == (True, "R1_CRITICAL_DRY")

def test_on_dynamic():
    assert decide(30, 25, 60, 1000, False, 0, 9999)[:2] == (True, "R2_DYNAMIC_ON")

def test_hysteresis_keep_then_stop():
    assert decide(38, 25, 60, 1000, True, 60, 0)[0] is True
    assert decide(45, 25, 60, 1000, True, 60, 0)[:2] == (False, "R3_REACHED_TARGET")

def test_max_runtime():
    assert decide(20, 25, 60, 1000, True, 600, 0)[:2] == (False, "R4_MAX_RUNTIME")

def test_min_gap_and_sun():
    assert decide(30, 25, 60, 1000, False, 0, 10)[1] == "R5_MIN_GAP"
    assert decide(30, 25, 60, 90000, False, 0, 9999)[1] == "R6_AVOID_NOON_SUN"

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("OK", n)
