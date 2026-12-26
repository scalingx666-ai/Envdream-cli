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
