"""procedural example: deterministic subset-sum instance generator driven by rules only (no LLM).

State: seed, generated{id:{nums,target}}, verified{id:{solvable,witness}}, next_index, history.
Tools: generate(count), verify(instance_id), list_instances().
The RNG is an explicit LCG so the same seed always yields the same instances.
"""


def _stream(seed, n):
    x = seed & 0x7FFFFFFF
    out = []
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x)
    return out


def _make(seed, index):
    s = _stream(seed * 1000 + index, 12)
    nums = [1 + (v % 20) for v in s[:5]]
    target = 0
    pool = list(range(5))
    size = 2 + (s[5] % 2)
    for j in range(size):
        target += nums[pool.pop(s[6 + j] % len(pool))]
    return {"nums": nums, "target": target}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"seed": 7, "generated": {}, "verified": {}, "next_index": 0, "history": []}
        else:
            self.state = dict(state)
            self.state.setdefault("seed", 7)
            self.state.setdefault("generated", {})
            self.state.setdefault("verified", {})
            self.state.setdefault("next_index", 0)
            self.state.setdefault("history", [])

    def get_state(self):
        """Return a shallow-deep copy of the generator state."""
        return {"seed": self.state["seed"],
                "generated": {k: dict(v) for k, v in self.state["generated"].items()},
                "verified": {k: dict(v) for k, v in self.state["verified"].items()},
                "next_index": self.state["next_index"],
                "history": list(self.state["history"])}

    def generate(self, count):
        """Generate count distinct subset-sum instances from the seed using the rule generator."""
        if not isinstance(count, int) or isinstance(count, bool) or count < 1 or count > 10:
            raise ValueError("count must be an integer between 1 and 10")
        if len(self.state["generated"]) + count > 10:
            raise ValueError("this environment caps at 10 generated instances")
        ids = []
        for _ in range(count):
            for _try in range(20):
                inst = _make(self.state["seed"], self.state["next_index"])
                self.state["next_index"] += 1
                key = (tuple(inst["nums"]), inst["target"])
                dup = any((tuple(g["nums"]), g["target"]) == key for g in self.state["generated"].values())
                if not dup:
                    break
            iid = "task-%d" % (len(self.state["generated"]) + 1)
            self.state["generated"][iid] = inst
            self.state["history"].append({"op": "generate", "id": iid})
            ids.append(iid)
        return {"ids": ids, "n_generated": len(self.state["generated"])}

    def list_instances(self):
        """List generated instances with their verification status."""
        return {iid: {"nums": list(g["nums"]), "target": g["target"],
                      "verified": iid in self.state["verified"]}
                for iid, g in sorted(self.state["generated"].items())}

    def verify(self, instance_id):
        """Brute-force a witness for an instance: first index subset summing to target."""
        if instance_id not in self.state["generated"]:
            raise ValueError("unknown instance: %s" % instance_id)
        inst = self.state["generated"][instance_id]
        nums, target = inst["nums"], inst["target"]
        witness, solvable = None, False
        n = len(nums)
        for mask in range(1, 1 << n):
            idx = [i for i in range(n) if mask & (1 << i)]
            if sum(nums[i] for i in idx) == target:
                witness, solvable = idx, True
                break
        self.state["verified"][instance_id] = {"solvable": solvable, "witness": witness}
        self.state["history"].append({"op": "verify", "id": instance_id, "solvable": solvable})
        return {"id": instance_id, "solvable": solvable, "witness": witness}
