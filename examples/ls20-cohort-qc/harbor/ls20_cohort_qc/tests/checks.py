"""队列清洗检查：全表干净、修复值精确、正常行未动、已 finalize。"""

EXPECTED_FIXED = {
    "R2": {"age": 47, "sex": "M", "weight_kg": 70.0},
    "R3": {"age": 52, "sex": "M", "weight_kg": 68.5},
    "R4": {"age": 60, "sex": "M", "weight_kg": 72.5},
}
EXPECTED_UNTOUCHED = {
    "R1": {"age": 45, "sex": "F", "weight_kg": 62.0},
    "R5": {"age": 33, "sex": "F", "weight_kg": 55.0},
}


def _issues(row):
    out = []
    age = row.get("age")
    if not isinstance(age, int) or isinstance(age, bool) or not 18 <= age <= 90:
        out.append("age")
    if row.get("sex") not in ("F", "M"):
        out.append("sex")
    w = row.get("weight_kg")
    if not isinstance(w, (int, float)) or isinstance(w, bool) or not 30 <= w <= 300:
        out.append("weight_kg")
    return out


def check_fixed_values(state):
    """R2/R3/R4 的三处脏数据被修成期望值。"""
    rows = state.get("rows", {})
    return all(rows.get(rid) == row for rid, row in EXPECTED_FIXED.items())


def check_untouched_rows(state):
    """R1、R5 等正常行未被改动。"""
    rows = state.get("rows", {})
    return all(rows.get(rid) == row for rid, row in EXPECTED_UNTOUCHED.items())


def check_all_rows_clean(state):
    """全表按规则独立复算都无问题，且 validation 里 5 行都是空列表。"""
    rows = state.get("rows", {})
    val = state.get("validation", {})
    if set(rows) != set(val) or len(rows) != 5:
        return False
    return all(not _issues(r) for r in rows.values()) and all(val[r] == [] for r in rows)


def check_finalized(state):
    """已 finalize，且 log 里有 finalize 事件。"""
    return state.get("finalized") is True and any(e.get("op") == "finalize" for e in state.get("log", []))


def check_log_has_validate_and_fix(state):
    """log 里既有 validate 也有 fix 记录。"""
    ops = [e.get("op") for e in state.get("log", [])]
    return "validate" in ops and "fix" in ops
