"""细胞周期分期：按 S/G2M 打分给细胞分期并统计比例。

State: cells{id:{s_score, g2m_score}}, threshold, phases{}, log[].
Phasing rule: g2m_score >= threshold 且 g2m_score > s_score -> G2M;
              elif s_score >= threshold -> S; else G1.
Rules: 未知 cell、非法 phase、重复分期抛 ValueError。
"""
import copy

DEFAULT = {
    "cells": {
        "C1": {"s_score": 0.1, "g2m_score": 0.05},
        "C2": {"s_score": 0.8, "g2m_score": 0.1},
        "C3": {"s_score": 0.2, "g2m_score": 0.85},
        "C4": {"s_score": 0.15, "g2m_score": 0.12},
        "C5": {"s_score": 0.75, "g2m_score": 0.6},
    },
    "threshold": 0.5,
    "phases": {},
    "log": [],
}
PHASES = ("G1", "S", "G2M")


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("phases", {})
            self.state.setdefault("log", [])

    def get_state(self):
        """返回当前分期状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_cells(self):
        """列出所有细胞 id 与判定阈值。"""
        return {"cells": sorted(self.state["cells"]), "threshold": self.state["threshold"],
                "phases": dict(self.state["phases"])}

    def _phase_for(self, cell):
        c = self.state["cells"][cell]
        t = self.state["threshold"]
        if c["g2m_score"] >= t and c["g2m_score"] > c["s_score"]:
            return "G2M"
        if c["s_score"] >= t:
            return "S"
        return "G1"

    def score_phase(self, cell):
        """查看单个细胞的 S/G2M 分数，以及按规则应判定的相位。"""
        if cell not in self.state["cells"]:
            raise ValueError("unknown cell: %s" % cell)
        c = self.state["cells"][cell]
        return {"cell": cell, "s_score": c["s_score"], "g2m_score": c["g2m_score"],
                "phase": self._phase_for(cell)}

    def assign_phase(self, cell, phase):
        """为细胞指定相位（G1/S/G2M），每个细胞只能分期一次。"""
        if cell not in self.state["cells"]:
            raise ValueError("unknown cell: %s" % cell)
        if phase not in PHASES:
            raise ValueError("invalid phase: %s (must be G1, S or G2M)" % phase)
        if cell in self.state["phases"]:
            raise ValueError("cell already assigned: %s" % cell)
        self.state["phases"][cell] = phase
        self.state["log"].append({"op": "assign_phase", "cell": cell, "phase": phase})
        return {"cell": cell, "phase": phase}

    def proportions(self):
        """统计各相位细胞数与占比（要求至少已有一个细胞被分期）。"""
        if not self.state["phases"]:
            raise ValueError("no cell has been assigned a phase yet")
        counts = {p: sum(1 for v in self.state["phases"].values() if v == p) for p in PHASES}
        total = len(self.state["phases"])
        ratios = {p: round(counts[p] / total, 4) for p in PHASES}
        unassigned = sorted(set(self.state["cells"]) - set(self.state["phases"]))
        self.state["log"].append({"op": "proportions", "counts": dict(counts), "total": total,
                                  "unassigned": unassigned})
        return {"counts": counts, "ratios": ratios, "total": total, "unassigned": unassigned}
