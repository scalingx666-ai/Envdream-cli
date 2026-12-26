# 参考示例：experience_traj

## env.json

```json
{
  "env_id": "passport_renewal_flow",
  "method_id": "experience_traj",
  "topic": "护照换发流程轨迹合成",
  "description": "前置条件图驱动的流程环境：observe 看可执行步骤、act 按前置约束推进并记录轨迹，payment 签发回执。",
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
  "task": "按护照换发的合法流程完成全部四个步骤：填表 form → 拍照 photo → 预约 appointment → 付款 payment。每一步都必须在工具里执行（不得跳步或乱序），付款后应拿到回执 R-1001。",
  "initial_state": {
    "prereqs": {
      "form": [],
      "photo": [
        "form"
      ],
      "appointment": [
        "photo"
      ],
      "payment": [
        "appointment"
      ]
    },
    "completed": [],
    "trajectory": [],
    "receipt": null,
    "notes": [
      "case opened by agent"
    ]
  }
}
```

## solution.json

```json
[
  {
    "tool": "observe",
    "args": {}
  },
  {
    "tool": "act",
    "args": {
      "step": "form"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "photo"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "appointment"
    }
  },
  {
    "tool": "act",
    "args": {
      "step": "payment"
    }
  }
]
```

## env.py

```python
"""experience_traj example: execute a strictly ordered passport-renewal procedure and log the trajectory.

State: prereqs{step: [required steps]}, completed[], trajectory[], receipt, notes[].
Tools: observe(), act(step), summary().
act() enforces the precondition graph: unknown step, duplicate step or violated prerequisite raises.
"""
import copy

DEFAULT_PREREQS = {"form": [], "photo": ["form"], "appointment": ["photo"], "payment": ["appointment"]}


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
        """Return a deep copy of the procedure state."""
        return copy.deepcopy(self.state)

    def observe(self):
        """Return the prerequisites and the steps that are legal right now."""
        done = set(self.state["completed"])
        allowed = [s for s, req in self.state["prereqs"].items()
                   if s not in done and all(r in done for r in req)]
        return {"completed": list(self.state["completed"]), "allowed_next": allowed,
                "remaining": [s for s in self.state["prereqs"] if s not in done]}

    def act(self, step):
        """Perform one step of the procedure if and only if its prerequisites are done."""
        prereqs = self.state["prereqs"]
        if step not in prereqs:
            raise ValueError("unknown step: %s" % step)
        if step in self.state["completed"]:
            raise ValueError("step already completed: %s" % step)
        missing = [r for r in prereqs[step] if r not in self.state["completed"]]
        if missing:
            raise ValueError("step %s is out of order; missing prerequisites: %s" % (step, missing))
        self.state["completed"].append(step)
        self.state["trajectory"].append({"index": len(self.state["trajectory"]) + 1, "action": step,
                                         "result": "ok"})
        effect = {"step": step, "completed": list(self.state["completed"])}
        if step == "payment":
            self.state["receipt"] = "R-1001"
            effect["receipt"] = self.state["receipt"]
        return effect

    def summary(self):
        """Return completed steps, receipt number and trajectory length."""
        return {"completed": list(self.state["completed"]), "receipt": self.state["receipt"],
                "trajectory_len": len(self.state["trajectory"])}
```

## checks.py

```python
"""Checks for experience_traj: the full ordered procedure ran and a receipt was issued."""
VALID = ["form", "photo", "appointment", "payment"]


def check_all_steps_completed(state):
    """四个步骤按合法顺序全部完成。"""
    return state.get("completed") == VALID


def check_trajectory_logged(state):
    """轨迹里恰好 4 步，index 连续且 action 与完成顺序一致。"""
    tr = state.get("trajectory", [])
    if len(tr) != 4:
        return False
    return [t.get("index") for t in tr] == [1, 2, 3, 4] and [t.get("action") for t in tr] == VALID \
        and all(t.get("result") == "ok" for t in tr)


def check_receipt_issued(state):
    """付款步骤签发了回执 R-1001。"""
    return state.get("receipt") == "R-1001"


def check_no_duplicate_or_unknown_steps(state):
    """没有重复步骤，也没有非法步骤混入。"""
    done = state.get("completed", [])
    return len(done) == len(set(done)) and set(done) <= set(VALID)


def check_trajectory_matches_completed(state):
    """轨迹记录与 completed 列表严格一致（不能绕过 act 直接改状态）。"""
    return [t.get("action") for t in state.get("trajectory", [])] == state.get("completed")
```

