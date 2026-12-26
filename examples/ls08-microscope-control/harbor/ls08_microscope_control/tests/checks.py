"""成像平台检查：焦点进入 100um 区间、温度达标、预算与历史一致。"""


def check_focus_target(state):
    """终态焦点在 [99.5, 100.5] um 内。"""
    f = (state.get("sensors") or {}).get("focus_um")
    return isinstance(f, (int, float)) and 99.5 <= f <= 100.5


def check_temp_target(state):
    """终态温度 <= 24.0 °C。"""
    t = (state.get("sensors") or {}).get("temp_c")
    return isinstance(t, (int, float)) and t <= 24.0


def check_budget_and_steps(state):
    """步数在 1..max_steps 内，且 history 每步都有记录。"""
    return 1 <= state.get("step", 0) <= state.get("max_steps", 0) and \
        len(state.get("history", [])) == state.get("step", 0)


def check_in_focus_flag(state):
    """in_focus 派生标志与焦点数值一致且为 True。"""
    s = state.get("sensors") or {}
    f = s.get("focus_um")
    return s.get("in_focus") is True and isinstance(f, (int, float)) and 99.5 <= f <= 100.5
