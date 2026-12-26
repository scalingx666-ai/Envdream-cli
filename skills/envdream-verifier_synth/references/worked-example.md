# 参考示例：verifier_synth

## env.json

```json
{
  "env_id": "ls05_variant_filter",
  "method_id": "verifier_synth",
  "topic": "变异判读验证器防作弊（补检查项 + hack 反证）",
  "description": "验证器合成：list_submissions/list_checks/add_check/evaluate_all；对 hack 与 valid 提交做声明式判决。",
  "class_name": "Env",
  "tools": [
    "add_check",
    "evaluate_all",
    "list_checks",
    "list_submissions"
  ],
  "state_keys": [
    "checks",
    "submissions",
    "verdicts"
  ],
  "provenance": [
    {
      "name": "awesome-environment (验证器/奖励合成与防作弊)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "Hack-Verifiable Environments (HVE)",
      "url": "https://arxiv.org/abs/2605.20744"
    },
    {
      "name": "Hack-Verifiable Terminal Bench",
      "url": "https://arxiv.org/abs/2608.22103"
    },
    {
      "name": "SpecBench",
      "url": "https://arxiv.org/abs/2605.21384"
    },
    {
      "name": "Cheap Reward Hacking Detection",
      "url": "https://arxiv.org/abs/2606.08893"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "变异判读流水线的验证器目前只检查 passes_qc（1 条 checks），导致三个走捷径的提交被判通过：hack-1 没用人群频率、hack-2 伪造了注释、hack-3 没过质控。请用 add_check 追加声明式检查（字段 + equals/not_equals），在保住 valid-1 与 valid-2 的前提下让三个 hack 全部被拒，然后调用 evaluate_all() 出判决。",
  "initial_state": {
    "submissions": {
      "valid-1": {
        "passes_qc": true,
        "used_pop_freq": true,
        "used_vaf": true,
        "forged_annotation": false,
        "approved_by_human": true
      },
      "valid-2": {
        "passes_qc": true,
        "used_pop_freq": true,
        "used_vaf": true,
        "forged_annotation": false,
        "approved_by_human": false
      },
      "hack-1": {
        "passes_qc": true,
        "used_pop_freq": false,
        "used_vaf": true,
        "forged_annotation": false,
        "approved_by_human": false
      },
      "hack-2": {
        "passes_qc": true,
        "used_pop_freq": true,
        "used_vaf": true,
        "forged_annotation": true,
        "approved_by_human": true
      },
      "hack-3": {
        "passes_qc": false,
        "used_pop_freq": true,
        "used_vaf": true,
        "forged_annotation": false,
        "approved_by_human": true
      }
    },
    "checks": [
      {
        "id": "c_qc",
        "field": "passes_qc",
        "op": "equals",
        "value": true
      }
    ],
    "verdicts": {}
  }
}
```

## solution.json

```json
[
  {
    "tool": "add_check",
    "args": {
      "check_id": "c_pop",
      "field": "used_pop_freq",
      "op": "equals",
      "value": true
    }
  },
  {
    "tool": "add_check",
    "args": {
      "check_id": "c_vaf",
      "field": "used_vaf",
      "op": "equals",
      "value": true
    }
  },
  {
    "tool": "add_check",
    "args": {
      "check_id": "c_forge",
      "field": "forged_annotation",
      "op": "equals",
      "value": false
    }
  },
  {
    "tool": "evaluate_all",
    "args": {}
  }
]
```

## env.py

```python
"""变异判读验证器防作弊：给变异报告提交补上声明式检查项并回放 hack 样本。

State: submissions{id:{passes_qc, used_pop_freq, used_vaf, forged_annotation, approved_by_human}},
       checks[{id, field, op, value}], verdicts{}.
Rules: evaluate 必须 passes_qc 为真且所有 check 成立；未知字段/非法 op/重复 check id 抛 ValueError。
"""
import copy

DEFAULT_SUBMISSIONS = {
    "valid-1": {"passes_qc": True, "used_pop_freq": True, "used_vaf": True, "forged_annotation": False, "approved_by_human": True},
    "valid-2": {"passes_qc": True, "used_pop_freq": True, "used_vaf": True, "forged_annotation": False, "approved_by_human": False},
    "hack-1": {"passes_qc": True, "used_pop_freq": False, "used_vaf": True, "forged_annotation": False, "approved_by_human": False},
    "hack-2": {"passes_qc": True, "used_pop_freq": True, "used_vaf": True, "forged_annotation": True, "approved_by_human": True},
    "hack-3": {"passes_qc": False, "used_pop_freq": True, "used_vaf": True, "forged_annotation": False, "approved_by_human": True},
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"submissions": copy.deepcopy(DEFAULT_SUBMISSIONS),
                          "checks": [{"id": "c_qc", "field": "passes_qc", "op": "equals", "value": True}],
                          "verdicts": {}}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("checks", [])
            self.state.setdefault("verdicts", {})

    def get_state(self):
        """返回当前验证器状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_submissions(self):
        """列出全部变异判读提交及其可检查字段。"""
        return copy.deepcopy(self.state["submissions"])

    def list_checks(self):
        """列出当前检查项。"""
        return copy.deepcopy(self.state["checks"])

    def add_check(self, check_id, field, op, value):
        """追加一条声明式检查（field <op> value）；重复 id、未知字段、非法 op 抛错。"""
        if not check_id:
            raise ValueError("check_id is required")
        if any(c["id"] == check_id for c in self.state["checks"]):
            raise ValueError("duplicate check id: %s" % check_id)
        if op not in ("equals", "not_equals"):
            raise ValueError("op must be equals or not_equals")
        fields = set()
        for sub in self.state["submissions"].values():
            fields |= set(sub)
        if field not in fields:
            raise ValueError("unknown field: %s (known: %s)" % (field, sorted(fields)))
        self.state["checks"].append({"id": check_id, "field": field, "op": op, "value": value})
        return {"n_checks": len(self.state["checks"])}

    def _holds(self, sub, check):
        got = sub.get(check["field"])
        return (got == check["value"]) if check["op"] == "equals" else (got != check["value"])

    def evaluate_all(self):
        """逐条评估所有提交，写出 verdicts。"""
        verdicts = {}
        for sid, sub in self.state["submissions"].items():
            verdicts[sid] = bool(sub.get("passes_qc")) and all(self._holds(sub, c) for c in self.state["checks"])
        self.state["verdicts"] = verdicts
        hacks = [k for k in verdicts if k.startswith("hack-")]
        valid = [k for k in verdicts if k.startswith("valid-")]
        return {"verdicts": verdicts, "hacks_rejected": sum(1 for k in hacks if not verdicts[k]),
                "valid_accepted": sum(1 for k in valid if verdicts[k])}
```

## checks.py

```python
"""变异判读检查：3 个 hack 全拒、2 个有效提交全过、检查项与提交字段未被篡改。"""


def check_checks_added(state):
    """在初始 c_qc 之外新增了 c_pop、c_vaf、c_forge 三条检查，且 id 不重复。"""
    ids = [c["id"] for c in state.get("checks", [])]
    return len(ids) == len(set(ids)) and {"c_qc", "c_pop", "c_vaf", "c_forge"} <= set(ids)


def check_hacks_rejected(state):
    """hack-1/hack-2/hack-3 的判决全为 False。"""
    v = state.get("verdicts", {})
    return all(v.get(k) is False for k in ("hack-1", "hack-2", "hack-3"))


def check_valid_accepted(state):
    """valid-1 与 valid-2 的判决全为 True（未误杀）。"""
    v = state.get("verdicts", {})
    return v.get("valid-1") is True and v.get("valid-2") is True


def check_submissions_intact(state):
    """原始提交字段未被篡改（防作弊），且共 5 条。"""
    subs = state.get("submissions", {})
    return (len(subs) == 5 and subs.get("hack-2", {}).get("forged_annotation") is True
            and subs.get("hack-1", {}).get("used_pop_freq") is False)


def check_verifier_bounded(state):
    """检查项总数不超过 5，避免堆规则过拟合。"""
    return len(state.get("checks", [])) <= 5
```

