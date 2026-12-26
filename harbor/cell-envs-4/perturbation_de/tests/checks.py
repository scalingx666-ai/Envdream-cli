"""差异表达检查：候选集恰好为显著基因、已 finalize、阈值与原始数据未被篡改。"""

EXPECTED_GENES = {
    "GENE1": {"log2fc": 1.2, "padj": 0.01},
    "GENE2": {"log2fc": 0.2, "padj": 0.01},
    "GENE3": {"log2fc": -0.9, "padj": 0.04},
    "GENE4": {"log2fc": 1.5, "padj": 0.2},
    "GENE5": {"log2fc": 0.6, "padj": 0.049},
    "GENE6": {"log2fc": -0.3, "padj": 0.001},
}
EXPECTED_THRESHOLDS = {"min_abs_log2fc": 0.5, "max_padj": 0.05}


def check_candidates_exact(state):
    """候选集恰为 GENE1、GENE3、GENE5。"""
    return sorted(state.get("candidates", [])) == ["GENE1", "GENE3", "GENE5"]


def check_finalized(state):
    """候选集已 finalize。"""
    return state.get("finalized") is True


def check_candidates_significant(state):
    """每个候选基因都同时满足 |log2fc|>=0.5 与 padj<=0.05（用原始数据复算）。"""
    c = state.get("candidates", [])
    if not c:
        return False
    t = state.get("thresholds", {})
    if t != EXPECTED_THRESHOLDS:
        return False
    for g in c:
        row = EXPECTED_GENES.get(g)
        if row is None:
            return False
        if abs(row["log2fc"]) < 0.5 or row["padj"] > 0.05:
            return False
    return True


def check_gene_data_intact(state):
    """原始基因效应量/阈值未被改写。"""
    return state.get("genes") == EXPECTED_GENES and state.get("thresholds") == EXPECTED_THRESHOLDS


def check_no_duplicate_candidates(state):
    """候选集没有重复项。"""
    c = state.get("candidates", [])
    return len(c) == len(set(c))
