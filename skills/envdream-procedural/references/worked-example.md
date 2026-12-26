# 参考示例：procedural

## env.json

```json
{
  "env_id": "subset_sum_generator",
  "method_id": "procedural",
  "topic": "规则化子集和实例生成器",
  "description": "纯规则生成：LCG 从 seed 生成 nums/target，verify 暴力找 witness；无 LLM 参与，同 seed 同实例。",
  "class_name": "Env",
  "tools": [
    "generate",
    "list_instances",
    "verify"
  ],
  "state_keys": [
    "generated",
    "history",
    "next_index",
    "seed",
    "verified"
  ],
  "provenance": [
    {
      "name": "awesome-environment (程序化/规则生成环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "PhantomEnvironments",
      "url": "https://arxiv.org/abs/2609.40221"
    },
    {
      "name": "RandomWorld (Procedural Environment Generation for Tool-Use Agents)",
      "url": "https://arxiv.org/abs/2506.11045"
    },
    {
      "name": "Reasoning Gym",
      "url": "https://arxiv.org/abs/2505.24760"
    },
    {
      "name": "Gym-V",
      "url": "https://arxiv.org/abs/2603.15432"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "用规则生成器生成 5 个互不相同的子集和（subset-sum）实例，然后逐个验证它们可解并记录 witness。不允许手写或改动 seed。",
  "initial_state": {
    "seed": 7,
    "generated": {},
    "verified": {},
    "next_index": 0,
    "history": [
      {
        "op": "seed_loaded",
        "seed": 7
      }
    ]
  }
}
```

## solution.json

```json
[
  {
    "tool": "generate",
    "args": {
      "count": 5
    }
  },
  {
    "tool": "verify",
    "args": {
      "instance_id": "task-1"
    }
  },
  {
    "tool": "verify",
    "args": {
      "instance_id": "task-2"
    }
  },
  {
    "tool": "verify",
    "args": {
      "instance_id": "task-3"
    }
  },
  {
    "tool": "verify",
    "args": {
      "instance_id": "task-4"
    }
  },
  {
    "tool": "verify",
    "args": {
      "instance_id": "task-5"
    }
  }
]
```

## env.py

```python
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
```

## checks.py

```python
"""Checks for procedural: 5 distinct instances, all verified, valid witnesses, deterministic from seed."""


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
    return nums, target


def check_five_instances(state):
    """生成了 5 个实例，id 恰为 task-1..task-5，且 (nums,target) 互不相同。"""
    gen = state.get("generated", {})
    if set(gen) != {"task-%d" % i for i in range(1, 6)}:
        return False
    keys = {(tuple(g["nums"]), g["target"]) for g in gen.values()}
    return len(keys) == 5


def check_all_verified(state):
    """5 个实例都被 verify 过且判为可解。"""
    ver = state.get("verified", {})
    return set(ver) == {"task-%d" % i for i in range(1, 6)} and all(v["solvable"] for v in ver.values())


def check_witnesses_valid(state):
    """每个 witness 都是非空、互异的合法下标子集，且数值和等于 target。"""
    for iid, v in state.get("verified", {}).items():
        inst = state["generated"][iid]
        w = v.get("witness")
        if not w:
            return False
        if len(set(w)) != len(w) or any((not isinstance(i, int)) or i < 0 or i >= len(inst["nums"]) for i in w):
            return False
        if sum(inst["nums"][i] for i in w) != inst["target"]:
            return False
    return True


def check_deterministic_from_seed(state):
    """实例与种子通过规则重算的结果完全一致（证明不是手写实例）。"""
    seed = state["seed"]
    gen = state.get("generated", {})
    if seed != 7:
        return False
    for i, iid in enumerate(sorted(gen), start=1):
        nums, target = _make(seed, i - 1)
        if gen[iid]["nums"] != nums or gen[iid]["target"] != target:
            return False
    return len(gen) == 5
```

