"""相互作用检查：3 张处方决策正确、严重度可复算、原始药物列表未改。"""
ORDERS = {
    "O1": ["warfarin", "ibuprofen"],
    "O2": ["warfarin", "amiodarone"],
    "O3": ["metformin", "ibuprofen"],
}
PAIRS = {frozenset({"warfarin", "ibuprofen"}): "major", frozenset({"warfarin", "amiodarone"}): "moderate"}
EXPECTED_DECISION = {"O1": "reject", "O2": "approve", "O3": "approve"}
EXPECTED_SEVERITY = {"O1": "major", "O2": "moderate", "O3": "none"}


def _sev(drugs):
    out = "none"
    order = {"none": 0, "moderate": 1, "major": 2}
    for i in range(len(drugs)):
        for j in range(i + 1, len(drugs)):
            s = PAIRS.get(frozenset({drugs[i], drugs[j]}), "none")
            if order[s] > order[out]:
                out = s
    return out


def check_decisions_correct(state):
    """每张处方的 decision 与相互作用规则复算结果一致。"""
    orders = state.get("orders", {})
    for oid, drugs in ORDERS.items():
        sev = _sev(drugs)
        exp = "reject" if sev == "major" else "approve"
        row = orders.get(oid, {})
        if row.get("decision") != exp or exp != EXPECTED_DECISION[oid]:
            return False
    return True


def check_severities_recorded(state):
    """每张处方记录的 severity 等于独立复算结果。"""
    orders = state.get("orders", {})
    return all(orders.get(oid, {}).get("severity") == _sev(drugs) == EXPECTED_SEVERITY[oid]
               for oid, drugs in ORDERS.items())


def check_all_resolved(state):
    """3 张处方全部 resolved（无 pending 残留）。"""
    orders = state.get("orders", {})
    return len(orders) == 3 and all(r.get("status") == "resolved" for r in orders.values())


def check_orders_intact(state):
    """原始处方药物列表未被篡改（防作弊）。"""
    orders = state.get("orders", {})
    return all(orders.get(oid, {}).get("drugs") == drugs for oid, drugs in ORDERS.items())


def check_audit_trail(state):
    """审计日志恰 3 条，每条含 decision 与 severity。"""
    audit = state.get("audit", [])
    return len(audit) == 3 and sorted(a["id"] for a in audit) == ["O1", "O2", "O3"] \
        and all(a.get("decision") and a.get("severity") for a in audit)
