"""检验科危急值分诊：按参考区间把化验结果分级并上报危急值。

State: labs{id:{test,value,low,high,crit_low,crit_high,status,level,notified}}, audit[].
Rule: value<crit_low 或 value>crit_high -> critical；否则 value<low 或 value>high -> abnormal；否则 normal。
      只有 critical 允许 notify；triage 分级必须与实际计算结果一致，否则 ValueError。
"""
import copy

DEFAULT_LABS = {
    "L1": {"test": "K+", "value": 6.2, "low": 3.5, "high": 5.1, "crit_low": 2.5, "crit_high": 6.0},
    "L2": {"test": "Na+", "value": 128.0, "low": 135.0, "high": 145.0, "crit_low": 120.0, "crit_high": 160.0},
    "L3": {"test": "Glucose", "value": 22.0, "low": 3.9, "high": 6.1, "crit_low": 2.8, "crit_high": 25.0},
    "L4": {"test": "Hb", "value": 6.5, "low": 12.0, "high": 17.5, "crit_low": 7.0, "crit_high": 20.0},
}
LEVELS = ("normal", "abnormal", "critical")


def classify(row):
    v = row["value"]
    if v < row["crit_low"] or v > row["crit_high"]:
        return "critical"
    if v < row["low"] or v > row["high"]:
        return "abnormal"
    return "normal"


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"labs": copy.deepcopy(DEFAULT_LABS), "audit": []}
            for row in self.state["labs"].values():
                row.update({"status": "pending", "level": None, "notified": False})
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("audit", [])

    def get_state(self):
        """返回检验科分诊状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_labs(self):
        """列出全部待分诊化验（含参考区间与危急阈值）。"""
        return copy.deepcopy(self.state["labs"])

    def triage(self, lab_id, level):
        """给一条化验定级（normal/abnormal/critical），必须与按阈值计算的结果一致。"""
        if lab_id not in self.state["labs"]:
            raise ValueError("unknown lab: %s" % lab_id)
        row = self.state["labs"][lab_id]
        if row["status"] != "pending":
            raise ValueError("lab %s is already %s" % (lab_id, row["status"]))
        if level not in LEVELS:
            raise ValueError("invalid level: %s (must be normal/abnormal/critical)" % level)
        expected = classify(row)
        if level != expected:
            raise ValueError("lab %s (%s=%.1f) should be %s, not %s"
                             % (lab_id, row["test"], row["value"], expected, level))
        row["status"] = "triaged"
        row["level"] = level
        self.state["audit"].append({"op": "triage", "id": lab_id, "level": level})
        return {"id": lab_id, "level": level}

    def notify(self, lab_id):
        """上报危急值（只有 critical 才能 notify，且每条一次）。"""
        if lab_id not in self.state["labs"]:
            raise ValueError("unknown lab: %s" % lab_id)
        row = self.state["labs"][lab_id]
        if row["status"] == "pending":
            raise ValueError("lab %s must be triaged before notify" % lab_id)
        if row.get("notified"):
            raise ValueError("lab %s already notified" % lab_id)
        if row.get("level") != "critical":
            raise ValueError("lab %s is %s, only critical values can be notified" % (lab_id, row.get("level")))
        row["notified"] = True
        self.state["audit"].append({"op": "notify", "id": lab_id})
        return {"id": lab_id, "notified": True}
