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
