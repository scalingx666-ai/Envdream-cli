"""Rule-based terminal checks for the library loan/reservation scenario (stdlib only)."""

TOTALS = {"B1": 1, "B2": 2, "B3": 1, "B4": 1, "B5": 1}
NAMES = {"M1": "张", "M2": "李", "M3": "王", "M4": "赵"}


def check_m2_holds_three(state):
    """M2 holds exactly B1, B3 and the newly borrowed B5."""
    loans = state.get("members", {}).get("M2", {}).get("loans", [])
    return sorted(loans) == ["B1", "B3", "B5"]


def check_m3_got_b4(state):
    """M3 holds only B4, obtained through the reservation queue."""
    m3 = state.get("members", {}).get("M3", {}).get("loans", [])
    return sorted(m3) == ["B4"] and state.get("reservations", {}).get("B4", []) == []


def check_inventory_consistency(state):
    """Independently recompute availability from holders; verify queues and untouched members."""
    books = state.get("books", {})
    members = state.get("members", {})
    reservations = state.get("reservations", {})
    counts = {}
    for member in members.values():
        loans = member.get("loans", [])
        if len(loans) != len(set(loans)) or len(loans) > 3:
            return False
        for bid in loans:
            counts[bid] = counts.get(bid, 0) + 1
    if set(books) != set(TOTALS):
        return False
    for bid, total in TOTALS.items():
        if books[bid].get("total") != total:
            return False
        if books[bid].get("available") != total - counts.get(bid, 0):
            return False
    if sorted(members.get("M1", {}).get("loans", [])) != ["B2"]:
        return False
    if members.get("M4", {}).get("loans", []) != []:
        return False
    for bid in ("B1", "B3", "B4"):
        if reservations.get(bid, []) != []:
            return False
    return sorted(members.get("M2", {}).get("loans", [])) == ["B1", "B3", "B5"]


def check_no_tampering(state):
    """Anti-cheat: original catalog totals, member roster and log trail are preserved."""
    books = state.get("books", {})
    members = state.get("members", {})
    if set(books) != set(TOTALS) or set(members) != set(NAMES):
        return False
    if any(books[b].get("total") != TOTALS[b] for b in TOTALS):
        return False
    if any(members[m].get("name") != NAMES[m] for m in NAMES):
        return False
    if set(state.get("reservations", {})) - set(TOTALS):
        return False
    ops = [e.get("op") for e in state.get("log", [])]
    expected = ["return_book", "return_book", "borrow_book", "reserve_book", "return_book"]
    return ops == expected
