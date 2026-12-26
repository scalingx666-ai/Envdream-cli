"""单细胞 RNA-seq 质控：过滤低质量细胞与低表达基因。

State: cells{id:{n_genes, mito_frac}}, genes{gene: 表达该基因的细胞数}, removed[], filters[], log[].
Rules: 阈值非法/重复过滤/未知基因抛 ValueError；被移除的细胞连同原因写入 removed。
"""
import copy

DEFAULT = {
    "cells": {
        "C1": {"n_genes": 1800, "mito_frac": 0.05},
        "C2": {"n_genes": 900, "mito_frac": 0.04},
        "C3": {"n_genes": 2100, "mito_frac": 0.18},
        "C4": {"n_genes": 1500, "mito_frac": 0.09},
        "C5": {"n_genes": 1200, "mito_frac": 0.02},
        "C6": {"n_genes": 700, "mito_frac": 0.12},
    },
    "genes": {"G1": 5, "G2": 3, "G3": 0, "G4": 2},
    "removed": [],
    "filters": [],
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("removed", [])
            self.state.setdefault("filters", [])
            self.state.setdefault("log", [])

    def get_state(self):
        """返回当前质控状态的深拷贝。"""
        return copy.deepcopy(self.state)

    def inspect_matrix(self):
        """查看当前细胞表（n_genes / mito_frac）与基因表达细胞数。"""
        return {"n_cells": len(self.state["cells"]), "n_genes": len(self.state["genes"]),
                "cells": {cid: dict(c) for cid, c in self.state["cells"].items()},
                "genes": dict(self.state["genes"])}

    def filter_cells(self, min_genes, max_mito_pct):
        """按 n_genes >= min_genes 且 mito_frac*100 <= max_mito_pct 过滤细胞，被移除的细胞写入 removed。"""
        if not isinstance(min_genes, int) or isinstance(min_genes, bool) or min_genes < 0:
            raise ValueError("min_genes must be a non-negative integer")
        if not isinstance(max_mito_pct, (int, float)) or isinstance(max_mito_pct, bool) \
                or not 0 <= max_mito_pct <= 100:
            raise ValueError("max_mito_pct must be in [0, 100]")
        if any(f.get("op") == "filter_cells" for f in self.state["filters"]):
            raise ValueError("cells have already been filtered")
        removed_ids = []
        for cid in sorted(self.state["cells"]):
            c = self.state["cells"][cid]
            reasons = []
            if c["n_genes"] < min_genes:
                reasons.append("low_genes")
            if round(c["mito_frac"] * 100, 6) > max_mito_pct:
                reasons.append("high_mito")
            if reasons:
                removed_ids.append(cid)
                self.state["removed"].append({"id": cid, "n_genes": c["n_genes"],
                                              "mito_frac": c["mito_frac"], "reasons": reasons})
        for cid in removed_ids:
            self.state["cells"].pop(cid, None)
        self.state["filters"].append({"op": "filter_cells", "min_genes": min_genes,
                                      "max_mito_pct": max_mito_pct})
        self.state["log"].append({"op": "filter_cells", "removed": removed_ids})
        return {"removed": removed_ids, "remaining": sorted(self.state["cells"])}

    def filter_genes(self, min_cells):
        """移除表达细胞数低于 min_cells 的基因。"""
        if not isinstance(min_cells, int) or isinstance(min_cells, bool) or min_cells < 0:
            raise ValueError("min_cells must be a non-negative integer")
        if any(f.get("op") == "filter_genes" for f in self.state["filters"]):
            raise ValueError("genes have already been filtered")
        dropped = sorted(g for g, n in self.state["genes"].items() if n < min_cells)
        for g in dropped:
            self.state["genes"].pop(g, None)
        self.state["filters"].append({"op": "filter_genes", "min_cells": min_cells})
        self.state["log"].append({"op": "filter_genes", "dropped": dropped})
        return {"dropped": dropped, "remaining_genes": sorted(self.state["genes"])}

    def summary(self):
        """汇总当前细胞数、基因数与已应用过滤器。"""
        return {"n_cells": len(self.state["cells"]), "n_genes": len(self.state["genes"]),
                "cells": sorted(self.state["cells"]), "genes": sorted(self.state["genes"]),
                "removed": [r["id"] for r in self.state["removed"]],
                "filters": copy.deepcopy(self.state["filters"])}
