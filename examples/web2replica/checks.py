"""Checks for web2replica: one correct order, correct money, stock moved, cart cleared."""


def _order(state):
    orders = state.get("orders") or []
    return orders[0] if len(orders) == 1 else None


def check_order_created(state):
    """有且只有一张订单，条目为 B1 x1 与 B2 x2。"""
    o = _order(state)
    if o is None:
        return False
    got = {i["book_id"]: i["qty"] for i in o["items"]}
    return got == {"B1": 1, "B2": 2}


def check_money_correct(state):
    """小计 102.00、折扣 10.20、实付 91.80、优惠码 SAVE10。"""
    o = _order(state)
    if o is None:
        return False
    return (o.get("subtotal") == 102.0 and o.get("coupon") == "SAVE10"
            and o.get("discount") == 10.2 and o.get("total") == 91.8)


def check_stock_decremented(state):
    """库存被真实扣减：B1 4→3，B2 2→0，B3 1→1。"""
    cat = state["catalog"]
    return cat["B1"]["stock"] == 3 and cat["B2"]["stock"] == 0 and cat["B3"]["stock"] == 1


def check_cart_cleared(state):
    """下单后购物车清空、优惠券被消费。"""
    s = state["session"]
    return s["cart"] == [] and s.get("coupon") is None and _order(state) is not None


def check_order_paid(state):
    """订单状态为 paid 且记了 4 位卡号尾号。"""
    o = _order(state)
    if o is None:
        return False
    return o.get("status") == "paid" and o.get("card_last4") == "4242" and o.get("customer") == "Ada"
