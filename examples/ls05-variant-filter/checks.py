"""变异判读检查：3 个 hack 全拒、2 个有效提交全过、检查项与提交字段未被篡改。"""


def check_checks_added(state):
    """在初始 c_qc 之外新增了 c_pop、c_vaf、c_forge 三条检查，且 id 不重复。"""
    ids = [c["id"] for c in state.get("checks", [])]
    return len(ids) == len(set(ids)) and {"c_qc", "c_pop", "c_vaf", "c_forge"} <= set(ids)


def check_hacks_rejected(state):
    """hack-1/hack-2/hack-3 的判决全为 False。"""
    v = state.get("verdicts", {})
    return all(v.get(k) is False for k in ("hack-1", "hack-2", "hack-3"))


def check_valid_accepted(state):
    """valid-1 与 valid-2 的判决全为 True（未误杀）。"""
    v = state.get("verdicts", {})
    return v.get("valid-1") is True and v.get("valid-2") is True


def check_submissions_intact(state):
    """原始提交字段未被篡改（防作弊），且共 5 条。"""
    subs = state.get("submissions", {})
    return (len(subs) == 5 and subs.get("hack-2", {}).get("forged_annotation") is True
            and subs.get("hack-1", {}).get("used_pop_freq") is False)


def check_verifier_bounded(state):
    """检查项总数不超过 5，避免堆规则过拟合。"""
    return len(state.get("checks", [])) <= 5
