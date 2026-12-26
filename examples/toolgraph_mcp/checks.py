"""Checks for toolgraph_mcp: full chain unlocked and invoked, exact report text, world intact."""

EXPECTED_REPORT = "ORDERS REPORT | count=3 total=610.00 east=370.00 west=240.00"


def check_all_tools_unlocked(state):
    """四个工具全部解锁。"""
    return all(t["unlocked"] for t in state["tools"].values()) and len(state["tools"]) == 4


def check_invocation_sequence(state):
    """调用顺序为 auth_login → query_orders → aggregate → render_report。"""
    return state.get("invocations") == ["auth_login", "query_orders", "aggregate", "render_report"]


def check_unlock_order_valid(state):
    """解锁顺序为 query_orders → aggregate → render_report，且没有重复。"""
    return state.get("unlocks") == ["query_orders", "aggregate", "render_report"]


def check_report_exact(state):
    """最终报告文本与聚合结果完全一致。"""
    return state.get("artifacts", {}).get("report") == EXPECTED_REPORT


def check_summary_correct(state):
    """聚合摘要为 count=3 total=610.00 east=370.00 west=240.00。"""
    return state.get("artifacts", {}).get("summary") == {
        "count": 3, "total": 610.0, "by_region": {"east": 370.0, "west": 240.0}}


def check_world_intact(state):
    """原始 orders 世界数据未被篡改（防作弊）。"""
    orders = state["world"]["orders"]
    return len(orders) == 3 and round(sum(o["amount"] for o in orders), 2) == 610.0
