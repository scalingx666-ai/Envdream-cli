"""experience_traj example: execute a strictly ordered passport-renewal procedure and log the trajectory.

State: prereqs{step: [required steps]}, completed[], trajectory[], receipt, notes[].
Tools: observe(), act(step), summary().
act() enforces the precondition graph: unknown step, duplicate step or violated prerequisite raises.
"""
import copy

DEFAULT_PREREQS = {"form": [], "photo": ["form"], "appointment": ["photo"], "payment": ["appointment"]}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"prereqs": copy.deepcopy(DEFAULT_PREREQS), "completed": [],
                          "trajectory": [], "receipt": None, "notes": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("prereqs", copy.deepcopy(DEFAULT_PREREQS))
            self.state.setdefault("completed", [])
            self.state.setdefault("trajectory", [])
            self.state.setdefault("receipt", None)
            self.state.setdefault("notes", [])

    def get_state(self):
        """Return a deep copy of the procedure state."""
        return copy.deepcopy(self.state)

    def observe(self):
        """Return the prerequisites and the steps that are legal right now."""
        done = set(self.state["completed"])
        allowed = [s for s, req in self.state["prereqs"].items()
                   if s not in done and all(r in done for r in req)]
        return {"completed": list(self.state["completed"]), "allowed_next": allowed,
                "remaining": [s for s in self.state["prereqs"] if s not in done]}

    def act(self, step):
        """Perform one step of the procedure if and only if its prerequisites are done."""
        prereqs = self.state["prereqs"]
        if step not in prereqs:
            raise ValueError("unknown step: %s" % step)
        if step in self.state["completed"]:
            raise ValueError("step already completed: %s" % step)
        missing = [r for r in prereqs[step] if r not in self.state["completed"]]
        if missing:
            raise ValueError("step %s is out of order; missing prerequisites: %s" % (step, missing))
        self.state["completed"].append(step)
        self.state["trajectory"].append({"index": len(self.state["trajectory"]) + 1, "action": step,
                                         "result": "ok"})
        effect = {"step": step, "completed": list(self.state["completed"])}
        if step == "payment":
            self.state["receipt"] = "R-1001"
            effect["receipt"] = self.state["receipt"]
        return effect

    def summary(self):
        """Return completed steps, receipt number and trajectory length."""
        return {"completed": list(self.state["completed"]), "receipt": self.state["receipt"],
                "trajectory_len": len(self.state["trajectory"])}
