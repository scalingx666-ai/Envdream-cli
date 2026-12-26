"""细胞类型注释：根据 marker 基因分数为 cluster 标注细胞类型。

State: clusters{id:{marker: score}}, labels{}, allowed_labels[], rules{marker_groups}, log[].
Rules: 未知 cluster / 未知 label / 重复注释抛 ValueError。
"""
import copy

MARKER_GROUPS = {"T_cell": ["CD3D", "CD4", "CD8A"], "B_cell": ["MS4A1"],
                 "Monocyte": ["CD14"], "Epithelial": ["EPCAM"]}
ALLOWED = ["B_cell", "Epithelial", "Monocyte", "T_cell"]
DEFAULT = {
    "clusters": {
        "CL1": {"CD3D": 0.9, "CD4": 0.8, "CD8A": 0.1, "EPCAM": 0.0, "CD14": 0.0, "MS4A1": 0.0},
        "CL2": {"CD3D": 0.2, "CD4": 0.1, "CD8A": 0.85, "EPCAM": 0.05, "CD14": 0.0, "MS4A1": 0.0},
        "CL3": {"CD3D": 0.1, "CD4": 0.0, "CD8A": 0.0, "EPCAM": 0.05, "CD14": 0.1, "MS4A1": 0.9},
        "CL4": {"CD3D": 0.0, "CD4": 0.05, "CD8A": 0.0, "EPCAM": 0.1, "CD14": 0.88, "MS4A1": 0.05},
        "CL5": {"CD3D": 0.02, "CD4": 0.0, "CD8A": 0.0, "EPCAM": 0.92, "CD14": 0.05, "MS4A1": 0.0},
    },
    "labels": {},
    "allowed_labels": list(ALLOWED),
    "rules": {"marker_groups": copy.deepcopy(MARKER_GROUPS)},
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("labels", {})
            self.state.setdefault("log", [])

    def get_state(self):
        """返回当前注释状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_clusters(self):
        """列出所有待注释 cluster 的 id。"""
        return {"clusters": sorted(self.state["clusters"]), "allowed_labels": list(self.state["allowed_labels"])}

    def marker_scores(self, cluster):
        """查看某个 cluster 在每个 marker 基因上的分数。"""
        if cluster not in self.state["clusters"]:
            raise ValueError("unknown cluster: %s" % cluster)
        return dict(self.state["clusters"][cluster])

    def annotate(self, cluster, label):
        """为 cluster 指定一个细胞类型标签（每个 cluster 只能注释一次）。"""
        if cluster not in self.state["clusters"]:
            raise ValueError("unknown cluster: %s" % cluster)
        if label not in self.state["allowed_labels"]:
            raise ValueError("unknown label: %s (allowed: %s)" % (label, self.state["allowed_labels"]))
        if cluster in self.state["labels"]:
            raise ValueError("cluster already annotated: %s" % cluster)
        self.state["labels"][cluster] = label
        self.state["log"].append({"op": "annotate", "cluster": cluster, "label": label})
        return {"cluster": cluster, "label": label}

    def unannotated(self):
        """列出还没有注释的 cluster。"""
        return sorted(set(self.state["clusters"]) - set(self.state["labels"]))
