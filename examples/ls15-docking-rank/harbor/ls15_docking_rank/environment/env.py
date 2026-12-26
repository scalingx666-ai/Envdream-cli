"""分子对接候选筛选：按对接打分/氢键数/脂水分配系数阈值挑选候选。

State: thresholds{dock_score_max, hbond_min, clogp_max}, candidates{id:{dock_score,hbond,clogp}}, selected[], finalized, log[].
Rules: select 只接受同时满足三条阈值的候选；重复/未知/不达标抛 ValueError；finalize 后不可再改。
"""
import copy

DEFAULT = {
    "thresholds": {"dock_score_max": -7.5, "hbond_min": 2, "clogp_max": 3.5},
    "candidates": {
        "C1": {"dock_score": -8.2, "hbond": 3, "clogp": 2.1},
        "C2": {"dock_score": -6.9, "hbond": 3, "clogp": 1.5},
        "C3": {"dock_score": -7.8, "hbond": 1, "clogp": 2.0},
        "C4": {"dock_score": -9.1, "hbond": 2, "clogp": 3.8},
        "C5": {"dock_score": -7.6, "hbond": 2, "clogp": 3.0},
    },
    "selected": [],
    "finalized": False,
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("selected", [])
            self.state.setdefault("finalized", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回对接受筛状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_candidates(self):
        """列出全部候选分子的对接指标与当前阈値。"""
        return {"thresholds": dict(self.state["thresholds"]),
                "candidates": copy.deepcopy(self.state["candidates"]),
                "finalized": self.state["finalized"]}

    def _passes(self, cid):
        c = self.state["candidates"][cid]
        t = self.state["thresholds"]
        return c["dock_score"] <= t["dock_score_max"] and c["hbond"] >= t["hbond_min"] \
            and c["clogp"] <= t["clogp_max"]

    def evaluate(self, candidate_id):
        """查看单个候选是否同时满足三条阈值。"""
        if candidate_id not in self.state["candidates"]:
            raise ValueError("unknown candidate: %s" % candidate_id)
        return {"candidate": candidate_id, "passes": self._passes(candidate_id)}

    def select(self, candidate_id):
        """把满足全部阈值的候选加入入选集合（每候选一次，finalize 后禁改）。"""
        if self.state["finalized"]:
            raise ValueError("selection already finalized")
        if candidate_id not in self.state["candidates"]:
            raise ValueError("unknown candidate: %s" % candidate_id)
        if candidate_id in self.state["selected"]:
            raise ValueError("candidate already selected: %s" % candidate_id)
        if not self._passes(candidate_id):
            raise ValueError("candidate %s does not pass the docking thresholds" % candidate_id)
        self.state["selected"].append(candidate_id)
        self.state["log"].append({"op": "select", "id": candidate_id})
        return {"selected": sorted(self.state["selected"])}

    def finalize(self):
        """锁定入选集（空集不允许 finalize）。"""
        if not self.state["selected"]:
            raise ValueError("cannot finalize an empty selection")
        self.state["finalized"] = True
        self.state["log"].append({"op": "finalize", "n": len(self.state["selected"])})
        return {"finalized": True, "selected": sorted(self.state["selected"])}
