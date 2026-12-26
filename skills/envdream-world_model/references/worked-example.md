# 参考示例：world_model

## env.json

```json
{
  "env_id": "ls08_microscope_control",
  "method_id": "world_model",
  "topic": "显微成像平台对焦与温控（确定性动力学）",
  "description": "动力学环境：observe 读传感器，control 设对焦电机/制冷器并推进一步，焦点与温度按固定公式演化。",
  "class_name": "Env",
  "tools": [
    "control",
    "observe"
  ],
  "state_keys": [
    "devices",
    "history",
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
  "task": "显微成像平台当前焦点 128.0um、温度 25.0°C、6 步预算。请用 control(device, value) 调对焦电机 focus_motor（0-100）和制冷器 cooler（0/1），把焦点调到 99.5–100.5um 之间并把温度降到 24.0°C 以下。每次 control 消耗 1 步。",
  "initial_state": {
    "step": 0,
    "max_steps": 6,
    "sensors": {
      "focus_um": 128,
      "temp_c": 25,
      "in_focus": false
    },
    "devices": {
      "focus_motor": 50,
      "cooler": 0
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
      "device": "focus_motor",
      "value": 12
    }
  },
  {
    "tool": "control",
    "args": {
      "device": "cooler",
      "value": 1
    }
  },
  {
    "tool": "control",
    "args": {
      "device": "cooler",
      "value": 1
    }
  },
  {
    "tool": "control",
    "args": {
      "device": "cooler",
      "value": 1
    }
  }
]
```

## env.py

```python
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
```

## checks.py

```python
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
```

