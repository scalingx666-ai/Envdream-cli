"""Checks for terminal_evolution: v2 exists, new verifier rejects v1 and accepts v2."""


def _eval_parser(code, text):
    ns = {}
    exec(compile(code, "submission.py", "exec"), ns)
    fn = ns.get("parse_csv")
    if not callable(fn):
        raise ValueError("submission must define parse_csv(text)")
    return fn(text)


def _passes(code, test):
    try:
        return _eval_parser(code, test["input"]) == test["expected"]
    except Exception:  # noqa: BLE001
        return False


def check_version_evolved(state):
    """任务版本已升到 2。"""
    return state["task"]["version"] == 2


def check_requirement_and_test_added(state):
    """新增了 quoted_fields 需求与 t2 测试，且 verifier 收录 t1 与 t2。"""
    reqs = {r["id"] for r in state["task"]["requirements"]}
    test_ids = {t["id"] for t in state["task"]["tests"]}
    return ("quoted_fields" in reqs and "t2" in test_ids
            and set(state["verifier"]["test_ids"]) == {"t1", "t2"})


def check_new_verifier_rejects_v1(state):
    """旧解 v1 在新 verifier 下确实被拒（t2 失败）。"""
    tests = {t["id"]: t for t in state["task"]["tests"]}
    if "t2" not in tests or "v1" not in state["submissions"]:
        return False
    return _passes(state["submissions"]["v1"]["code"], tests["t2"]) is False


def check_new_solution_passes_all(state):
    """新解 v2 在 t1 与 t2 上都通过（在 checks 里独立复算，不轻信记录）。"""
    tests = {t["id"]: t for t in state["task"]["tests"]}
    sub = state["submissions"].get("v2")
    if not sub or not {"t1", "t2"} <= set(tests):
        return False
    return all(_passes(sub["code"], tests[tid]) for tid in ("t1", "t2"))


def check_history_logged(state):
    """history 里有 add_requirement 与 evolve 事件。"""
    ops = [h.get("op") for h in state.get("history", [])]
    return "add_requirement" in ops and "evolve" in ops
