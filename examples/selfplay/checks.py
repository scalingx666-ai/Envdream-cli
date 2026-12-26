"""Checks for selfplay: three closed design→attempt rounds, outcomes match the rule, k hits the frontier."""
SKILL = 3


def check_three_rounds_closed(state):
    """跑满 3 轮且没有遗留的待求解设计。"""
    return len(state.get("rounds", [])) == 3 and state.get("pending_design") is None


def check_outcomes_match_rule(state):
    """每轮的 success 与规则一致：k<=3 且 (search 或 k<=1)。"""
    for r in state.get("rounds", []):
        expected = bool(r["k"] <= SKILL and (r["strategy"] == "search" or r["k"] <= 1))
        if r["success"] is not expected:
            return False
    return True


def check_difficulty_progression(state):
    """出现过 k=2 成功、k=4 失败、随后 k=3 成功。"""
    rounds = state.get("rounds", [])
    if len(rounds) != 3:
        return False
    ks = [r["k"] for r in rounds]
    ss = [r["success"] for r in rounds]
    return ks == [2, 4, 3] and ss == [True, False, True]


def check_best_solvable_is_frontier(state):
    """找到的最高可解难度恰好是 3（能力边界）。"""
    ks = [r["k"] for r in state.get("rounds", []) if r["success"]]
    return bool(ks) and max(ks) == 3 and all(r["k"] <= 3 for r in state.get("rounds", []) if r["success"])


def check_designs_and_rounds_aligned(state):
    """每次设计都对应一轮求解（设计数=轮数）。"""
    return len(state.get("designs", [])) == len(state.get("rounds", []))
