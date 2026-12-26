"""危急值分诊检查：4 条化验分级正确、2 条危急已上报、非危急未误报、原始数据未改。"""
EXPECTED = {"L1": "critical", "L2": "abnormal", "L3": "abnormal", "L4": "critical"}
EXPECTED_NOTIFIED = {"L1", "L4"}
ORIGINAL = {
    "L1": {"test": "K+", "value": 6.2, "low": 3.5, "high": 5.1, "crit_low": 2.5, "crit_high": 6.0},
    "L2": {"test": "Na+", "value": 128.0, "low": 135.0, "high": 145.0, "crit_low": 120.0, "crit_high": 160.0},
    "L3": {"test": "Glucose", "value": 22.0, "low": 3.9, "high": 6.1, "crit_low": 2.8, "crit_high": 25.0},
    "L4": {"test": "Hb", "value": 6.5, "low": 12.0, "high": 17.5, "crit_low": 7.0, "crit_high": 20.0},
}


def check_all_triaged(state):
    """4 条化验全部 triaged，且每条都有 level。"""
    labs = state.get("labs", {})
    return len(labs) == 4 and all(v.get("status") == "triaged" and v.get("level") for v in labs.values())


def check_levels_correct(state):
    """每条化验的 level 都等于按阈值独立复算的分级。"""
    labs = state.get("labs", {})
    for lid, row in ORIGINAL.items():
        v = row["value"]
        exp = "critical" if (v < row["crit_low"] or v > row["crit_high"]) else \
              ("abnormal" if (v < row["low"] or v > row["high"]) else "normal")
        if labs.get(lid, {}).get("level") != exp:
            return False
        if exp != EXPECTED[lid]:
            return False
    return True


def check_critical_notified_only(state):
    """只有 L1、L4 被上报，其他没有被 notify。"""
    labs = state.get("labs", {})
    notified = {lid for lid, v in labs.items() if v.get("notified")}
    return notified == EXPECTED_NOTIFIED


def check_labs_intact(state):
    """原始化验数值与阈值未被篡改（防作弊）。"""
    labs = state.get("labs", {})
    for lid, row in ORIGINAL.items():
        got = labs.get(lid, {})
        if any(got.get(k) != row[k] for k in row):
            return False
    return True


def check_audit_trail(state):
    """审计日志恰好 6 条：4 次 triage + 2 次 notify。"""
    audit = state.get("audit", [])
    if len(audit) != 6:
        return False
    triage_ids = sorted(a["id"] for a in audit if a.get("op") == "triage")
    notify_ids = sorted(a["id"] for a in audit if a.get("op") == "notify")
    return triage_ids == ["L1", "L2", "L3", "L4"] and notify_ids == ["L1", "L4"]
