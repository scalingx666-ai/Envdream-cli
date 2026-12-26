"""Checks for experience_traj: the full ordered procedure ran and a receipt was issued."""
VALID = ["form", "photo", "appointment", "payment"]


def check_all_steps_completed(state):
    """四个步骤按合法顺序全部完成。"""
    return state.get("completed") == VALID


def check_trajectory_logged(state):
    """轨迹里恰好 4 步，index 连续且 action 与完成顺序一致。"""
    tr = state.get("trajectory", [])
    if len(tr) != 4:
        return False
    return [t.get("index") for t in tr] == [1, 2, 3, 4] and [t.get("action") for t in tr] == VALID \
        and all(t.get("result") == "ok" for t in tr)


def check_receipt_issued(state):
    """付款步骤签发了回执 R-1001。"""
    return state.get("receipt") == "R-1001"


def check_no_duplicate_or_unknown_steps(state):
    """没有重复步骤，也没有非法步骤混入。"""
    done = state.get("completed", [])
    return len(done) == len(set(done)) and set(done) <= set(VALID)


def check_trajectory_matches_completed(state):
    """轨迹记录与 completed 列表严格一致（不能绕过 act 直接改状态）。"""
    return [t.get("action") for t in state.get("trajectory", [])] == state.get("completed")
