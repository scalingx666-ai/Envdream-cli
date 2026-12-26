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
