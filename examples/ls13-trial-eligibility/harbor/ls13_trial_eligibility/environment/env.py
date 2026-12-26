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
