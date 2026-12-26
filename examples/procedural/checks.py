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
