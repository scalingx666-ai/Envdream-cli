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
