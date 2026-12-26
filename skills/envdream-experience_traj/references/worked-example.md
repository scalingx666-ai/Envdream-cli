# 参考示例：experience_traj

## env.json

```json
{
  "env_id": "ls06_fastq_qc_pipeline",
  "method_id": "experience_traj",
  "topic": "测序质控流水线（有序轨迹 + 回执）",
  "description": "轨迹合成环境：observe/act/summary；按前置条件图约束顺序，markdup 产生回执。",
  "class_name": "Env",
  "tools": [
    "act",
    "observe",
    "summary"
  ],
  "state_keys": [
    "completed",
    "notes",
    "prereqs",
    "receipt",
    "trajectory"
  ],
  "provenance": [
    {
      "name": "awesome-environment (经验/交互轨迹合成)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "AgentTrek",
      "url": "https://arxiv.org/abs/2412.09605"
    },
    {
      "name": "AgentSynth",
      "url": "https://github.com/sunblaze-ucb/AgentSynth"
    },
    {
      "name": "ASTRA",
      "url": "https://arxiv.org/abs/2601.21558"
    },
    {
      "name": "Trajectory2Gym",
      "url": "https://arxiv.org/abs/2610.33568"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "按测序质控流水线的合法顺序完成全部五个步骤：fastqc → trim → align → markdup → multiqc。每一步都要用 act(step) 执行，不得跳步或乱序；markdup 完成后应签发回执 QC-R-1001。",
  "initial_state": {
    "prereqs": {
      "fastqc": [],
      "trim": [
        "fastqc"
      ],
      "align": [
        "trim"
      ],
      "markdup": [
        "align"
      ],
      "multiqc": [
        "markdup"
      ]
    },
    "completed": [],
    "trajectory": [],
    "receipt": null,
    "notes": [
      "run started by pipeline driver"
    ]
  }
}
```

## solution.json

```json
[
  {
    "tool": "act",
    "args": {
      "step": "fastqc"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "trim"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "align"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "markdup"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "multiqc"
    }
  }
]
```

## env.py

```python
"""测序质控流水线：按合法顺序执行 FASTQ→FastQC→Trim→Align→MarkDup。

State: prereqs{step:[所需前置]}, completed[], trajectory[], receipt, notes[].
Rules: 未知步骤、重复步骤、前置未满足 → ValueError；receipt 只在 markdup 产生。
"""
import copy

DEFAULT_PREREQS = {"fastqc": [], "trim": ["fastqc"], "align": ["trim"],
                   "markdup": ["align"], "multiqc": ["markdup"]}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"prereqs": copy.deepcopy(DEFAULT_PREREQS), "completed": [],
                          "trajectory": [], "receipt": None, "notes": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("prereqs", copy.deepcopy(DEFAULT_PREREQS))
            self.state.setdefault("completed", [])
            self.state.setdefault("trajectory", [])
            self.state.setdefault("receipt", None)
            self.state.setdefault("notes", [])

    def get_state(self):
        """返回流水线状态深拷贝。"""
        return copy.deepcopy(self.state)

    def observe(self):
        """返回已完成步骤、当前可执行步骤与剩余步骤。"""
        done = set(self.state["completed"])
        allowed = [s for s, req in self.state["prereqs"].items()
                   if s not in done and all(r in done for r in req)]
        return {"completed": list(self.state["completed"]), "allowed_next": allowed,
                "remaining": [s for s in self.state["prereqs"] if s not in done]}

    def act(self, step):
        """执行一个步骤（前置必须都已完成、且不能重复）。"""
        if step not in self.state["prereqs"]:
            raise ValueError("unknown step: %s" % step)
        if step in self.state["completed"]:
            raise ValueError("step already completed: %s" % step)
        missing = [r for r in self.state["prereqs"][step] if r not in self.state["completed"]]
        if missing:
            raise ValueError("step %s is out of order; missing prerequisites: %s" % (step, missing))
        self.state["completed"].append(step)
        self.state["trajectory"].append({"index": len(self.state["trajectory"]) + 1, "action": step, "result": "ok"})
        out = {"step": step, "completed": list(self.state["completed"])}
        if step == "markdup":
            self.state["receipt"] = "QC-R-1001"
            out["receipt"] = self.state["receipt"]
        return out

    def summary(self):
        """返回已完成步骤、回执号与轨迹长度。"""
        return {"completed": list(self.state["completed"]), "receipt": self.state["receipt"],
                "trajectory_len": len(self.state["trajectory"])}
```

## checks.py

```python
"""测序质控流水线检查：完整有序执行、轨迹与回执一致、不可乱序。"""
VALID = ["fastqc", "trim", "align", "markdup", "multiqc"]


def check_all_steps_completed(state):
    """五个步骤按合法顺序全部完成。"""
    return state.get("completed") == VALID


def check_trajectory_logged(state):
    """轨迹 5 步、index 连续、action 与 VALID 一致、result 都是 ok。"""
    tr = state.get("trajectory", [])
    return (len(tr) == 5 and [t.get("index") for t in tr] == [1, 2, 3, 4, 5]
            and [t.get("action") for t in tr] == VALID
            and all(t.get("result") == "ok" for t in tr))


def check_receipt_issued(state):
    """markdup 步骤签发了回执 QC-R-1001。"""
    return state.get("receipt") == "QC-R-1001"


def check_no_duplicates_or_unknown(state):
    """completed 无重复且都在合法步骤集合内。"""
    done = state.get("completed", [])
    return len(done) == len(set(done)) and set(done) <= set(VALID)


def check_trajectory_matches_completed(state):
    """轨迹与 completed 严格一致（不能绕过 act 改状态）。"""
    return [t.get("action") for t in state.get("trajectory", [])] == state.get("completed")
```

