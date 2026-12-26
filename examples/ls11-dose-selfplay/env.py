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
