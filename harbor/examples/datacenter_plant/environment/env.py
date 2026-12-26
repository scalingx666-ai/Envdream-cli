"""world_model example: a datacenter cooling plant with deterministic dynamics.

State: step/max_steps, sensors{temp_c, humidity, alarm}, devices{valve, fan, chiller},
latent{ambient_c}, history[].
Dynamics per control step:
    temp_c   += 0.9 - 0.05*valve - 0.02*fan - 1.5*chiller
    humidity += 0.6 - 0.0005*valve - 0.01*fan - 0.3*chiller
alarm = temp_c >= 32. Every control() call advances one step and consumes budget.
"""
import copy

DEFAULT = {
    "step": 0, "max_steps": 6,
    "sensors": {"temp_c": 34.5, "humidity": 41.0, "alarm": True},
    "devices": {"valve": 0, "fan": 0, "chiller": 0},
    "latent": {"ambient_c": 24.0},
    "history": [],
}
RANGES = {"valve": (0, 100), "fan": (0, 100), "chiller": (0, 1)}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("history", [])
            self.state.setdefault("latent", {"ambient_c": 24.0})

    def get_state(self):
        """Return a deep copy of the plant state."""
        return copy.deepcopy(self.state)

    def observe(self):
        """Read the current sensors (temp_c, humidity, alarm) and remaining step budget."""
        return {"step": self.state["step"], "budget_left": self.state["max_steps"] - self.state["step"],
                "sensors": copy.deepcopy(self.state["sensors"]),
                "devices": copy.deepcopy(self.state["devices"])}

    def control(self, device, value):
        """Set one actuator (valve/fan/chiller) and advance the plant one step."""
        if device not in self.state["devices"]:
            raise ValueError("unknown device: %s" % device)
        lo, hi = RANGES[device]
        if not isinstance(value, int) or isinstance(value, bool) or value < lo or value > hi:
            raise ValueError("invalid value for %s: %r (range %d..%d)" % (device, value, lo, hi))
        if self.state["step"] >= self.state["max_steps"]:
            raise ValueError("step budget exhausted (%d steps)" % self.state["max_steps"])
        self.state["devices"][device] = value
        d = self.state["devices"]
        s = self.state["sensors"]
        temp = s["temp_c"] + 0.9 - 0.05 * d["valve"] - 0.02 * d["fan"] - 1.5 * d["chiller"]
        hum = s["humidity"] + 0.6 - 0.0005 * d["valve"] - 0.01 * d["fan"] - 0.3 * d["chiller"]
        s["temp_c"] = round(max(-10.0, min(80.0, temp)), 3)
        s["humidity"] = round(max(0.0, min(100.0, hum)), 3)
        s["alarm"] = s["temp_c"] >= 32.0
        self.state["step"] += 1
        self.state["history"].append({"step": self.state["step"], "device": device, "value": value,
                                      "temp_c": s["temp_c"], "humidity": s["humidity"]})
        return {"step": self.state["step"], "sensors": copy.deepcopy(s)}
