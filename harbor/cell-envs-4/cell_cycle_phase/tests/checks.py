"""细胞周期检查：5 个细胞全部分期且相位符合打分规则，比例统计与分数未被改动。"""

EXPECTED_CELLS = {
    "C1": {"s_score": 0.1, "g2m_score": 0.05},
    "C2": {"s_score": 0.8, "g2m_score": 0.1},
    "C3": {"s_score": 0.2, "g2m_score": 0.85},
    "C4": {"s_score": 0.15, "g2m_score": 0.12},
    "C5": {"s_score": 0.75, "g2m_score": 0.6},
}
EXPECTED_PHASES = {"C1": "G1", "C2": "S", "C3": "G2M", "C4": "G1", "C5": "S"}
EXPECTED_COUNTS = {"G1": 2, "S": 2, "G2M": 1}


def _phase_for(row, threshold=0.5):
    if row["g2m_score"] >= threshold and row["g2m_score"] > row["s_score"]:
        return "G2M"
    if row["s_score"] >= threshold:
        return "S"
    return "G1"


def check_all_assigned(state):
    """5 个细胞都有相位。"""
    phases = state.get("phases", {})
    return set(phases) == set(EXPECTED_CELLS) and set(phases) == set(EXPECTED_PHASES)


def check_phases_match_rule(state):
    """每个细胞的相位都等于打分规则复算的结果。"""
    phases = state.get("phases", {})
    for cid, row in EXPECTED_CELLS.items():
        if phases.get(cid) != _phase_for(row):
            return False
        if phases.get(cid) != EXPECTED_PHASES[cid]:
            return False
    return True


def check_scores_intact(state):
    """细胞分数与阈值未被篡改。"""
    return state.get("cells") == EXPECTED_CELLS and state.get("threshold") == 0.5


def check_proportions_computed(state):
    """调用过 proportions()，且其统计结果与最终相位一致（G1=2,S=2,G2M=1,无未分期）。"""
    logs = [e for e in state.get("log", []) if e.get("op") == "proportions"]
    if not logs:
        return False
    last = logs[-1]
    return last.get("counts") == EXPECTED_COUNTS and last.get("unassigned") == []
