# 参考示例：selfplay

## env.json

```json
{
  "env_id": "ls11_dose_selfplay",
  "method_id": "selfplay",
  "topic": "剂量反应建模自博弈（设计师↔PK 模型）",
  "description": "自博弈环境：design 出题/attempt 作答，规则判定成败，3 轮定可解边界为 3。",
  "class_name": "Env",
  "tools": [
    "attempt",
    "best_solvable",
    "design",
    "list_rounds"
  ],
  "state_keys": [
    "designs",
    "pending_design",
    "rounds",
    "solver_skill"
  ],
  "provenance": [
    {
      "name": "awesome-environment (设计师↔求解者自博弈)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "SPADE",
      "url": "https://arxiv.org/abs/2608.19197"
    },
    {
      "name": "GenEnv",
      "url": "https://arxiv.org/abs/2512.19682"
    },
    {
      "name": "Self-Play SWE-RL (SSR)",
      "url": "https://arxiv.org/abs/2512.18552"
    },
    {
      "name": "EAU (Environment-Agent-User Co-evolution)",
      "url": "https://arxiv.org/abs/2610.16523"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "让设计师与 PK 模型共演化 3 轮：用 design(dose_index) 出题、用 attempt(model) 作答（model 用 pk_model）。依次跑剂量档 2（应成功）、4（应失败）、3（应成功），用来定位模型当前的可解边界。",
  "initial_state": {
    "rounds": [],
    "pending_design": null,
    "designs": [],
    "solver_skill": 3,
    "note": "solver skill fixed at 3"
  }
}
```

## solution.json

```json
[
  {
    "tool": "design",
    "args": {
      "dose_index": 2
    }
  },
  {
    "tool": "attempt",
    "args": {
      "model": "pk_model"
    }
  },
  {
    "tool": "design",
    "args": {
      "dose_index": 4
    }
  },
  {
    "tool": "attempt",
    "args": {
      "model": "pk_model"
    }
  },
  {
    "tool": "design",
    "args": {
      "dose_index": 3
    }
  },
  {
    "tool": "attempt",
    "args": {
      "model": "pk_model"
    }
  }
]
```

## env.py

```python
"""剂量反应建模自博弈：设计师选剂量档位，PK 模型作答，定位当前可解边界。

State: rounds[], pending_design, designs[], solver_skill(=3).
Rule: success = dose_index <= solver_skill and (model == "pk_model" or dose_index <= 1).
"""
import copy


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"rounds": [], "pending_design": None, "designs": [], "solver_skill": 3}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("rounds", [])
            self.state.setdefault("pending_design", None)
            self.state.setdefault("designs", [])
            self.state.setdefault("solver_skill", 3)

    def get_state(self):
        """返回自博弈状态深拷贝。"""
        return copy.deepcopy(self.state)

    def design(self, dose_index):
        """设计师给出一个剂量档位（1..5），难度随档位上升。"""
        if not isinstance(dose_index, int) or isinstance(dose_index, bool) or not 1 <= dose_index <= 5:
            raise ValueError("dose_index must be an integer in 1..5")
        if self.state["pending_design"] is not None:
            raise ValueError("previous design has not been attempted yet")
        self.state["pending_design"] = {"dose_index": dose_index}
        self.state["designs"].append({"dose_index": dose_index})
        return {"pending": {"dose_index": dose_index}}

    def attempt(self, model):
        """模型作答：model 取 pk_model / emax_model，按规则判定是否成功。"""
        pending = self.state["pending_design"]
        if pending is None:
            raise ValueError("no pending design; call design first")
        if model not in ("pk_model", "emax_model"):
            raise ValueError("unknown model: %s" % model)
        k = pending["dose_index"]
        success = bool(k <= self.state["solver_skill"] and (model == "pk_model" or k <= 1))
        rnd = {"round": len(self.state["rounds"]) + 1, "dose_index": k, "model": model, "success": success}
        self.state["rounds"].append(rnd)
        self.state["pending_design"] = None
        return rnd

    def list_rounds(self):
        """返回全部轮次记录。"""
        return copy.deepcopy(self.state["rounds"])

    def best_solvable(self):
        """返回已成功解出的最高剂量档位（无则 None）。"""
        ks = [r["dose_index"] for r in self.state["rounds"] if r["success"]]
        return max(ks) if ks else None
```

## checks.py

```python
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
```

