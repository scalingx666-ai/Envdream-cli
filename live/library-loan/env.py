"""Deterministic library loan and reservation environment (stdlib only)."""
import copy

class Env:
    MAX_LOANS = 3

    def __init__(self, state=None):
        self.state = copy.deepcopy(state) if state is not None else {}
        for k, d in (("books", {}), ("members", {}), ("reservations", {}), ("log", [])):
            self.state.setdefault(k, d)

    def get_state(self):
        return copy.deepcopy(self.state)

    def _log(self, op, **f):
        e = {"seq": len(self.state["log"]) + 1, "op": op}
        e.update(f); self.state["log"].append(e)

    def _get(self, table, key, kind):
        obj = self.state[table].get(key)
        if obj is None: raise ValueError(f"unknown {kind}: {key}")
        return obj

    def list_books(self, only_available=False):
        out = {}
        for bid in sorted(self.state["books"]):
            b = self.state["books"][bid]
            if not only_available or b["available"] > 0:
                out[bid] = {"title": b["title"], "total": b["total"], "available": b["available"],
                            "reservers": list(self.state["reservations"].get(bid, []))}
        return out

    def borrow_book(self, member_id, book_id):
        m = self._get("members", member_id, "member")
        b = self._get("books", book_id, "book")
        if book_id in m["loans"]: raise ValueError(f"{member_id} already holds {book_id}")
        if len(m["loans"]) >= self.MAX_LOANS: raise ValueError(f"{member_id} reached loan limit")
        if b["available"] <= 0: raise ValueError(f"{book_id} is not available")
        b["available"] -= 1
        m["loans"].append(book_id)
        self._log("borrow_book", member=member_id, book=book_id)
        return {"member": member_id, "book": book_id}

    def reserve_book(self, member_id, book_id):
        m = self._get("members", member_id, "member")
        b = self._get("books", book_id, "book")
        if b["available"] > 0: raise ValueError(f"{book_id} is available; borrow directly")
        if book_id in m["loans"]: raise ValueError(f"{member_id} already holds {book_id}")
        q = self.state["reservations"].setdefault(book_id, [])
        if member_id in q: raise ValueError(f"{member_id} already reserved {book_id}")
        q.append(member_id)
        self._log("reserve_book", member=member_id, book=book_id)
        return {"member": member_id, "book": book_id, "position": len(q)}

    def return_book(self, member_id, book_id):
        m = self._get("members", member_id, "member")
        if book_id not in m["loans"]: raise ValueError(f"{member_id} does not hold {book_id}")
        q = self.state["reservations"].get(book_id, [])
        nxt = self._get("members", q[0], "member") if q else None
        if nxt is not None and len(nxt["loans"]) >= self.MAX_LOANS:
            raise ValueError(f"{q[0]} reached loan limit")
        m["loans"].remove(book_id)
        if nxt is not None:
            q.pop(0); nxt["loans"].append(book_id)
        else:
            self._get("books", book_id, "book")["available"] += 1
        self._log("return_book", member=member_id, book=book_id, fulfilled=nxt is not None)
        return {"member": member_id, "book": book_id, "fulfilled": nxt is not None}
