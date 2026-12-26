# 参考示例：web2replica

## env.json

```json
{
  "env_id": "bookharbor_web",
  "method_id": "web2replica",
  "topic": "迷你书店站点副本",
  "description": "离线站点副本：browse 路由、submit 处理加购/优惠券/结账，校验库存、优惠码与卡号，维护 catalog/session/orders 业务状态。",
  "class_name": "Env",
  "tools": [
    "browse",
    "submit",
    "view_cart"
  ],
  "state_keys": [
    "catalog",
    "orders",
    "session",
    "site"
  ],
  "provenance": [
    {
      "name": "awesome-environment (网站/应用→可验证副本环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "InfiniteWeb",
      "url": "https://arxiv.org/abs/2601.04126"
    },
    {
      "name": "VeriEnv (Safe and Scalable Web Agent Learning via Recreated Websites)",
      "url": "https://arxiv.org/abs/2603.10505"
    },
    {
      "name": "WebUniverse",
      "url": "https://arxiv.org/abs/2610.33149"
    },
    {
      "name": "WebHarbor",
      "url": "https://arxiv.org/abs/2611.03634"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "在 BookHarbor 站点上完成一笔下单：把《Deep Work》加入购物车 1 本、把《The Pragmatic Programmer》加入购物车 2 本，使用优惠码 SAVE10，然后以姓名 Ada、卡号 4242 结账。最终应生成一张订单且购物车清空。",
  "initial_state": {
    "site": "bookharbor",
    "catalog": {
      "B1": {
        "title": "Deep Work",
        "price": 18,
        "stock": 4
      },
      "B2": {
        "title": "The Pragmatic Programmer",
        "price": 42,
        "stock": 2
      },
      "B3": {
        "title": "Clean Code",
        "price": 30,
        "stock": 1
      }
    },
    "session": {
      "cart": [],
      "coupon": null,
      "user": null
    },
    "orders": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "browse",
    "args": {
      "path": "/"
    }
  },
  {
    "tool": "submit",
    "args": {
      "path": "/cart/add",
      "payload": {
        "book_id": "B1",
        "qty": 1
      }
    }
  },
  {
    "tool": "submit",
    "args": {
      "path": "/cart/add",
      "payload": {
        "book_id": "B2",
        "qty": 2
      }
    }
  },
  {
    "tool": "submit",
    "args": {
      "path": "/cart/coupon",
      "payload": {
        "code": "SAVE10"
      }
    }
  },
  {
    "tool": "submit",
    "args": {
      "path": "/checkout",
      "payload": {
        "name": "Ada",
        "card": "4242"
      }
    }
  }
]
```

## env.py

```python
"""web2replica example: an offline replica of a tiny bookstore site.

State: catalog / session (cart+coupon+user) / orders.
Tools: browse(path), submit(path, payload), view_cart().
Illegal routes, unknown books, over-stock quantities, bad coupons and bad cards raise ValueError.
"""
import copy

CATALOG = {
    "B1": {"title": "Deep Work", "price": 18.0, "stock": 3},
    "B2": {"title": "The Pragmatic Programmer", "price": 42.0, "stock": 2},
    "B3": {"title": "Clean Code", "price": 30.0, "stock": 0},
}
COUPONS = {"SAVE10": 0.10}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"site": "bookharbor", "catalog": copy.deepcopy(CATALOG),
                          "session": {"cart": [], "coupon": None, "user": None},
                          "orders": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("site", "bookharbor")
            self.state.setdefault("session", {"cart": [], "coupon": None, "user": None})
            self.state.setdefault("orders", [])

    def get_state(self):
        """Return a deep copy of the site state."""
        return copy.deepcopy(self.state)

    def _cart_view(self):
        items, subtotal = [], 0.0
        for line in self.state["session"]["cart"]:
            book = self.state["catalog"][line["book_id"]]
            line_total = round(book["price"] * line["qty"], 2)
            subtotal += line_total
            items.append({"book_id": line["book_id"], "title": book["title"],
                          "price": book["price"], "qty": line["qty"], "line_total": line_total})
        subtotal = round(subtotal, 2)
        rate = COUPONS.get(self.state["session"].get("coupon") or "", 0.0)
        discount = round(subtotal * rate, 2)
        return {"items": items, "subtotal": subtotal, "coupon": self.state["session"].get("coupon"),
                "discount": discount, "total": round(subtotal - discount, 2)}

    def browse(self, path):
        """GET a page: '/' (catalog), '/cart' or '/orders'."""
        if path == "/":
            return {"path": "/", "title": "BookHarbor", "catalog": copy.deepcopy(self.state["catalog"])}
        if path == "/cart":
            return {"path": "/cart", "title": "Your cart", "cart": self._cart_view()}
        if path == "/orders":
            return {"path": "/orders", "title": "Orders", "orders": copy.deepcopy(self.state["orders"])}
        raise ValueError("404 unknown route: %s" % path)

    def view_cart(self):
        """Return the computed cart view (items, subtotal, coupon, discount, total)."""
        return self._cart_view()

    def submit(self, path, payload=None):
        """POST to '/cart/add', '/cart/coupon' or '/checkout'."""
        payload = payload or {}
        if path == "/cart/add":
            book_id = payload.get("book_id")
            qty = payload.get("qty", 1)
            if book_id not in self.state["catalog"]:
                raise ValueError("unknown book: %s" % book_id)
            if not isinstance(qty, int) or qty < 1:
                raise ValueError("qty must be a positive integer")
            book = self.state["catalog"][book_id]
            in_cart = sum(l["qty"] for l in self.state["session"]["cart"] if l["book_id"] == book_id)
            if in_cart + qty > book["stock"]:
                raise ValueError("only %d left in stock for %s" % (book["stock"] - in_cart, book_id))
            cart = self.state["session"]["cart"]
            line = next((l for l in cart if l["book_id"] == book_id), None)
            if line:
                line["qty"] += qty
            else:
                cart.append({"book_id": book_id, "qty": qty})
            return {"path": "/cart/add", "cart": self._cart_view()}
        if path == "/cart/coupon":
            code = payload.get("code")
            if code not in COUPONS:
                raise ValueError("invalid coupon code: %s" % code)
            self.state["session"]["coupon"] = code
            return {"path": "/cart/coupon", "cart": self._cart_view()}
        if path == "/checkout":
            cart = self._cart_view()
            if not cart["items"]:
                raise ValueError("cannot checkout an empty cart")
            name = (payload.get("name") or "").strip()
            card = str(payload.get("card") or "")
            if not name:
                raise ValueError("name is required")
            if len(card) != 4 or not card.isdigit():
                raise ValueError("card must be 4 digits")
            for item in cart["items"]:
                self.state["catalog"][item["book_id"]]["stock"] -= item["qty"]
            order = {"id": "O%d" % (len(self.state["orders"]) + 1), "customer": name,
                     "card_last4": card, "items": cart["items"], "subtotal": cart["subtotal"],
                     "coupon": cart["coupon"], "discount": cart["discount"], "total": cart["total"],
                     "status": "paid"}
            self.state["orders"].append(order)
            self.state["session"] = {"cart": [], "coupon": None, "user": name}
            return {"path": "/checkout", "order": order}
        raise ValueError("404 unknown POST route: %s" % path)
```

## checks.py

```python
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
```

