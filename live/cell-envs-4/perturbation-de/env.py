"""药物扰动差异表达：按阈值挑选显著基因并形成候选集。

State: thresholds{min_abs_log2fc, max_padj}, genes{gene:{log2fc,padj}}, candidates[], finalized, log[].
Rules: 未知基因、重复加候选、不满足阈值的基因、已 finalize 后再改动 都抛 ValueError。
"""
import copy

DEFAULT = {
    "thresholds": {"min_abs_log2fc": 0.5, "max_padj": 0.05},
    "genes": {
        "GENE1": {"log2fc": 1.2, "padj": 0.01},
        "GENE2": {"log2fc": 0.2, "padj": 0.01},
        "GENE3": {"log2fc": -0.9, "padj": 0.04},
        "GENE4": {"log2fc": 1.5, "padj": 0.2},
        "GENE5": {"log2fc": 0.6, "padj": 0.049},
        "GENE6": {"log2fc": -0.3, "padj": 0.001},
    },
    "candidates": [],
    "finalized": False,
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("candidates", [])
            self.state.setdefault("finalized", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回当前差异表达状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_genes(self):
        """列出所有基因的 log2fc 与 padj，以及当前阈值。"""
        return {"thresholds": dict(self.state["thresholds"]),
                "genes": copy.deepcopy(self.state["genes"]),
                "finalized": self.state["finalized"]}

    def _significant(self, gene):
        t = self.state["thresholds"]
        g = self.state["genes"][gene]
        return abs(g["log2fc"]) >= t["min_abs_log2fc"] and g["padj"] <= t["max_padj"]

    def compute_de(self, gene):
        """查看单个基因的效应量与校正 p 值，并给出是否达到显著阈值。"""
        if gene not in self.state["genes"]:
            raise ValueError("unknown gene: %s" % gene)
        g = self.state["genes"][gene]
        return {"gene": gene, "log2fc": g["log2fc"], "padj": g["padj"],
                "significant": self._significant(gene)}

    def add_candidate(self, gene):
        """把满足显著阈值的基因加入候选集（每个基因一次）。"""
        if self.state["finalized"]:
            raise ValueError("candidate set is already finalized")
        if gene not in self.state["genes"]:
            raise ValueError("unknown gene: %s" % gene)
        if gene in self.state["candidates"]:
            raise ValueError("gene already in candidates: %s" % gene)
        if not self._significant(gene):
            raise ValueError("gene %s does not pass thresholds (needs |log2fc|>=%.2f and padj<=%.2f)"
                             % (gene, self.state["thresholds"]["min_abs_log2fc"],
                                self.state["thresholds"]["max_padj"]))
        self.state["candidates"].append(gene)
        self.state["log"].append({"op": "add_candidate", "gene": gene})
        return {"candidates": sorted(self.state["candidates"]), "n": len(self.state["candidates"])}

    def finalize(self):
        """锁定候选集（候选集为空时不允许 finalize）。"""
        if not self.state["candidates"]:
            raise ValueError("cannot finalize an empty candidate set")
        self.state["finalized"] = True
        self.state["log"].append({"op": "finalize", "n": len(self.state["candidates"])})
        return {"finalized": True, "candidates": sorted(self.state["candidates"])}
