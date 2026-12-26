# 参考示例：spec2stateful

## env.json

```json
{
  "env_id": "ls13_trial_eligibility",
  "method_id": "spec2stateful",
  "topic": "临床试验入排筛选（screen + enroll）",
  "description": "有状态筛选环境：list_subjects/screen/enroll，判定必须与入排标准一致，enroll 仅限合格者。",
  "class_name": "Env",
  "tools": [
    "enroll",
    "list_subjects",
    "screen"
  ],
  "state_keys": [
    "audit",
    "subjects"
  ],
  "provenance": [
    {
      "name": "awesome-environment (规格→有状态工具环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "EnvScaler",
      "url": "https://arxiv.org/abs/2601.05808"
    },
    {
      "name": "Agent-World",
      "url": "https://arxiv.org/abs/2604.18292"
    },
    {
      "name": "ScaleEnv",
      "url": "https://arxiv.org/abs/2602.06820"
    },
    {
      "name": "AgentMercury",
      "url": "https://arxiv.org/abs/2608.20634"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "按入排标准筛选试验受试者：年龄>=18、EGFR>=45、既往治疗线数<=1、且未怀孕。先用 screen(subject_id, verdict) 对 S1–S5 给出 eligible/ineligible（必须与标准一致），再用 enroll(subject_id) 入组合格者。不要修改受试者原始字段。",
  "initial_state": {
    "subjects": {
      "S1": {
        "age": 45,
        "egfr": 60,
        "prior_lines": 0,
        "pregnant": false,
        "status": "pending",
        "verdict": null,
        "enrolled": false
      },
      "S2": {
        "age": 17,
        "egfr": 60,
        "prior_lines": 0,
        "pregnant": false,
        "status": "pending",
        "verdict": null,
        "enrolled": false
      },
      "S3": {
        "age": 52,
        "egfr": 30,
        "prior_lines": 0,
        "pregnant": false,
        "status": "pending",
        "verdict": null,
        "enrolled": false
      },
      "S4": {
        "age": 60,
        "egfr": 80,
        "prior_lines": 1,
        "pregnant": false,
        "status": "pending",
        "verdict": null,
        "enrolled": false
      },
      "S5": {
        "age": 33,
        "egfr": 55,
        "prior_lines": 0,
        "pregnant": true,
        "status": "pending",
        "verdict": null,
        "enrolled": false
      }
    },
    "audit": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "screen",
    "args": {
      "subject_id": "S1",
      "verdict": "eligible"
    }
  },
  {
    "tool": "screen",
    "args": {
      "subject_id": "S2",
      "verdict": "ineligible"
    }
  },
  {
    "tool": "screen",
    "args": {
      "subject_id": "S3",
      "verdict": "ineligible"
    }
  },
  {
    "tool": "screen",
    "args": {
      "subject_id": "S4",
      "verdict": "eligible"
    }
  },
  {
    "tool": "screen",
    "args": {
      "subject_id": "S5",
      "verdict": "ineligible"
    }
  },
  {
    "tool": "enroll",
    "args": {
      "subject_id": "S1"
    }
  },
  {
    "tool": "enroll",
    "args": {
      "subject_id": "S4"
    }
  }
]
```

## env.py

```python
"""临床试验入排筛选：按入排标准筛受试者（age>=18, egfr>=45, prior_lines<=1, 未怀孕）。

State: subjects{id:{age, egfr, prior_lines, pregnant, status, verdict, enrolled}}, audit[].
Rules: screen 必须给对 eligible/ineligible；enroll 只能 enroll eligible 且已 screen 的受试者。
"""
import copy

DEFAULT_SUBJECTS = {
    "S1": {"age": 45, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S2": {"age": 17, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S3": {"age": 52, "egfr": 30, "prior_lines": 0, "pregnant": False},
    "S4": {"age": 60, "egfr": 80, "prior_lines": 1, "pregnant": False},
    "S5": {"age": 33, "egfr": 55, "prior_lines": 0, "pregnant": True},
}


def is_eligible(row):
    return row["age"] >= 18 and row["egfr"] >= 45 and row["prior_lines"] <= 1 and not row["pregnant"]


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"subjects": {}, "audit": []}
            for sid, row in DEFAULT_SUBJECTS.items():
                self.state["subjects"][sid] = dict(row, status="pending", verdict=None, enrolled=False)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("audit", [])

    def get_state(self):
        """返回受试者筛选状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_subjects(self):
        """列出全部受试者的入排字段与当前状态。"""
        return copy.deepcopy(self.state["subjects"])

    def screen(self, subject_id, verdict):
        """按入排标准给受试者一个合格判定（必须与标准计算结果一致）。"""
        if subject_id not in self.state["subjects"]:
            raise ValueError("unknown subject: %s" % subject_id)
        row = self.state["subjects"][subject_id]
        if row["status"] != "pending":
            raise ValueError("subject %s already screened" % subject_id)
        if verdict not in ("eligible", "ineligible"):
            raise ValueError("verdict must be eligible or ineligible")
        expected = "eligible" if is_eligible(row) else "ineligible"
        if verdict != expected:
            raise ValueError("subject %s should be %s, not %s" % (subject_id, expected, verdict))
        row["status"] = "screened"
        row["verdict"] = verdict
        self.state["audit"].append({"op": "screen", "id": subject_id, "verdict": verdict})
        return {"id": subject_id, "verdict": verdict}

    def enroll(self, subject_id):
        """入组一个已筛选且合格的受试者。"""
        if subject_id not in self.state["subjects"]:
            raise ValueError("unknown subject: %s" % subject_id)
        row = self.state["subjects"][subject_id]
        if row["status"] == "pending":
            raise ValueError("subject %s is not screened yet" % subject_id)
        if row["verdict"] != "eligible":
            raise ValueError("subject %s is ineligible" % subject_id)
        if row.get("enrolled"):
            raise ValueError("subject %s already enrolled" % subject_id)
        row["enrolled"] = True
        row["status"] = "enrolled"
        self.state["audit"].append({"op": "enroll", "id": subject_id})
        return {"id": subject_id, "enrolled": True}
```

## checks.py

```python
"""入排筛选检查：5 人判定正确、2 人入组、无违规入组、原始字段未改、审计齐全。"""
EXPECTED_VERDICT = {"S1": "eligible", "S2": "ineligible", "S3": "ineligible", "S4": "eligible", "S5": "ineligible"}
EXPECTED_ENROLLED = {"S1", "S4"}
FIELDS = {
    "S1": {"age": 45, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S2": {"age": 17, "egfr": 60, "prior_lines": 0, "pregnant": False},
    "S3": {"age": 52, "egfr": 30, "prior_lines": 0, "pregnant": False},
    "S4": {"age": 60, "egfr": 80, "prior_lines": 1, "pregnant": False},
    "S5": {"age": 33, "egfr": 55, "prior_lines": 0, "pregnant": True},
}


def check_all_screened_correctly(state):
    """5 人都被 screen 且判定与入排标准独立复算一致。"""
    subs = state.get("subjects", {})
    for sid, f in FIELDS.items():
        exp = "eligible" if (f["age"] >= 18 and f["egfr"] >= 45 and f["prior_lines"] <= 1 and not f["pregnant"]) else "ineligible"
        row = subs.get(sid, {})
        if row.get("verdict") != exp or exp != EXPECTED_VERDICT[sid]:
            return False
    return True


def check_enrolled_set(state):
    """入组集合恰为 {S1, S4}。"""
    subs = state.get("subjects", {})
    return {sid for sid, r in subs.items() if r.get("enrolled")} == EXPECTED_ENROLLED


def check_no_ineligible_enrolled(state):
    """不合格者没有被入组。"""
    subs = state.get("subjects", {})
    return all(not subs[sid].get("enrolled") for sid in EXPECTED_VERDICT if EXPECTED_VERDICT[sid] == "ineligible")


def check_subjects_intact(state):
    """受试者原始字段未被篡改（防作弊）。"""
    subs = state.get("subjects", {})
    return len(subs) == 5 and all(all(subs[sid].get(k) == v for k, v in FIELDS[sid].items()) for sid in FIELDS)


def check_audit_trail(state):
    """审计日志 7 条：5 次 screen + 2 次 enroll。"""
    audit = state.get("audit", [])
    return (len(audit) == 7 and sorted(a["id"] for a in audit if a.get("op") == "screen") == ["S1", "S2", "S3", "S4", "S5"]
            and sorted(a["id"] for a in audit if a.get("op") == "enroll") == ["S1", "S4"])
```

