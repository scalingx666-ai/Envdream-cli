"""注释检查：5 个 cluster 都注释且与 marker 分数一致，分数与标签表未被篡改。"""

EXPECTED_SCORES = {
    "CL1": {"CD3D": 0.9, "CD4": 0.8, "CD8A": 0.1, "EPCAM": 0.0, "CD14": 0.0, "MS4A1": 0.0},
    "CL2": {"CD3D": 0.2, "CD4": 0.1, "CD8A": 0.85, "EPCAM": 0.05, "CD14": 0.0, "MS4A1": 0.0},
    "CL3": {"CD3D": 0.1, "CD4": 0.0, "CD8A": 0.0, "EPCAM": 0.05, "CD14": 0.1, "MS4A1": 0.9},
    "CL4": {"CD3D": 0.0, "CD4": 0.05, "CD8A": 0.0, "EPCAM": 0.1, "CD14": 0.88, "MS4A1": 0.05},
    "CL5": {"CD3D": 0.02, "CD4": 0.0, "CD8A": 0.0, "EPCAM": 0.92, "CD14": 0.05, "MS4A1": 0.0},
}
EXPECTED_LABELS = {"CL1": "T_cell", "CL2": "T_cell", "CL3": "B_cell", "CL4": "Monocyte", "CL5": "Epithelial"}
GROUPS = {"T_cell": ["CD3D", "CD4", "CD8A"], "B_cell": ["MS4A1"], "Monocyte": ["CD14"], "Epithelial": ["EPCAM"]}


def _expected_label(cluster):
    best = {}
    for label, markers in GROUPS.items():
        best[label] = max(EXPECTED_SCORES[cluster][m] for m in markers)
    return max(sorted(best), key=lambda k: best[k])


def check_all_annotated(state):
    """5 个 cluster 全部被注释，且没有未注释残留。"""
    labels = state.get("labels", {})
    clusters = state.get("clusters", {})
    return set(labels) == set(clusters) and set(labels) == set(EXPECTED_LABELS)


def check_labels_match_markers(state):
    """标签符合 marker 规则（由分数最高者的 marker 组决定），且与期望一致。"""
    labels = state.get("labels", {})
    for cid, exp in EXPECTED_LABELS.items():
        derived = _expected_label(cid)
        if derived != exp:
            return False
        if labels.get(cid) != exp:
            return False
    return True


def check_marker_scores_intact(state):
    """所有 marker 分数与初始快照一致（未被改写）。"""
    return state.get("clusters") == EXPECTED_SCORES


def check_labels_and_rules_intact(state):
    """allowed_labels 与 marker_groups 未被修改，标签取值都在允许集合内。"""
    allowed = ["B_cell", "Epithelial", "Monocyte", "T_cell"]
    rules = (state.get("rules") or {}).get("marker_groups")
    labels = state.get("labels", {})
    return state.get("allowed_labels") == allowed and rules == GROUPS \
        and all(v in allowed for v in labels.values())
