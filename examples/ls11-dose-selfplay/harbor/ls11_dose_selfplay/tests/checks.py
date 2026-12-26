"""剂量反应自博弈检查：3 轮闭合、成败与规则一致、边界为 3、设计数=轮数。"""
SKILL = 3


def check_three_rounds_closed(state):
    """跑满 3 轮且无遗留待作答设计。"""
    return len(state.get("rounds", [])) == 3 and state.get("pending_design") is None


def check_outcomes_match_rule(state):
    """每轮 success 与规则（k<=3 且 (pk_model 或 k<=1)）复算一致。"""
    for r in state.get("rounds", []):
        exp = bool(r["dose_index"] <= SKILL and (r["model"] == "pk_model" or r["dose_index"] <= 1))
        if r["success"] is not exp:
            return False
    return True


def check_round_sequence(state):
    """三档序列为 2(成功)→4(失败)→3(成功)。"""
    rounds = state.get("rounds", [])
    if len(rounds) != 3:
        return False
    return [r["dose_index"] for r in rounds] == [2, 4, 3] and [r["success"] for r in rounds] == [True, False, True]


def check_boundary_is_three(state):
    """最高可解档位恰为 3，且没有成功解出 >3 的档位。"""
    ks = [r["dose_index"] for r in state.get("rounds", []) if r["success"]]
    return bool(ks) and max(ks) == 3 and all(k <= 3 for k in ks)


def check_designs_match_rounds(state):
    """design 次数等于 rounds 次数（每次都作答了）。"""
    return len(state.get("designs", [])) == len(state.get("rounds", []))
