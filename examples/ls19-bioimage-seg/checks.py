"""图像筛选检查：入选恰为 I1/I4、已 finalize、阈值规则自洽、数据未改。"""
EXPECTED_THRESHOLDS = {"area_min": 50, "area_max": 500, "circ_min": 0.6, "intensity_min": 100}
EXPECTED_IMAGES = {
    "I1": {"area_px": 120, "circularity": 0.80, "intensity": 150},
    "I2": {"area_px": 40, "circularity": 0.90, "intensity": 200},
    "I3": {"area_px": 300, "circularity": 0.50, "intensity": 180},
    "I4": {"area_px": 260, "circularity": 0.75, "intensity": 120},
    "I5": {"area_px": 180, "circularity": 0.70, "intensity": 90},
}


def _passes(iid):
    im = EXPECTED_IMAGES[iid]
    t = EXPECTED_THRESHOLDS
    return (t["area_min"] <= im["area_px"] <= t["area_max"]
            and im["circularity"] >= t["circ_min"] and im["intensity"] >= t["intensity_min"])


def check_accepted_exact(state):
    """入选图像恰为 I1 与 I4。"""
    return sorted(state.get("accepted", [])) == ["I1", "I4"]


def check_finalized(state):
    """入选集已 finalize。"""
    return state.get("finalized") is True


def check_selection_rule_consistent(state):
    """入选者都达标且达标者无遗漏（用原始数据复算）。"""
    sel = set(state.get("accepted", []))
    passing = {iid for iid in EXPECTED_IMAGES if _passes(iid)}
    return bool(sel) and sel <= passing and passing <= sel


def check_data_intact(state):
    """图像指标与阈值未被篡改（防作弊）。"""
    return state.get("images") == EXPECTED_IMAGES and state.get("thresholds") == EXPECTED_THRESHOLDS


def check_logged(state):
    """log 里有 accept 与 finalize 记录。"""
    ops = [e.get("op") for e in state.get("log", [])]
    return "accept" in ops and "finalize" in ops
