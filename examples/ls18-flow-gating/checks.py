"""流式门控检查：5 个门有序完成、回执正确、轨迹一致、无重复。"""
VALID = ["fsc_ssc", "singlets", "live_cells", "cd45_pos", "cd3_pos"]


def check_all_gates_completed(state):
    """五个门按合法顺序全部完成。"""
    return state.get("completed") == VALID


def check_trajectory_logged(state):
    """轨迹 5 步、index 连续、action 与 VALID 一致、result 都是 ok。"""
    tr = state.get("trajectory", [])
    return (len(tr) == 5 and [t.get("index") for t in tr] == [1, 2, 3, 4, 5]
            and [t.get("action") for t in tr] == VALID
            and all(t.get("result") == "ok" for t in tr))


def check_receipt_issued(state):
    """cd3_pos 门完成后签发了门控回执 GATE-77。"""
    return state.get("receipt") == "GATE-77"


def check_no_duplicates_or_unknown(state):
    """completed 无重复且都在合法门集合内。"""
    done = state.get("completed", [])
    return len(done) == len(set(done)) and set(done) <= set(VALID)


def check_trajectory_matches_completed(state):
    """轨迹与 completed 严格一致（不能绕过 act 改状态）。"""
    return [t.get("action") for t in state.get("trajectory", [])] == state.get("completed")
