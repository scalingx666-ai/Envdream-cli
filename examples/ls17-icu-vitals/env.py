"""ICU 生命体征控制：用升压药与补液把 HR/MAP/SpO2 调进目标范围并解除告警。

State: step, max_steps=4, vitals{hr, map, spo2, alarm}, devices{vasopressor(0..10), fluid(0..100)}, history[].
Dynamics per control step:
    hr   += 10 - 6 * vasopressor
    map  += -1 + 3 * vasopressor
    spo2 += 3 - 0.05 * fluid
alarm = hr > 110 or map < 65 or spo2 < 92
"""
import copy

DEFAULT = {"step": 0, "max_steps": 4,
           "vitals": {"hr": 128, "map": 58, "spo2": 93, "alarm": True},
           "devices": {"vasopressor": 0, "fluid": 0}, "history": []}
RANGES = {"vasopressor": (0, 10), "fluid": (0, 100)}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("history", [])

    def get_state(self):
        """返回 ICU 状态深拷贝。"""
        return copy.deepcopy(self.state)

    def observe(self):
        """读取当前生命体征、设备设定与剩余步数。"""
        return {"step": self.state["step"], "budget_left": self.state["max_steps"] - self.state["step"],
                "vitals": copy.deepcopy(self.state["vitals"]),
                "devices": copy.deepcopy(self.state["devices"])}

    def control(self, device, value):
        """设置升压药 vasopressor（0..10）或补液 fluid（0..100）并推进一个时间步。"""
        if device not in self.state["devices"]:
            raise ValueError("unknown device: %s" % device)
        lo, hi = RANGES[device]
        if not isinstance(value, int) or isinstance(value, bool) or value < lo or value > hi:
            raise ValueError("invalid value for %s: %r (int in %d..%d)" % (device, value, lo, hi))
        if self.state["step"] >= self.state["max_steps"]:
            raise ValueError("step budget exhausted (%d steps)" % self.state["max_steps"])
        self.state["devices"][device] = value
        d, v = self.state["devices"], self.state["vitals"]
        v["hr"] = int(round(v["hr"] + 10 - 6 * d["vasopressor"]))
        v["map"] = int(round(v["map"] - 1 + 3 * d["vasopressor"]))
        v["spo2"] = round(v["spo2"] + 3 - 0.05 * d["fluid"], 2)
        v["alarm"] = bool(v["hr"] > 110 or v["map"] < 65 or v["spo2"] < 92)
        self.state["step"] += 1
        self.state["history"].append({"step": self.state["step"], "device": device, "value": value,
                                      "hr": v["hr"], "map": v["map"], "spo2": v["spo2"], "alarm": v["alarm"]})
        return {"step": self.state["step"], "vitals": copy.deepcopy(v)}
