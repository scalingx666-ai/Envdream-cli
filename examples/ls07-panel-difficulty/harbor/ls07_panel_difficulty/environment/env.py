"""基因位点面板难度校准：调整 panel 难度使模型通过率落入可学习带 [0.3, 0.7]。

State: difficulty, ability, band, rounds[], committed, budget.
pass_rate(d) = round(1/(1+exp(1.2*(d-ability))), 3)（确定性 logistic）。
"""
import copy
import math

DEFAULT = {"difficulty": 1, "ability": 5.0, "band": [0.3, 0.7], "rounds": [], "committed": None, "budget": 4}


def _pass_rate(d, ability):
    return round(1.0 / (1.0 + math.exp(1.2 * (d - ability))), 3)


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("band", [0.3, 0.7])
            self.state.setdefault("rounds", [])
            self.state.setdefault("committed", None)
            self.state.setdefault("budget", 4)

    def get_state(self):
        """返回难度校准状态深拷贝。"""
        return copy.deepcopy(self.state)

    def try_difficulty(self, d):
        """尝试一个 panel 难度（1..10，位点数由难度决定），记录确定性通过率。"""
        if not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 10:
            raise ValueError("difficulty must be an integer in 1..10")
        if len(self.state["rounds"]) >= self.state["budget"]:
            raise ValueError("evaluation budget exhausted (%d rounds)" % self.state["budget"])
        p = _pass_rate(d, self.state["ability"])
        lo, hi = self.state["band"]
        self.state["rounds"].append({"round": len(self.state["rounds"]) + 1, "difficulty": d,
                                     "pass_rate": p, "in_band": lo <= p <= hi})
        self.state["difficulty"] = d
        return {"difficulty": d, "pass_rate": p, "in_band": lo <= p <= hi}

    def commit(self, d):
        """锁定通过率在可学习带内的难度（必须是最后一次尝试的 d）。"""
        if not self.state["rounds"]:
            raise ValueError("no measurements yet; call try_difficulty first")
        last = self.state["rounds"][-1]
        if last["difficulty"] != d:
            raise ValueError("commit must match the last evaluated difficulty (%s)" % last["difficulty"])
        lo, hi = self.state["band"]
        if not lo <= last["pass_rate"] <= hi:
            raise ValueError("pass rate %.3f for d=%d is outside the band %s"
                             % (last["pass_rate"], d, self.state["band"]))
        self.state["committed"] = d
        return {"committed": d, "pass_rate": last["pass_rate"]}

    def summary(self):
        """返回已测轮次、已提交难度与剩余预算。"""
        return {"rounds": copy.deepcopy(self.state["rounds"]), "committed": self.state["committed"],
                "budget_left": self.state["budget"] - len(self.state["rounds"])}
