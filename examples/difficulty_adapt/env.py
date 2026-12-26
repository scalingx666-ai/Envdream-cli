"""difficulty_adapt example: calibrate a task difficulty so the pass rate lands in the learnable band.

State: difficulty, ability, band[lo,hi], rounds[], committed, budget.
Tools: try_difficulty(d), commit(d), summary().
pass_rate(d) = round(1 / (1 + exp(1.2 * (d - ability))), 3) -- deterministic logistic curve.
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
        """Return a deep copy of the calibration state."""
        return copy.deepcopy(self.state)

    def try_difficulty(self, d):
        """Evaluate one difficulty level (1..10) and record its deterministic pass rate."""
        if not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 10:
            raise ValueError("difficulty must be an integer in 1..10")
        if len(self.state["rounds"]) >= self.state["budget"]:
            raise ValueError("evaluation budget exhausted (%d rounds)" % self.state["budget"])
        p = _pass_rate(d, self.state["ability"])
        lo, hi = self.state["band"]
        in_band = lo <= p <= hi
        self.state["rounds"].append({"round": len(self.state["rounds"]) + 1, "difficulty": d,
                                     "pass_rate": p, "in_band": in_band})
        self.state["difficulty"] = d
        return {"difficulty": d, "pass_rate": p, "in_band": in_band}

    def commit(self, d):
        """Lock in a difficulty whose measured pass rate lies in the target band."""
        if not self.state["rounds"]:
            raise ValueError("no measurements yet; call try_difficulty first")
        last = self.state["rounds"][-1]
        if last["difficulty"] != d:
            raise ValueError("commit must match the last evaluated difficulty (%s)" % last["difficulty"])
        lo, hi = self.state["band"]
        if not lo <= last["pass_rate"] <= hi:
            raise ValueError("pass rate %.3f for d=%d is outside the band %s" % (last["pass_rate"], d, self.state["band"]))
        self.state["committed"] = d
        return {"committed": d, "pass_rate": last["pass_rate"]}

    def summary(self):
        """Return rounds, committed difficulty and remaining budget."""
        return {"rounds": copy.deepcopy(self.state["rounds"]), "committed": self.state["committed"],
                "budget_left": self.state["budget"] - len(self.state["rounds"])}
