"""Checks for embodied_multiagent: box delivered, both robots at chargers, within budget, no tampering."""


def check_box_delivered(state):
    """b1 已投递到 (3,0) 的投放区 d1。"""
    b = state["boxes"].get("b1", {})
    return b.get("delivered") is True and b.get("pos") == [3, 0] and b.get("dropped_at") == "d1"


def check_robots_at_chargers(state):
    """两台机器人都回到各自充电位：r1→(3,1)，r2→(0,2)。"""
    r = state["robots"]
    return r["r1"]["pos"] == [3, 1] and r["r2"]["pos"] == [0, 2] \
        and r["r1"].get("carrying") is None and r["r2"].get("carrying") is None


def check_pick_then_drop(state):
    """事件流里有 r1 的 pick b1，且在它之后有 r1 的 drop。"""
    ops = [(e.get("op"), e.get("robot")) for e in state.get("events", [])]
    return ("pick", "r1") in ops and ("drop", "r1") in ops \
        and ops.index(("pick", "r1")) < ops.index(("drop", "r1"))


def check_step_budget(state):
    """总步数不超过 10，且每一步都对应一条 move 事件（步数不可凭空增加）。"""
    moves = [e for e in state.get("events", []) if e.get("op") == "move"]
    return 1 <= state["steps"] <= state["max_steps"] and len(moves) == state["steps"]


def check_world_intact(state):
    """网格、障碍、箱子与机器人数量未被篡改（防作弊）。"""
    return (state["grid"] == {"w": 4, "h": 3} and state["obstacles"] == [[1, 1]]
            and set(state["robots"]) == {"r1", "r2"} and set(state["boxes"]) == {"b1"})
