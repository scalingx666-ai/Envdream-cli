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
