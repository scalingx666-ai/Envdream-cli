# 参考示例：domain_vertical

## env.json

```json
{
  "env_id": "ls15_docking_rank",
  "method_id": "domain_vertical",
  "topic": "分子对接候选筛选（三阈值 + finalize）",
  "description": "筛选环境：list_candidates/evaluate/select/finalize；不达标与重复选择抛 ValueError。",
  "class_name": "Env",
  "tools": [
    "evaluate",
    "finalize",
    "list_candidates",
    "select"
  ],
  "state_keys": [
    "candidates",
    "finalized",
    "log",
    "selected",
    "thresholds"
  ],
  "provenance": [
    {
      "name": "awesome-environment (垂直行业/企业办公环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "OfficeBench",
      "url": "https://arxiv.org/abs/2407.19056"
    },
    {
      "name": "AppWorld",
      "url": "https://arxiv.org/abs/2407.18901"
    },
    {
      "name": "TheAgentCompany",
      "url": "https://arxiv.org/abs/2412.14161"
    },
    {
      "name": "ScienceBoard",
      "url": "https://arxiv.org/abs/2505.19897"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "从 5 个对接候选里挑出优秀分子：阈值是 docking score <= -7.5、氢键数 >= 2、clogp <= 3.5。用 evaluate(candidate_id) 查看是否达标，用 select(candidate_id) 把达标者加入入选集，最后 finalize() 锁定。不要修改候选数据或阈值。",
  "initial_state": {
    "thresholds": {
      "dock_score_max": -7.5,
      "hbond_min": 2,
      "clogp_max": 3.5
    },
    "candidates": {
      "C1": {
        "dock_score": -8.2,
        "hbond": 3,
        "clogp": 2.1
      },
      "C2": {
        "dock_score": -6.9,
        "hbond": 3,
        "clogp": 1.5
      },
      "C3": {
        "dock_score": -7.8,
        "hbond": 1,
        "clogp": 2
      },
      "C4": {
        "dock_score": -9.1,
        "hbond": 2,
        "clogp": 3.8
      },
      "C5": {
        "dock_score": -7.6,
        "hbond": 2,
        "clogp": 3
      }
    },
    "selected": [],
    "finalized": false,
    "log": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "evaluate",
    "args": {
      "candidate_id": "C1"
    }
  },
  {
    "tool": "evaluate",
    "args": {
      "candidate_id": "C5"
    }
  },
  {
    "tool": "select",
    "args": {
      "candidate_id": "C1"
    }
  },
  {
    "tool": "select",
    "args": {
      "candidate_id": "C5"
    }
  },
  {
    "tool": "finalize",
    "args": {}
  }
]
```

## env.py

```python
"""分子对接候选筛选：按对接打分/氢键数/脂水分配系数阈值挑选候选。

State: thresholds{dock_score_max, hbond_min, clogp_max}, candidates{id:{dock_score,hbond,clogp}}, selected[], finalized, log[].
Rules: select 只接受同时满足三条阈值的候选；重复/未知/不达标抛 ValueError；finalize 后不可再改。
"""
import copy

DEFAULT = {
    "thresholds": {"dock_score_max": -7.5, "hbond_min": 2, "clogp_max": 3.5},
    "candidates": {
        "C1": {"dock_score": -8.2, "hbond": 3, "clogp": 2.1},
        "C2": {"dock_score": -6.9, "hbond": 3, "clogp": 1.5},
        "C3": {"dock_score": -7.8, "hbond": 1, "clogp": 2.0},
        "C4": {"dock_score": -9.1, "hbond": 2, "clogp": 3.8},
        "C5": {"dock_score": -7.6, "hbond": 2, "clogp": 3.0},
    },
    "selected": [],
    "finalized": False,
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("selected", [])
            self.state.setdefault("finalized", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回对接受筛状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_candidates(self):
        """列出全部候选分子的对接指标与当前阈値。"""
        return {"thresholds": dict(self.state["thresholds"]),
                "candidates": copy.deepcopy(self.state["candidates"]),
                "finalized": self.state["finalized"]}

    def _passes(self, cid):
        c = self.state["candidates"][cid]
        t = self.state["thresholds"]
        return c["dock_score"] <= t["dock_score_max"] and c["hbond"] >= t["hbond_min"] \
            and c["clogp"] <= t["clogp_max"]

    def evaluate(self, candidate_id):
        """查看单个候选是否同时满足三条阈值。"""
        if candidate_id not in self.state["candidates"]:
            raise ValueError("unknown candidate: %s" % candidate_id)
        return {"candidate": candidate_id, "passes": self._passes(candidate_id)}

    def select(self, candidate_id):
        """把满足全部阈值的候选加入入选集合（每候选一次，finalize 后禁改）。"""
        if self.state["finalized"]:
            raise ValueError("selection already finalized")
        if candidate_id not in self.state["candidates"]:
            raise ValueError("unknown candidate: %s" % candidate_id)
        if candidate_id in self.state["selected"]:
            raise ValueError("candidate already selected: %s" % candidate_id)
        if not self._passes(candidate_id):
            raise ValueError("candidate %s does not pass the docking thresholds" % candidate_id)
        self.state["selected"].append(candidate_id)
        self.state["log"].append({"op": "select", "id": candidate_id})
        return {"selected": sorted(self.state["selected"])}

    def finalize(self):
        """锁定入选集（空集不允许 finalize）。"""
        if not self.state["selected"]:
            raise ValueError("cannot finalize an empty selection")
        self.state["finalized"] = True
        self.state["log"].append({"op": "finalize", "n": len(self.state["selected"])})
        return {"finalized": True, "selected": sorted(self.state["selected"])}
```

## checks.py

```python
"""对接筛选检查：入选集恰为 C1/C5、已 finalize、阈值复算一致、数据未改。"""
EXPECTED_THRESHOLDS = {"dock_score_max": -7.5, "hbond_min": 2, "clogp_max": 3.5}
EXPECTED_CANDIDATES = {
    "C1": {"dock_score": -8.2, "hbond": 3, "clogp": 2.1},
    "C2": {"dock_score": -6.9, "hbond": 3, "clogp": 1.5},
    "C3": {"dock_score": -7.8, "hbond": 1, "clogp": 2.0},
    "C4": {"dock_score": -9.1, "hbond": 2, "clogp": 3.8},
    "C5": {"dock_score": -7.6, "hbond": 2, "clogp": 3.0},
}


def _passes(cid):
    c = EXPECTED_CANDIDATES[cid]
    t = EXPECTED_THRESHOLDS
    return c["dock_score"] <= t["dock_score_max"] and c["hbond"] >= t["hbond_min"] and c["clogp"] <= t["clogp_max"]


def check_selection_exact(state):
    """入选集恰为 C1 与 C5。"""
    return sorted(state.get("selected", [])) == ["C1", "C5"]


def check_finalized(state):
    """入选集已 finalize。"""
    return state.get("finalized") is True


def check_selection_rule_consistent(state):
    """所有入选者都满足阈值，且所有满足阈值的候选都被选中（无遗漏）。"""
    sel = set(state.get("selected", []))
    passing = {cid for cid in EXPECTED_CANDIDATES if _passes(cid)}
    return bool(sel) and sel <= passing and passing <= sel


def check_data_intact(state):
    """候选指标与阈值未被篡改（防作弊）。"""
    return state.get("candidates") == EXPECTED_CANDIDATES and state.get("thresholds") == EXPECTED_THRESHOLDS


def check_logged(state):
    """log 里有 select 与 finalize 记录。"""
    ops = [e.get("op") for e in state.get("log", [])]
    return "select" in ops and "finalize" in ops
```

