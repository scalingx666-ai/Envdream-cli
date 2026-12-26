"""流式细胞术门控顺序：按合法门控链逐步完成并生成门控回执。

State: prereqs{gate:[required]}, completed[], trajectory[], receipt, notes[].
Rules: 未知门、重复门、前置未满足 → ValueError；receipt 只在 cd3_pos 产生。
"""
import copy

DEFAULT_PREREQS = {"fsc_ssc": [], "singlets": ["fsc_ssc"], "live_cells": ["singlets"],
                   "cd45_pos": ["live_cells"], "cd3_pos": ["cd45_pos"]}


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
        """返回门控状态深拷贝。"""
        return copy.deepcopy(self.state)

    def observe(self):
        """返回已完成门、当前可执行门与剩余门。"""
        done = set(self.state["completed"])
        allowed = [g for g, req in self.state["prereqs"].items()
                   if g not in done and all(r in done for r in req)]
        return {"completed": list(self.state["completed"]), "allowed_next": allowed,
                "remaining": [g for g in self.state["prereqs"] if g not in done]}

    def act(self, gate):
        """执行一个门控步骤（前置门必须都已完成、且不能重复）。"""
        if gate not in self.state["prereqs"]:
            raise ValueError("unknown gate: %s" % gate)
        if gate in self.state["completed"]:
            raise ValueError("gate already completed: %s" % gate)
        missing = [r for r in self.state["prereqs"][gate] if r not in self.state["completed"]]
        if missing:
            raise ValueError("gate %s is out of order; missing prerequisites: %s" % (gate, missing))
        self.state["completed"].append(gate)
        self.state["trajectory"].append({"index": len(self.state["trajectory"]) + 1, "action": gate, "result": "ok"})
        out = {"gate": gate, "completed": list(self.state["completed"])}
        if gate == "cd3_pos":
            self.state["receipt"] = "GATE-77"
            out["receipt"] = self.state["receipt"]
        return out

    def summary(self):
        """返回已完成门、回执与轨迹长度。"""
        return {"completed": list(self.state["completed"]), "receipt": self.state["receipt"],
                "trajectory_len": len(self.state["trajectory"])}
