"""临床队列表格清洗：校验字段合法性、修复脏数据并锁定。

State: rows{id:{age, sex, weight_kg}}, validation{id:[issues]}, finalized, log[].
Rules: age 为 int 且 18..90；sex 为 F/M；weight_kg 为数值且 30..300。
       validate 记录问题字段；fix 只能修 age/sex/weight_kg 且新值必须合法；finalize 要求全表无问题。
"""
import copy

DEFAULT_ROWS = {
    "R1": {"age": 45, "sex": "F", "weight_kg": 62.0},
    "R2": {"age": "unknown", "sex": "M", "weight_kg": 70.0},
    "R3": {"age": 52, "sex": "X", "weight_kg": 68.5},
    "R4": {"age": 60, "sex": "M", "weight_kg": 999.0},
    "R5": {"age": 33, "sex": "F", "weight_kg": 55.0},
}
FIELDS = ("age", "sex", "weight_kg")


def issues_of(row):
    out = []
    age = row.get("age")
    if not isinstance(age, int) or isinstance(age, bool) or not 18 <= age <= 90:
        out.append("age")
    if row.get("sex") not in ("F", "M"):
        out.append("sex")
    w = row.get("weight_kg")
    if not isinstance(w, (int, float)) or isinstance(w, bool) or not 30 <= w <= 300:
        out.append("weight_kg")
    return out


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"rows": copy.deepcopy(DEFAULT_ROWS), "validation": {},
                          "finalized": False, "log": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("validation", {})
            self.state.setdefault("finalized", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回队列表清洗状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_rows(self):
        """列出全部受试者行与规则。"""
        return {"rows": copy.deepcopy(self.state["rows"]),
                "rules": {"age": "int 18..90", "sex": "F|M", "weight_kg": "number 30..300"},
                "finalized": self.state["finalized"]}

    def validate(self, row_id):
        """校验一行并记录问题字段列表。"""
        if row_id not in self.state["rows"]:
            raise ValueError("unknown row: %s" % row_id)
        if self.state["finalized"]:
            raise ValueError("table already finalized")
        issues = issues_of(self.state["rows"][row_id])
        self.state["validation"][row_id] = issues
        self.state["log"].append({"op": "validate", "id": row_id, "issues": issues})
        return {"row": row_id, "issues": issues}

    def fix(self, row_id, field, value):
        """修复一行的某个字段（字段名与取值都必须合法），并重新校验该行。"""
        if row_id not in self.state["rows"]:
            raise ValueError("unknown row: %s" % row_id)
        if self.state["finalized"]:
            raise ValueError("table already finalized")
        if field not in FIELDS:
            raise ValueError("unknown field: %s (allowed: %s)" % (field, FIELDS))
        candidate = dict(self.state["rows"][row_id])
        candidate[field] = value
        after = issues_of(candidate)
        if field in after:
            raise ValueError("invalid value for %s: %r" % (field, value))
        self.state["rows"][row_id] = candidate
        self.state["validation"][row_id] = after
        self.state["log"].append({"op": "fix", "id": row_id, "field": field, "value": value})
        return {"row": row_id, "validation": after}

    def finalize(self):
        """全表校验无问题后锁定。"""
        pending = [r for r in sorted(self.state["rows"]) if r not in self.state["validation"]]
        if pending:
            raise ValueError("rows not validated yet: %s" % pending)
        bad = {r: v for r, v in self.state["validation"].items() if v}
        if bad:
            raise ValueError("unresolved issues: %s" % bad)
        self.state["finalized"] = True
        self.state["log"].append({"op": "finalize"})
        return {"finalized": True, "n_rows": len(self.state["validation"])}
