"""Checks for difficulty_adapt: committed difficulty is calibrated into the learnable band."""
import math

BAND = (0.3, 0.7)
ABILITY = 5.0


def _pass_rate(d):
    return round(1.0 / (1.0 + math.exp(1.2 * (d - ABILITY))), 3)


def check_committed_exists(state):
    """已经提交了一个难度值。"""
    return isinstance(state.get("committed"), int)


def check_committed_in_band(state):
    """被提交难度的（独立复算）通过率落在 [0.3, 0.7]。"""
    d = state.get("committed")
    if not isinstance(d, int):
        return False
    return BAND[0] <= _pass_rate(d) <= BAND[1]


def check_rounds_match_logistic(state):
    """记录里的每轮通过率都能由 logistic 曲线复算出来。"""
    rounds = state.get("rounds", [])
    if not rounds:
        return False
    return all(abs(r["pass_rate"] - _pass_rate(r["difficulty"])) < 1e-9 for r in rounds)


def check_budget_and_last_commit(state):
    """尝试次数在 4 次预算内，且提交值等于最后一次尝试的难度。"""
    rounds = state.get("rounds", [])
    return 1 <= len(rounds) <= 4 and rounds[-1]["difficulty"] == state.get("committed")


def check_band_respected(state):
    """最终 difficulty 字段与 committed 一致且在可学习带内。"""
    d = state.get("difficulty")
    return d == state.get("committed") and BAND[0] <= _pass_rate(d) <= BAND[1]
