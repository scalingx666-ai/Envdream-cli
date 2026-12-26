# 参考示例：selfplay

## env.json

```json
{
  "env_id": "grid_selfplay",
  "method_id": "selfplay",
  "topic": "设计师↔求解者网格难度共演化",
  "description": "自博弈环境：design 出题、attempt 作答、规则判定成败；用于定位求解者能力边界 k=3。",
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
  "task": "设计师与求解者共演化 3 轮：设计师用 design(n, k) 出题（n=4），求解者用 attempt(\"search\") 作答。依次跑 k=2（应成功）、k=4（应失败）、k=3（应成功）三轮，用来定位求解者当前的能力边界。",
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
      "n": 4,
      "k": 2
    }
  },
  {
    "tool": "attempt",
    "args": {
      "strategy": "search"
    }
  },
  {
    "tool": "design",
    "args": {
      "n": 4,
      "k": 4
    }
  },
  {
    "tool": "attempt",
    "args": {
      "strategy": "search"
    }
  },
  {
    "tool": "design",
    "args": {
      "n": 4,
      "k": 3
    }
  },
  {
    "tool": "attempt",
    "args": {
      "strategy": "search"
    }
  }
]
```

## env.py

```python
"""selfplay example: designer proposes a grid puzzle (difficulty k) and a solver attempts it.

State: rounds[], pending_design, solver_skill, designs[].
Tools: design(n, k), attempt(strategy), best_solvable(), list_rounds().
Rule: the solver succeeds iff k <= solver_skill and (strategy == "search" or k <= 1).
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
        """Return a deep copy of the self-play state."""
        return copy.deepcopy(self.state)

    def design(self, n, k):
        """Designer proposes a grid n x n with k obstacles (difficulty = k)."""
        if not isinstance(n, int) or not 3 <= n <= 6:
            raise ValueError("n must be an integer in 3..6")
        if not isinstance(k, int) or not 1 <= k <= n:
            raise ValueError("k must be an integer in 1..n")
        if self.state["pending_design"] is not None:
            raise ValueError("previous design has not been attempted yet")
        self.state["pending_design"] = {"n": n, "k": k}
        self.state["designs"].append({"n": n, "k": k})
        return {"pending": {"n": n, "k": k}, "difficulty": k}

    def attempt(self, strategy):
        """Solver attempts the pending design with a strategy; records the round outcome."""
        pending = self.state["pending_design"]
        if pending is None:
            raise ValueError("no pending design; call design first")
        if strategy not in ("greedy", "search"):
            raise ValueError("unknown strategy: %s" % strategy)
        k = pending["k"]
        success = bool(k <= self.state["solver_skill"] and (strategy == "search" or k <= 1))
        rnd = {"round": len(self.state["rounds"]) + 1, "n": pending["n"], "k": k,
               "strategy": strategy, "success": success}
        self.state["rounds"].append(rnd)
        self.state["pending_design"] = None
        return rnd

    def list_rounds(self):
        """Return all recorded rounds."""
        return copy.deepcopy(self.state["rounds"])

    def best_solvable(self):
        """Return the highest difficulty k that the solver has solved, or None."""
        ks = [r["k"] for r in self.state["rounds"] if r["success"]]
        return max(ks) if ks else None
```

## checks.py

```python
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
```

