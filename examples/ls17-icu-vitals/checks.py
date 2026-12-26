"""ICU 检查：HR<=100、MAP>=65、SpO2>=95、告警解除、步数在预算内。"""


def check_hr_target(state):
    """心率降到 100 以下。"""
    return (state.get("vitals") or {}).get("hr", 999) <= 100


def check_map_target(state):
    """平均动脉压升到 65 以上。"""
    return (state.get("vitals") or {}).get("map", 0) >= 65


def check_spo2_target(state):
    """血氧饱和度升到 95 以上。"""
    return (state.get("vitals") or {}).get("spo2", 0) >= 95


def check_alarm_off(state):
    """告警已解除且与体征一致。"""
    v = state.get("vitals") or {}
    return v.get("alarm") is False and v.get("hr", 999) <= 110 and v.get("map", 0) >= 65 and v.get("spo2", 0) >= 92


def check_budget_and_history(state):
    """步数在 1..max_steps 内，history 每步都被记录。"""
    return 1 <= state.get("step", 0) <= state.get("max_steps", 0) and \
        len(state.get("history", [])) == state.get("step", 0)
