# 参考示例：difficulty_adapt

## env.json

```json
{
  "env_id": "difficulty_calibration",
  "method_id": "difficulty_adapt",
  "topic": "难度校准：把通过率调进可学习带",
  "description": "难度自适应：try_difficulty 记录确定性 logistic 通过率，commit 要求通过率落在 [0.3,0.7]，预算 4 次。",
  "class_name": "Env",
  "tools": [
    "commit",
    "summary",
    "try_difficulty"
  ],
  "state_keys": [
    "ability",
    "band",
    "budget",
    "committed",
    "difficulty",
    "rounds"
  ],
  "provenance": [
    {
      "name": "awesome-environment (难度自适应/能力边界校准)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "RLVE (Adaptive Verifiable Environments)",
      "url": "https://arxiv.org/abs/2511.07317"
    },
    {
      "name": "GenEnv",
      "url": "https://arxiv.org/abs/2512.19682"
    },
    {
      "name": "Easy2Hard-Bench: Standardized Difficulty Labels",
      "url": "https://arxiv.org/abs/2409.18433"
    },
    {
      "name": "Predicting Task Difficulty Without Rollouts",
      "url": "https://arxiv.org/abs/2608.05797"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "把这道任务的难度校准到能力边界：通过率之和 aim 在 [0.3, 0.7] 可学习带内。用 try_difficulty(d) 依次试 d=3、d=7、d=5，然后 commit(5) 锁定。最多只能试 4 次。",
  "initial_state": {
    "difficulty": 1,
    "ability": 5,
    "band": [
      0.3,
      0.7
    ],
    "rounds": [],
    "committed": null,
    "budget": 4,
    "note": "calibration round"
  }
}
```

## solution.json

```json
[
  {
    "tool": "try_difficulty",
    "args": {
      "d": 3
    }
  },
  {
    "tool": "try_difficulty",
    "args": {
      "d": 7
    }
  },
  {
    "tool": "try_difficulty",
    "args": {
      "d": 5
    }
  },
  {
    "tool": "commit",
    "args": {
      "d": 5
    }
  }
]
```

## env.py

```python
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
```

## checks.py

```python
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
```

