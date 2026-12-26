"""处方药物相互作用审核：按相互作用表定级并给出通过/拒绝。

State: orders{id:{drugs[], status, decision, severity}}, audit[].
Interaction table: warfarin+ibuprofen -> major; warfarin+amiodarone -> moderate; 其它 -> none.
Rule: resolve(order_id, decision) 中 decision 必须与严重度匹配（major 只能 reject，其余 approve）。
"""
import copy

INTERACTIONS = {
    frozenset({"warfarin", "ibuprofen"}): "major",
    frozenset({"warfarin", "amiodarone"}): "moderate",
}
SEVERITY_ORDER = {"none": 0, "moderate": 1, "major": 2}
DEFAULT_ORDERS = {
    "O1": {"patient": "P-201", "drugs": ["warfarin", "ibuprofen"]},
    "O2": {"patient": "P-202", "drugs": ["warfarin", "amiodarone"]},
    "O3": {"patient": "P-203", "drugs": ["metformin", "ibuprofen"]},
}


def max_severity(drugs):
    sev = "none"
    for i in range(len(drugs)):
        for j in range(i + 1, len(drugs)):
            s = INTERACTIONS.get(frozenset({drugs[i], drugs[j]}), "none")
            if SEVERITY_ORDER[s] > SEVERITY_ORDER[sev]:
                sev = s
    return sev


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"orders": {}, "audit": []}
            for oid, row in DEFAULT_ORDERS.items():
                self.state["orders"][oid] = dict(row, status="pending", decision=None, severity=None)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("audit", [])

    def get_state(self):
        """返回审核状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_orders(self):
        """列出全部处方与当前状态。"""
        return copy.deepcopy(self.state["orders"])

    def assess(self, order_id):
        """查看单个处方的最高相互作用等级（none/moderate/major）。"""
        if order_id not in self.state["orders"]:
            raise ValueError("unknown order: %s" % order_id)
        sev = max_severity(self.state["orders"][order_id]["drugs"])
        return {"order_id": order_id, "severity": sev}

    def resolve(self, order_id, decision):
        """给出审核结论 approve/reject，必须与相互作用严重度匹配（major 仅可 reject）。"""
        if order_id not in self.state["orders"]:
            raise ValueError("unknown order: %s" % order_id)
        row = self.state["orders"][order_id]
        if row["status"] != "pending":
            raise ValueError("order %s already resolved" % order_id)
        if decision not in ("approve", "reject"):
            raise ValueError("decision must be approve or reject")
        sev = max_severity(row["drugs"])
        if sev == "major" and decision != "reject":
            raise ValueError("order %s has major interaction and must be rejected" % order_id)
        if sev != "major" and decision != "approve":
            raise ValueError("order %s has severity %s and may be approved" % (order_id, sev))
        row["status"] = "resolved"
        row["decision"] = decision
        row["severity"] = sev
        self.state["audit"].append({"op": "resolve", "id": order_id, "decision": decision, "severity": sev})
        return {"order_id": order_id, "decision": decision, "severity": sev}
