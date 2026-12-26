# 参考示例：world_model

## env.json

```json
{
  "env_id": "datacenter_plant",
  "method_id": "world_model",
  "topic": "机房制冷站确定性动力学模拟",
  "description": "隐状态+可观测量+动作：observe 读传感器，control 设执行器并推进确定性动力学一步，记录历史。",
  "class_name": "Env",
  "tools": [
    "control",
    "observe"
  ],
  "state_keys": [
    "devices",
    "history",
    "latent",
    "max_steps",
    "sensors",
    "step"
  ],
  "provenance": [
    {
      "name": "awesome-environment (世界模型/LLM 模拟环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "Simia (Simulating Environments with Reasoning Models)",
      "url": "https://arxiv.org/abs/2511.01824"
    },
    {
      "name": "Qwen-AgentWorld",
      "url": "https://arxiv.org/abs/2606.24597"
    },
    {
      "name": "TRACE",
      "url": "https://arxiv.org/abs/2610.11678"
    },
    {
      "name": "WildAWM (Agent World Model in the Wild)",
      "url": "https://arxiv.org/abs/2610.26828"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "机房制冷站当前温度 34.5°C、告警已触发，步数预算 6 步。请用 control(device, value) 依次调节阀门 valve（0-100）、风机 fan（0-100）和冷水机 chiller（0/1），在预算内把温度降到 24.0°C 以下、湿度不超过 45% 并解除告警。每次 control 调用都会消耗 1 步。",
  "initial_state": {
    "step": 0,
    "max_steps": 6,
    "sensors": {
      "temp_c": 34.5,
      "humidity": 41,
      "alarm": true
    },
    "devices": {
      "valve": 0,
      "fan": 0,
      "chiller": 0
    },
    "latent": {
      "ambient_c": 24
    },
    "history": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "control",
    "args": {
      "device": "valve",
      "value": 100
    }
  },
  {
    "tool": "control",
    "args": {
      "device": "fan",
      "value": 100
    }
  },
  {
    "tool": "control",
    "args": {
      "device": "chiller",
      "value": 1
    }
  }
]
```

## env.py

```python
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
```

## checks.py

```python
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
```

