# 参考示例：embodied_multiagent

## env.json

```json
{
  "env_id": "warehouse_two_robots",
  "method_id": "embodied_multiagent",
  "topic": "双机器人仓库投递协作",
  "description": "网格多智能体环境：move/pick/drop 校验边界、障碍、互斥与步数预算；checks 校验投递、回站、事件链与防篡改。",
  "class_name": "Env",
  "tools": [
    "drop",
    "look",
    "move",
    "pick"
  ],
  "state_keys": [
    "boxes",
    "chargers",
    "drop_zones",
    "events",
    "grid",
    "max_steps",
    "obstacles",
    "robots",
    "steps"
  ],
  "provenance": [
    {
      "name": "awesome-environment (具身与多智能体/社会模拟环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "ProcTHOR",
      "url": "https://arxiv.org/abs/2206.06994"
    },
    {
      "name": "Habitat 3.0",
      "url": "https://arxiv.org/abs/2310.13724"
    },
    {
      "name": "BEHAVIOR-1K",
      "url": "https://arxiv.org/abs/2403.09227"
    },
    {
      "name": "MineDojo",
      "url": "https://arxiv.org/abs/2206.08853"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "仓库里两台机器人协作：把货箱 b1（起点 (2,0)）搬到投放区 d1（(3,0)）并从 r1 手上放下，然后 r1 回到自己的充电位 (3,1)、r2 回到 (0,2)。总步数不超过 10，注意 (1,1) 是障碍、两台机器人不能同格、放下前必须真正 pick。",
  "initial_state": {
    "grid": {
      "w": 4,
      "h": 3
    },
    "obstacles": [
      [
        1,
        1
      ]
    ],
    "robots": {
      "r1": {
        "pos": [
          0,
          0
        ],
        "carrying": null
      },
      "r2": {
        "pos": [
          3,
          2
        ],
        "carrying": null
      }
    },
    "boxes": {
      "b1": {
        "pos": [
          2,
          0
        ],
        "delivered": false
      }
    },
    "drop_zones": {
      "d1": {
        "pos": [
          3,
          0
        ]
      }
    },
    "chargers": {
      "r1": [
        3,
        1
      ],
      "r2": [
        0,
        2
      ]
    },
    "steps": 0,
    "max_steps": 10,
    "events": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "move",
    "args": {
      "robot": "r1",
      "dx": 1,
      "dy": 0
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r1",
      "dx": 1,
      "dy": 0
    }
  },
  {
    "tool": "pick",
    "args": {
      "robot": "r1"
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r1",
      "dx": 1,
      "dy": 0
    }
  },
  {
    "tool": "drop",
    "args": {
      "robot": "r1"
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r1",
      "dx": 0,
      "dy": 1
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r2",
      "dx": -1,
      "dy": 0
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r2",
      "dx": -1,
      "dy": 0
    }
  },
  {
    "tool": "move",
    "args": {
      "robot": "r2",
      "dx": -1,
      "dy": 0
    }
  }
]
```

## env.py

```python
"""embodied_multiagent example: two warehouse robots must deliver one box and return to chargers.

State: grid{w,h}, obstacles[[x,y]], robots{id:{pos,carrying}}, boxes{id:{pos,delivered}},
drop_zones{id:{pos}}, chargers{id:[x,y]}, steps, max_steps, events[].
Tools: look(), move(robot, dx, dy), pick(robot), drop(robot).
Rules: bounds, obstacles, no two robots on one tile, step budget, pick only when a box is on the tile,
drop only on a drop zone while carrying.
"""
import copy

DEFAULT = {
    "grid": {"w": 4, "h": 3},
    "obstacles": [[1, 1]],
    "robots": {"r1": {"pos": [0, 0], "carrying": None}, "r2": {"pos": [3, 2], "carrying": None}},
    "boxes": {"b1": {"pos": [2, 0], "delivered": False}},
    "drop_zones": {"d1": {"pos": [3, 0]}},
    "chargers": {"r1": [3, 1], "r2": [0, 2]},
    "steps": 0,
    "max_steps": 10,
    "events": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("events", [])

    def get_state(self):
        """Return a deep copy of the warehouse state."""
        return copy.deepcopy(self.state)

    def look(self):
        """Observe robots, boxes, drop zones, chargers and remaining step budget."""
        return {"robots": copy.deepcopy(self.state["robots"]), "boxes": copy.deepcopy(self.state["boxes"]),
                "drop_zones": copy.deepcopy(self.state["drop_zones"]), "chargers": copy.deepcopy(self.state["chargers"]),
                "steps": self.state["steps"], "budget_left": self.state["max_steps"] - self.state["steps"]}

    def _robot(self, rid):
        if rid not in self.state["robots"]:
            raise ValueError("unknown robot: %s" % rid)
        return self.state["robots"][rid]

    def move(self, robot, dx, dy):
        """Move a robot one tile; bounds, obstacles, other robots and the step budget are enforced."""
        r = self._robot(robot)
        if not isinstance(dx, int) or not isinstance(dy, int) or abs(dx) > 1 or abs(dy) > 1 or (dx == 0 and dy == 0):
            raise ValueError("dx/dy must be in {-1,0,1} and not both zero")
        if self.state["steps"] >= self.state["max_steps"]:
            raise ValueError("step budget exhausted (%d steps)" % self.state["max_steps"])
        x, y = r["pos"][0] + dx, r["pos"][1] + dy
        g = self.state["grid"]
        if not (0 <= x < g["w"] and 0 <= y < g["h"]):
            raise ValueError("move out of grid: (%d,%d)" % (x, y))
        if [x, y] in self.state["obstacles"]:
            raise ValueError("tile (%d,%d) is an obstacle" % (x, y))
        for other, o in self.state["robots"].items():
            if other != robot and o["pos"] == [x, y]:
                raise ValueError("tile (%d,%d) is occupied by %s" % (x, y, other))
        r["pos"] = [x, y]
        if r.get("carrying"):
            self.state["boxes"][r["carrying"]]["pos"] = [x, y]
        self.state["steps"] += 1
        self.state["events"].append({"op": "move", "robot": robot, "to": [x, y], "step": self.state["steps"]})
        return {"robot": robot, "pos": [x, y], "steps": self.state["steps"]}

    def pick(self, robot):
        """Pick up the box on the robot's current tile."""
        r = self._robot(robot)
        if r.get("carrying"):
            raise ValueError("robot %s already carries %s" % (robot, r["carrying"]))
        here = [b for b, box in self.state["boxes"].items()
                if box["pos"] == r["pos"] and not box["delivered"]]
        if not here:
            raise ValueError("no box on tile %s" % r["pos"])
        box_id = sorted(here)[0]
        r["carrying"] = box_id
        self.state["events"].append({"op": "pick", "robot": robot, "box": box_id})
        return {"robot": robot, "carrying": box_id}

    def drop(self, robot):
        """Drop the carried box if the robot stands on a drop zone."""
        r = self._robot(robot)
        box_id = r.get("carrying")
        if not box_id:
            raise ValueError("robot %s is not carrying anything" % robot)
        zones = [z for z, d in self.state["drop_zones"].items() if d["pos"] == r["pos"]]
        if not zones:
            raise ValueError("tile %s is not a drop zone" % r["pos"])
        box = self.state["boxes"][box_id]
        box["pos"] = list(r["pos"])
        box["delivered"] = True
        box["dropped_at"] = sorted(zones)[0]
        r["carrying"] = None
        self.state["events"].append({"op": "drop", "robot": robot, "box": box_id, "zone": sorted(zones)[0]})
        return {"robot": robot, "box": box_id, "delivered": True, "zone": sorted(zones)[0]}
```

## checks.py

```python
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
```

