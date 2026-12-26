# 参考示例：difficulty_adapt

## env.json

```json
{
  "env_id": "ls07_panel_difficulty",
  "method_id": "difficulty_adapt",
  "topic": "基因面板难度校准（通过率入带）",
  "description": "难度自适应：try_difficulty 记录确定性 logistic 通过率，commit 校验 brain band 与最后一次尝试一致。",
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
  "task": "把基因位点面板的难度校准到模型的可学习带：通过率需落在 [0.3, 0.7]。用 try_difficulty(d) 依次试 d=3、d=7、d=5，然后 commit(5) 锁定；最多只能试 4 次。",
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
    "note": "panel calibration round"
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
```

## checks.py

```python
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
```

