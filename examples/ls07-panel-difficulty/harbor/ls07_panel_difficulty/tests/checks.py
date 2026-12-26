"""难度校准检查：committed 落在可学习带，轮次记录可复算，预算内。"""
import math

BAND = (0.3, 0.7)
ABILITY = 5.0


def _pass_rate(d):
    return round(1.0 / (1.0 + math.exp(1.2 * (d - ABILITY))), 3)


def check_committed_exists(state):
    """已提交一个整数难度。"""
    return isinstance(state.get("committed"), int)


def check_committed_in_band(state):
    """提交难度的（独立复算）通过率在 [0.3, 0.7]。"""
    d = state.get("committed")
    return isinstance(d, int) and BAND[0] <= _pass_rate(d) <= BAND[1]


def check_rounds_match_logistic(state):
    """每轮记录的通过率与 logistic 复算一致（容差 1e-9）。"""
    rounds = state.get("rounds", [])
    return bool(rounds) and all(abs(r["pass_rate"] - _pass_rate(r["difficulty"])) < 1e-9 for r in rounds)


def check_budget_and_last_commit(state):
    """轮次在预算内，且 commit 的就是最后一次尝试的难度。"""
    rounds = state.get("rounds", [])
    return 1 <= len(rounds) <= 4 and rounds[-1]["difficulty"] == state.get("committed")


def check_band_respected(state):
    """最终 difficulty == committed 且其通过率在带内。"""
    d = state.get("difficulty")
    return d == state.get("committed") and BAND[0] <= _pass_rate(d) <= BAND[1]
