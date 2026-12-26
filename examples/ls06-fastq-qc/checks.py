"""测序质控流水线检查：完整有序执行、轨迹与回执一致、不可乱序。"""
VALID = ["fastqc", "trim", "align", "markdup", "multiqc"]


def check_all_steps_completed(state):
    """五个步骤按合法顺序全部完成。"""
    return state.get("completed") == VALID


def check_trajectory_logged(state):
    """轨迹 5 步、index 连续、action 与 VALID 一致、result 都是 ok。"""
    tr = state.get("trajectory", [])
    return (len(tr) == 5 and [t.get("index") for t in tr] == [1, 2, 3, 4, 5]
            and [t.get("action") for t in tr] == VALID
            and all(t.get("result") == "ok" for t in tr))


def check_receipt_issued(state):
    """markdup 步骤签发了回执 QC-R-1001。"""
    return state.get("receipt") == "QC-R-1001"


def check_no_duplicates_or_unknown(state):
    """completed 无重复且都在合法步骤集合内。"""
    done = state.get("completed", [])
    return len(done) == len(set(done)) and set(done) <= set(VALID)


def check_trajectory_matches_completed(state):
    """轨迹与 completed 严格一致（不能绕过 act 改状态）。"""
    return [t.get("action") for t in state.get("trajectory", [])] == state.get("completed")
