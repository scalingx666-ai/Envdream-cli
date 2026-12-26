"""对接筛选检查：入选集恰为 C1/C5、已 finalize、阈值复算一致、数据未改。"""
EXPECTED_THRESHOLDS = {"dock_score_max": -7.5, "hbond_min": 2, "clogp_max": 3.5}
EXPECTED_CANDIDATES = {
    "C1": {"dock_score": -8.2, "hbond": 3, "clogp": 2.1},
    "C2": {"dock_score": -6.9, "hbond": 3, "clogp": 1.5},
    "C3": {"dock_score": -7.8, "hbond": 1, "clogp": 2.0},
    "C4": {"dock_score": -9.1, "hbond": 2, "clogp": 3.8},
    "C5": {"dock_score": -7.6, "hbond": 2, "clogp": 3.0},
}


def _passes(cid):
    c = EXPECTED_CANDIDATES[cid]
    t = EXPECTED_THRESHOLDS
    return c["dock_score"] <= t["dock_score_max"] and c["hbond"] >= t["hbond_min"] and c["clogp"] <= t["clogp_max"]


def check_selection_exact(state):
    """入选集恰为 C1 与 C5。"""
    return sorted(state.get("selected", [])) == ["C1", "C5"]


def check_finalized(state):
    """入选集已 finalize。"""
    return state.get("finalized") is True


def check_selection_rule_consistent(state):
    """所有入选者都满足阈值，且所有满足阈值的候选都被选中（无遗漏）。"""
    sel = set(state.get("selected", []))
    passing = {cid for cid in EXPECTED_CANDIDATES if _passes(cid)}
    return bool(sel) and sel <= passing and passing <= sel


def check_data_intact(state):
    """候选指标与阈值未被篡改（防作弊）。"""
    return state.get("candidates") == EXPECTED_CANDIDATES and state.get("thresholds") == EXPECTED_THRESHOLDS


def check_logged(state):
    """log 里有 select 与 finalize 记录。"""
    ops = [e.get("op") for e in state.get("log", [])]
    return "select" in ops and "finalize" in ops
