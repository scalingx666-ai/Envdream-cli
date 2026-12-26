"""显微成像平台控制：用对焦电机与制冷器把焦点调到 100um 附近并保持样品低温。

State: step, max_steps=6, sensors{focus_um, temp_c, in_focus}, devices{focus_motor(0..100), cooler(0..1)}, history[].
Dynamics per control step:
    focus_um += 0.2 * (focus_motor - 50) + 0.5
    temp_c   += 0.6 - 1.2 * cooler
in_focus = 99.5 <= focus_um <= 100.5
"""
import copy

DEFAULT = {"step": 0, "max_steps": 6,
           "sensors": {"focus_um": 128.0, "temp_c": 25.0, "in_focus": False},
           "devices": {"focus_motor": 50, "cooler": 0},
           "history": []}
RANGES = {"focus_motor": ("int", 0, 100), "cooler": ("int", 0, 1)}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("history", [])

    def get_state(self):
        """返回成像平台状态深拷贝。"""
        return copy.deepcopy(self.state)

    def observe(self):
        """读取当前焦点、温度、是否合焦与剩余步数预算。"""
        return {"step": self.state["step"], "budget_left": self.state["max_steps"] - self.state["step"],
                "sensors": copy.deepcopy(self.state["sensors"]),
                "devices": copy.deepcopy(self.state["devices"])}

    def control(self, device, value):
        """设置一个执行器（focus_motor 0..100 或 cooler 0/1）并推进平台一步。"""
        if device not in self.state["devices"]:
            raise ValueError("unknown device: %s" % device)
        kind, lo, hi = RANGES[device]
        if not isinstance(value, int) or isinstance(value, bool) or value < lo or value > hi:
            raise ValueError("invalid value for %s: %r (int in %d..%d)" % (device, value, lo, hi))
        if self.state["step"] >= self.state["max_steps"]:
            raise ValueError("step budget exhausted (%d steps)" % self.state["max_steps"])
        self.state["devices"][device] = value
        d, s = self.state["devices"], self.state["sensors"]
        s["focus_um"] = round(s["focus_um"] + 0.2 * (d["focus_motor"] - 50) + 0.5, 3)
        s["temp_c"] = round(s["temp_c"] + 0.6 - 1.2 * d["cooler"], 3)
        s["in_focus"] = 99.5 <= s["focus_um"] <= 100.5
        self.state["step"] += 1
        self.state["history"].append({"step": self.state["step"], "device": device, "value": value,
                                      "focus_um": s["focus_um"], "temp_c": s["temp_c"]})
        return {"step": self.state["step"], "sensors": copy.deepcopy(s)}
