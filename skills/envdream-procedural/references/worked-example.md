# 参考示例：procedural

## env.json

```json
{
  "env_id": "ls10_trial_randomization",
  "method_id": "procedural",
  "topic": "临床队列随机化（LCG 确定性生成 + 均衡分臂）",
  "description": "规则生成环境：generate_cohort/randomize/balance_check；分配可由 seed 独立复算。",
  "class_name": "Env",
  "tools": [
    "balance_check",
    "generate_cohort",
    "randomize"
  ],
  "state_keys": [
    "allocations",
    "checked",
    "log",
    "patients",
    "seed"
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
  "task": "对临床试验队列做随机化：先用 generate_cohort(5) 生成 5 个受试者 P1–P5，再用 randomize() 按 seed 做均衡分臂（分到 A/B 两臂），最后调 balance_check() 记录均衡检查。不要修改 seed，也不要手动改 patients。",
  "initial_state": {
    "seed": 11,
    "patients": {},
    "allocations": {},
    "checked": false,
    "log": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "generate_cohort",
    "args": {
      "n": 5
    }
  },
  {
    "tool": "randomize",
    "args": {}
  },
  {
    "tool": "balance_check",
    "args": {}
  }
]
```

## env.py

```python
"""临床试验队列随机化：用显式 LCG 从 seed 生成队列并做区组均衡分配。

State: seed, patients{id:{age,sex}}, allocations{id:arm}, checked, log[].
LCG: x = (1103515245*x + 12345) & 0x7fffffff ; 同 seed 必同队列、同分配。
"""
import copy


def _stream(seed, n):
    x = seed & 0x7FFFFFFF
    out = []
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x)
    return out


def _assign(patients, seed):
    ids = sorted(patients)
    keyed = sorted(ids, key=lambda pid: (_stream(seed * 1000 + ids.index(pid), 1)[0] % 1000, pid))
    return {pid: ("A" if i % 2 == 0 else "B") for i, pid in enumerate(keyed)}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"seed": 11, "patients": {}, "allocations": {}, "checked": False, "log": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("patients", {})
            self.state.setdefault("allocations", {})
            self.state.setdefault("checked", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回随机化状态深拷贝。"""
        return copy.deepcopy(self.state)

    def generate_cohort(self, n):
        """按 seed 生成 n 个受试者（n 在 4..8）：年龄 25..69，性别 F/M 由 LCG 决定。"""
        if not isinstance(n, int) or isinstance(n, bool) or not 4 <= n <= 8:
            raise ValueError("n must be an integer in 4..8")
        if self.state["patients"]:
            raise ValueError("cohort already generated")
        s = _stream(self.state["seed"], 2 * n)
        pats = {}
        for i in range(n):
            pats["P%d" % (i + 1)] = {"age": 25 + (s[2 * i] % 45),
                                     "sex": "F" if s[2 * i + 1] % 2 else "M"}
        self.state["patients"] = pats
        self.state["log"].append({"op": "generate_cohort", "n": n})
        return {"n": n, "patients": copy.deepcopy(pats)}

    def randomize(self):
        """对已生成队列做确定性随机化：按 (LCG 分值, id) 排序后交替分到 A/B 臂。"""
        if not self.state["patients"]:
            raise ValueError("no cohort yet; call generate_cohort first")
        if self.state["allocations"]:
            raise ValueError("cohort already randomized")
        self.state["allocations"] = _assign(self.state["patients"], self.state["seed"])
        self.state["log"].append({"op": "randomize"})
        counts = {"A": 0, "B": 0}
        for arm in self.state["allocations"].values():
            counts[arm] += 1
        return {"allocations": dict(self.state["allocations"]), "counts": counts}

    def balance_check(self):
        """检查两臂人数差 <=1 并记录 log。"""
        if not self.state["allocations"]:
            raise ValueError("no allocations yet; call randomize first")
        counts = {"A": 0, "B": 0}
        for arm in self.state["allocations"].values():
            counts[arm] += 1
        balanced = abs(counts["A"] - counts["B"]) <= 1
        self.state["checked"] = True
        self.state["log"].append({"op": "balance_check", "counts": counts, "balanced": balanced})
        return {"counts": counts, "balanced": balanced}
```

## checks.py

```python
"""随机化检查：队列 5 人、全员分臂、两臂均衡、分配可由 seed 复算。"""


def _stream(seed, n):
    x = seed & 0x7FFFFFFF
    out = []
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x)
    return out


def _assign(patients, seed):
    ids = sorted(patients)
    keyed = sorted(ids, key=lambda pid: (_stream(seed * 1000 + ids.index(pid), 1)[0] % 1000, pid))
    return {pid: ("A" if i % 2 == 0 else "B") for i, pid in enumerate(keyed)}


def check_cohort_generated(state):
    """队列恰为 P1..P5，年龄/性别字段完整且与 seed 复算一致。"""
    pats = state.get("patients", {})
    if set(pats) != {"P1", "P2", "P3", "P4", "P5"}:
        return False
    s = _stream(state.get("seed"), 2 * 5)
    for i in range(5):
        exp = {"age": 25 + (s[2 * i] % 45), "sex": "F" if s[2 * i + 1] % 2 else "M"}
        if pats["P%d" % (i + 1)] != exp:
            return False
    return True


def check_allocations_complete_and_deterministic(state):
    """分配覆盖全部受试者，且等于用 seed 独立复算的结果。"""
    alloc = state.get("allocations", {})
    pats = state.get("patients", {})
    return bool(alloc) and set(alloc) == set(pats) and alloc == _assign(pats, state.get("seed"))


def check_balanced_and_checked(state):
    """balance_check 已执行且两臂人数差 <=1。"""
    counts = {"A": 0, "B": 0}
    for arm in state.get("allocations", {}).values():
        counts[arm] = counts.get(arm, 0) + 1
    logs = [e for e in state.get("log", []) if e.get("op") == "balance_check"]
    return state.get("checked") is True and bool(logs) and abs(counts["A"] - counts["B"]) <= 1 \
        and logs[-1].get("balanced") is True


def check_no_tampering(state):
    """基因型/年龄之外的字段没有被塞进来，且 seed 未被改。"""
    pats = state.get("patients", {})
    return state.get("seed") == 11 and all(set(v) == {"age", "sex"} for v in pats.values())
```

