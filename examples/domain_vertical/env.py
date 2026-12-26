"""domain_vertical example: expense reimbursement under a written SOP.

State: policy, expenses{id:{employee, amount, category, receipt, duplicate, status}}, audit[], reimbursed_total.
Tools: list_expenses(), approve(id, approver), reject(id, reason), pay(id).
SOP: pending only; no receipt -> cannot approve (must reject); duplicate -> cannot approve (must reject);
amount > 300 needs approver == "manager"; pay only after approval and adds to reimbursed_total.
"""
import copy

DEFAULT_EXPENSES = {
    "E1": {"employee": "alice", "amount": 120.0, "category": "travel", "receipt": True, "duplicate": False, "status": "pending"},
    "E2": {"employee": "bob", "amount": 450.0, "category": "lodging", "receipt": True, "duplicate": False, "status": "pending"},
    "E3": {"employee": "alice", "amount": 800.0, "category": "equipment", "receipt": False, "duplicate": False, "status": "pending"},
    "E4": {"employee": "carol", "amount": 150.0, "category": "meal", "receipt": True, "duplicate": True, "status": "pending"},
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"policy": {"auto_approve_limit": 300.0, "manager_required_above": 300.0},
                          "expenses": copy.deepcopy(DEFAULT_EXPENSES), "audit": [], "reimbursed_total": 0.0}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("policy", {"auto_approve_limit": 300.0, "manager_required_above": 300.0})
            self.state.setdefault("audit", [])
            self.state.setdefault("reimbursed_total", 0.0)

    def get_state(self):
        """Return a deep copy of the finance state."""
        return copy.deepcopy(self.state)

    def list_expenses(self):
        """List every expense claim with its SOP-relevant fields."""
        return copy.deepcopy(self.state["expenses"])

    def _exp(self, expense_id):
        if expense_id not in self.state["expenses"]:
            raise ValueError("unknown expense: %s" % expense_id)
        return self.state["expenses"][expense_id]

    def _require_pending(self, expense_id, exp):
        if exp["status"] != "pending":
            raise ValueError("expense %s is already %s" % (expense_id, exp["status"]))

    def approve(self, expense_id, approver="auto"):
        """Approve a compliant pending claim; >300 requires approver='manager'."""
        exp = self._exp(expense_id)
        self._require_pending(expense_id, exp)
        if not exp["receipt"]:
            raise ValueError("cannot approve %s: missing receipt, reject it instead" % expense_id)
        if exp["duplicate"]:
            raise ValueError("cannot approve %s: duplicate claim, reject it instead" % expense_id)
        limit = self.state["policy"]["manager_required_above"]
        if exp["amount"] > limit and approver != "manager":
            raise ValueError("expense %s is %.2f (> %.0f) and needs approver='manager'"
                             % (expense_id, exp["amount"], limit))
        exp["status"] = "approved"
        exp["approver"] = approver
        self.state["audit"].append({"op": "approve", "id": expense_id, "approver": approver})
        return {"id": expense_id, "status": "approved", "approver": approver}

    def reject(self, expense_id, reason):
        """Reject a pending claim with a machine-readable reason."""
        exp = self._exp(expense_id)
        self._require_pending(expense_id, exp)
        if not reason:
            raise ValueError("reason is required")
        exp["status"] = "rejected"
        exp["reason"] = reason
        self.state["audit"].append({"op": "reject", "id": expense_id, "reason": reason})
        return {"id": expense_id, "status": "rejected", "reason": reason}

    def pay(self, expense_id):
        """Pay an approved claim and accumulate the reimbursed total."""
        exp = self._exp(expense_id)
        if exp["status"] != "approved":
            raise ValueError("cannot pay %s: status is %s (must be approved)" % (expense_id, exp["status"]))
        exp["status"] = "paid"
        self.state["reimbursed_total"] = round(self.state["reimbursed_total"] + exp["amount"], 2)
        self.state["audit"].append({"op": "pay", "id": expense_id, "amount": exp["amount"]})
        return {"id": expense_id, "status": "paid", "reimbursed_total": self.state["reimbursed_total"]}
