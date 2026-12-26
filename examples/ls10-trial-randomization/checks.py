"""随机化检查：队列 5 人、全员分臂、两臂均衡、分配可由 seed 复算。"""


def _stream(seed, n):
    x = seed & 0x7FFFFFFF
    out = []
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x)
    return out


def _assign(patients, seed):
    ids = sorted(patients)
    keyed = sorted(ids, key=lambda pid: (_stream(seed * 1000 + ids.index(pid), 1)[0] % 1000, pid))
    return {pid: ("A" if i % 2 == 0 else "B") for i, pid in enumerate(keyed)}


def check_cohort_generated(state):
    """队列恰为 P1..P5，年龄/性别字段完整且与 seed 复算一致。"""
    pats = state.get("patients", {})
    if set(pats) != {"P1", "P2", "P3", "P4", "P5"}:
        return False
    s = _stream(state.get("seed"), 2 * 5)
    for i in range(5):
        exp = {"age": 25 + (s[2 * i] % 45), "sex": "F" if s[2 * i + 1] % 2 else "M"}
        if pats["P%d" % (i + 1)] != exp:
            return False
    return True


def check_allocations_complete_and_deterministic(state):
    """分配覆盖全部受试者，且等于用 seed 独立复算的结果。"""
    alloc = state.get("allocations", {})
    pats = state.get("patients", {})
    return bool(alloc) and set(alloc) == set(pats) and alloc == _assign(pats, state.get("seed"))


def check_balanced_and_checked(state):
    """balance_check 已执行且两臂人数差 <=1。"""
    counts = {"A": 0, "B": 0}
    for arm in state.get("allocations", {}).values():
        counts[arm] = counts.get(arm, 0) + 1
    logs = [e for e in state.get("log", []) if e.get("op") == "balance_check"]
    return state.get("checked") is True and bool(logs) and abs(counts["A"] - counts["B"]) <= 1 \
        and logs[-1].get("balanced") is True


def check_no_tampering(state):
    """基因型/年龄之外的字段没有被塞进来，且 seed 未被改。"""
    pats = state.get("patients", {})
    return state.get("seed") == 11 and all(set(v) == {"age", "sex"} for v in pats.values())
