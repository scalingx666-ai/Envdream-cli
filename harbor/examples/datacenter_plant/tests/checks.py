"""Checks for world_model: temperature and humidity in range, alarm off, budget respected."""


def check_temp_target(state):
    """终态温度 <= 24.0°C。"""
    return state["sensors"]["temp_c"] <= 24.0


def check_humidity_target(state):
    """终态湿度 <= 45.0%。"""
    return state["sensors"]["humidity"] <= 45.0


def check_alarm_off(state):
    """告警已解除。"""
    return state["sensors"]["alarm"] is False


def check_budget_respected(state):
    """控制在步数预算内，且确实执行了动作（step>=1）。"""
    return 1 <= state["step"] <= state["max_steps"]


def check_dynamics_consistent(state):
    """history 记录了每一步设备设定与温度，且步数等于行动次数。"""
    h = state.get("history", [])
    if len(h) != state["step"]:
        return False
    devs = {"valve", "fan", "chiller"}
    return all(x.get("device") in devs and x.get("value") is not None for x in h)
