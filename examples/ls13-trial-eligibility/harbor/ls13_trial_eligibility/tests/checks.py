"""入排筛选检查：5 人判定正确、2 人入组、无违规入组、原始字段未改、审计齐全。"""
EXPECTED_VERDICT = {"S1": "eligible", "S2": "ineligible", "S3": "ineligible", "S4": "eligible", "S5": "ineligible"}
EXPECTED_ENROLLED = {"S1", "S4"}
FIELDS = {
    "S1": {"age": 45, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S2": {"age": 17, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S3": {"age": 52, "egfr": 30, "prior_lines": 0, "pregnant": False},
    "S4": {"age": 60, "egfr": 80, "prior_lines": 1, "pregnant": False},
    "S5": {"age": 33, "egfr": 55, "prior_lines": 0, "pregnant": True},
}


def check_all_screened_correctly(state):
    """5 人都被 screen 且判定与入排标准独立复算一致。"""
    subs = state.get("subjects", {})
    for sid, f in FIELDS.items():
        exp = "eligible" if (f["age"] >= 18 and f["egfr"] >= 45 and f["prior_lines"] <= 1 and not f["pregnant"]) else "ineligible"
        row = subs.get(sid, {})
        if row.get("verdict") != exp or exp != EXPECTED_VERDICT[sid]:
            return False
    return True


def check_enrolled_set(state):
    """入组集合恰为 {S1, S4}。"""
    subs = state.get("subjects", {})
    return {sid for sid, r in subs.items() if r.get("enrolled")} == EXPECTED_ENROLLED


def check_no_ineligible_enrolled(state):
    """不合格者没有被入组。"""
    subs = state.get("subjects", {})
    return all(not subs[sid].get("enrolled") for sid in EXPECTED_VERDICT if EXPECTED_VERDICT[sid] == "ineligible")


def check_subjects_intact(state):
    """受试者原始字段未被篡改（防作弊）。"""
    subs = state.get("subjects", {})
    return len(subs) == 5 and all(all(subs[sid].get(k) == v for k, v in FIELDS[sid].items()) for sid in FIELDS)


def check_audit_trail(state):
    """审计日志 7 条：5 次 screen + 2 次 enroll。"""
    audit = state.get("audit", [])
    return (len(audit) == 7 and sorted(a["id"] for a in audit if a.get("op") == "screen") == ["S1", "S2", "S3", "S4", "S5"]
            and sorted(a["id"] for a in audit if a.get("op") == "enroll") == ["S1", "S4"])
