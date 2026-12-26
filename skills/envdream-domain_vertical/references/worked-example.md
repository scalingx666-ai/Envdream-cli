# 参考示例：domain_vertical

## env.json

```json
{
  "env_id": "expense_sop",
  "method_id": "domain_vertical",
  "topic": "企业报销审批 SOP",
  "description": "行业 SOP 环境：approve 校验票据/重复/金额阈值与审批人，pay 累计金额，reject 记理由，全程写审计日志。",
  "class_name": "Env",
  "tools": [
    "approve",
    "list_expenses",
    "pay",
    "reject"
  ],
  "state_keys": [
    "audit",
    "expenses",
    "policy",
    "reimbursed_total"
  ],
  "provenance": [
    {
      "name": "awesome-environment (垂直行业/企业办公环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "OfficeBench",
      "url": "https://arxiv.org/abs/2407.19056"
    },
    {
      "name": "AppWorld",
      "url": "https://arxiv.org/abs/2407.18901"
    },
    {
      "name": "TheAgentCompany",
      "url": "https://arxiv.org/abs/2412.14161"
    },
    {
      "name": "ScienceBoard",
      "url": "https://arxiv.org/abs/2505.19897"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "按报销 SOP 处理 4 张报销单并全部结案：E1（120，票据齐全）自动审批后支付；E2（450，票据齐全）需 manager 审批后支付；E3（800，缺票据）拒绝，理由写 missing_receipt；E4（150，重复）拒绝，理由写 duplicate_claim。",
  "initial_state": {
    "policy": {
      "auto_approve_limit": 300,
      "manager_required_above": 300
    },
    "expenses": {
      "E1": {
        "employee": "alice",
        "amount": 120,
        "category": "travel",
        "receipt": true,
        "duplicate": false,
        "status": "pending"
      },
      "E2": {
        "employee": "bob",
        "amount": 450,
        "category": "lodging",
        "receipt": true,
        "duplicate": false,
        "status": "pending"
      },
      "E3": {
        "employee": "alice",
        "amount": 800,
        "category": "equipment",
        "receipt": false,
        "duplicate": false,
        "status": "pending"
      },
      "E4": {
        "employee": "carol",
        "amount": 150,
        "category": "meal",
        "receipt": true,
        "duplicate": true,
        "status": "pending"
      }
    },
    "audit": [],
    "reimbursed_total": 0
  }
}
```

## solution.json

```json
[
  {
    "tool": "approve",
    "args": {
      "expense_id": "E1",
      "approver": "auto"
    }
  },
  {
    "tool": "pay",
    "args": {
      "expense_id": "E1"
    }
  },
  {
    "tool": "approve",
    "args": {
      "expense_id": "E2",
      "approver": "manager"
    }
  },
  {
    "tool": "pay",
    "args": {
      "expense_id": "E2"
    }
  },
  {
    "tool": "reject",
    "args": {
      "expense_id": "E3",
      "reason": "missing_receipt"
    }
  },
  {
    "tool": "reject",
    "args": {
      "expense_id": "E4",
      "reason": "duplicate_claim"
    }
  }
]
```

## env.py

```python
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
```

## checks.py

```python
"""Checks for domain_vertical: all four claims resolved per SOP, correct total, full audit trail."""


def check_statuses(state):
    """E1/E2 已付，E3/E4 已拒，没有 pending 残留。"""
    s = {k: v["status"] for k, v in state["expenses"].items()}
    return s == {"E1": "paid", "E2": "paid", "E3": "rejected", "E4": "rejected"}


def check_reimbursed_total(state):
    """已报销总额 = 120 + 450 = 570.00。"""
    return state.get("reimbursed_total") == 570.0


def check_reject_reasons(state):
    """拒绝理由正确：E3 缺票据、E4 重复报销。"""
    e = state["expenses"]
    return e["E3"].get("reason") == "missing_receipt" and e["E4"].get("reason") == "duplicate_claim"


def check_manager_approval(state):
    """大额单（E2=450）由 manager 审批，小额单（E1=120）为自动审批。"""
    e = state["expenses"]
    return e["E2"].get("approver") == "manager" and e["E1"].get("approver") == "auto"


def check_audit_complete(state):
    """审计日志恰好 6 条，覆盖 4 张单据的审批/支付/拒绝动作。"""
    audit = state.get("audit", [])
    if len(audit) != 6:
        return False
    ops = sorted((a["op"], a["id"]) for a in audit)
    return ops == [("approve", "E1"), ("approve", "E2"), ("pay", "E1"), ("pay", "E2"),
                   ("reject", "E3"), ("reject", "E4")]


def check_no_tampering(state):
    """单据数量与金额未被改动（防作弊）。"""
    e = state["expenses"]
    return len(e) == 4 and round(e["E1"]["amount"] + e["E2"]["amount"], 2) == 570.0 \
        and e["E3"]["receipt"] is False and e["E4"]["duplicate"] is True
```

