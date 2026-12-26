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
