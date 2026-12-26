"""质控检查：细胞/基因过滤集合正确、被移除记录可复算、过滤器参数留痕。"""

EXPECTED_CELLS = {"C1": (1800, 0.05), "C4": (1500, 0.09), "C5": (1200, 0.02)}
EXPECTED_REMOVED = {"C2": (900, 0.04, {"low_genes"}),
                    "C3": (2100, 0.18, {"high_mito"}),
                    "C6": (700, 0.12, {"low_genes", "high_mito"})}
EXPECTED_GENES = {"G1": 5, "G2": 3, "G4": 2}


def check_cells_filtered(state):
    """剩余细胞恰为 C1、C4、C5，且基因数与线粒体比例未被改动。"""
    cells = state.get("cells", {})
    if set(cells) != set(EXPECTED_CELLS):
        return False
    return all((c.get("n_genes"), c.get("mito_frac")) == EXPECTED_CELLS[cid] for cid, c in cells.items())


def check_removed_recorded(state):
    """被移除的 C2/C3/C6 都有记录，且 n_genes、mito_frac、原因与实际阈值条件一致。"""
    rem = {r.get("id"): r for r in state.get("removed", [])}
    if set(rem) != set(EXPECTED_REMOVED):
        return False
    for cid, (ng, mf, reasons) in EXPECTED_REMOVED.items():
        r = rem[cid]
        if (r.get("n_genes"), r.get("mito_frac")) != (ng, mf):
            return False
        if set(r.get("reasons") or []) != reasons:
            return False
    return True


def check_genes_filtered(state):
    """低表达基因 G3 被移除，剩余 G1、G2、G4。"""
    return state.get("genes") == EXPECTED_GENES


def check_filters_recorded(state):
    """filters 记录了两次过滤的参数（1000/10 与 2）。"""
    f = state.get("filters", [])
    return (len(f) == 2
            and f[0] == {"op": "filter_cells", "min_genes": 1000, "max_mito_pct": 10}
            and f[1] == {"op": "filter_genes", "min_cells": 2})


def check_no_double_filter(state):
    """过滤只发生一次：没有被重复执行。"""
    return len([x for x in state.get("filters", []) if x.get("op") == "filter_cells"]) == 1 \
        and len([x for x in state.get("filters", []) if x.get("op") == "filter_genes"]) == 1
