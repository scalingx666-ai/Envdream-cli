"""selfplay example: designer proposes a grid puzzle (difficulty k) and a solver attempts it.

State: rounds[], pending_design, solver_skill, designs[].
Tools: design(n, k), attempt(strategy), best_solvable(), list_rounds().
Rule: the solver succeeds iff k <= solver_skill and (strategy == "search" or k <= 1).
"""
import copy


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"rounds": [], "pending_design": None, "designs": [], "solver_skill": 3}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("rounds", [])
            self.state.setdefault("pending_design", None)
            self.state.setdefault("designs", [])
            self.state.setdefault("solver_skill", 3)

    def get_state(self):
        """Return a deep copy of the self-play state."""
        return copy.deepcopy(self.state)

    def design(self, n, k):
        """Designer proposes a grid n x n with k obstacles (difficulty = k)."""
        if not isinstance(n, int) or not 3 <= n <= 6:
            raise ValueError("n must be an integer in 3..6")
        if not isinstance(k, int) or not 1 <= k <= n:
            raise ValueError("k must be an integer in 1..n")
        if self.state["pending_design"] is not None:
            raise ValueError("previous design has not been attempted yet")
        self.state["pending_design"] = {"n": n, "k": k}
        self.state["designs"].append({"n": n, "k": k})
        return {"pending": {"n": n, "k": k}, "difficulty": k}

    def attempt(self, strategy):
        """Solver attempts the pending design with a strategy; records the round outcome."""
        pending = self.state["pending_design"]
        if pending is None:
            raise ValueError("no pending design; call design first")
        if strategy not in ("greedy", "search"):
            raise ValueError("unknown strategy: %s" % strategy)
        k = pending["k"]
        success = bool(k <= self.state["solver_skill"] and (strategy == "search" or k <= 1))
        rnd = {"round": len(self.state["rounds"]) + 1, "n": pending["n"], "k": k,
               "strategy": strategy, "success": success}
        self.state["rounds"].append(rnd)
        self.state["pending_design"] = None
        return rnd

    def list_rounds(self):
        """Return all recorded rounds."""
        return copy.deepcopy(self.state["rounds"])

    def best_solvable(self):
        """Return the highest difficulty k that the solver has solved, or None."""
        ks = [r["k"] for r in self.state["rounds"] if r["success"]]
        return max(ks) if ks else None
