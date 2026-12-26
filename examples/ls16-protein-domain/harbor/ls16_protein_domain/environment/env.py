"""蛋白结构域注释：按各家族打分把蛋白标注到最可能的家族。

State: proteins{id:{family:score}}, annotations{}, allowed_families[], rules{family_markers}, log[].
Rules: 未知蛋白/未知家族/重复注释抛 ValueError；每个蛋白只允许注释一次。
"""
import copy

FAMILIES = ["Ig", "Kinase", "Transporter", "ZincFinger"]
DEFAULT = {
    "proteins": {
        "Pr1": {"Kinase": 0.90, "Ig": 0.10, "ZincFinger": 0.00, "Transporter": 0.05},
        "Pr2": {"Kinase": 0.20, "Ig": 0.85, "ZincFinger": 0.05, "Transporter": 0.00},
        "Pr3": {"Kinase": 0.10, "Ig": 0.05, "ZincFinger": 0.92, "Transporter": 0.00},
        "Pr4": {"Kinase": 0.00, "Ig": 0.10, "ZincFinger": 0.05, "Transporter": 0.88},
    },
    "annotations": {},
    "allowed_families": list(FAMILIES),
    "rules": {"vector": "pick argmax family score"},
    "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("annotations", {})
            self.state.setdefault("log", [])

    def get_state(self):
        """返回注释状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_proteins(self):
        """列出待注释蛋白与允许的家族列表。"""
        return {"proteins": sorted(self.state["proteins"]),
                "allowed_families": list(self.state["allowed_families"])}

    def domain_scores(self, protein_id):
        """查看单个蛋白在每个结构域家族上的打分。"""
        if protein_id not in self.state["proteins"]:
            raise ValueError("unknown protein: %s" % protein_id)
        return dict(self.state["proteins"][protein_id])

    def annotate(self, protein_id, family):
        """为蛋白指定一个结构域家族（每个蛋白只能注释一次）。"""
        if protein_id not in self.state["proteins"]:
            raise ValueError("unknown protein: %s" % protein_id)
        if family not in self.state["allowed_families"]:
            raise ValueError("unknown family: %s (allowed: %s)" % (family, self.state["allowed_families"]))
        if protein_id in self.state["annotations"]:
            raise ValueError("protein already annotated: %s" % protein_id)
        self.state["annotations"][protein_id] = family
        self.state["log"].append({"op": "annotate", "protein": protein_id, "family": family})
        return {"protein": protein_id, "family": family}

    def unannotated(self):
        """列出尚未注释的蛋白。"""
        return sorted(set(self.state["proteins"]) - set(self.state["annotations"]))
