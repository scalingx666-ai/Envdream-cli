"""显微图像细胞筛选：按面积/圆度/强度阈值挑出可分析图像。

State: thresholds{area_min, area_max, circ_min, intensity_min}, images{id:{area_px, circularity, intensity}}, accepted[], finalized, log[].
Rules: accept 只接受同时满足全部阈值的图像；重复/未知/不达标抛 ValueError；finalize 后禁改。
"""
import copy

DEFAULT = {
    "thresholds": {"area_min": 50, "area_max": 500, "circ_min": 0.6, "intensity_min": 100},
    "images": {
        "I1": {"area_px": 120, "circularity": 0.80, "intensity": 150},
        "I2": {"area_px": 40, "circularity": 0.90, "intensity": 200},
        "I3": {"area_px": 300, "circularity": 0.50, "intensity": 180},
        "I4": {"area_px": 260, "circularity": 0.75, "intensity": 120},
        "I5": {"area_px": 180, "circularity": 0.70, "intensity": 90},
    },
    "accepted": [], "finalized": False, "log": [],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = copy.deepcopy(DEFAULT)
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("accepted", [])
            self.state.setdefault("finalized", False)
            self.state.setdefault("log", [])

    def get_state(self):
        """返回图像筛选状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_images(self):
        """列出全部图像的形态学指标与阈值。"""
        return {"thresholds": dict(self.state["thresholds"]),
                "images": copy.deepcopy(self.state["images"]), "finalized": self.state["finalized"]}

    def _passes(self, iid):
        im = self.state["images"][iid]
        t = self.state["thresholds"]
        return (t["area_min"] <= im["area_px"] <= t["area_max"]
                and im["circularity"] >= t["circ_min"] and im["intensity"] >= t["intensity_min"])

    def evaluate(self, image_id):
        """查看单张图像是否满足面积/圆度/强度三项阈值。"""
        if image_id not in self.state["images"]:
            raise ValueError("unknown image: %s" % image_id)
        return {"image": image_id, "passes": self._passes(image_id)}

    def accept(self, image_id):
        """纳入一张满足全部阈值的图像（每张一次，finalize 后禁改）。"""
        if self.state["finalized"]:
            raise ValueError("selection already finalized")
        if image_id not in self.state["images"]:
            raise ValueError("unknown image: %s" % image_id)
        if image_id in self.state["accepted"]:
            raise ValueError("image already accepted: %s" % image_id)
        if not self._passes(image_id):
            raise ValueError("image %s does not pass the segmentation thresholds" % image_id)
        self.state["accepted"].append(image_id)
        self.state["log"].append({"op": "accept", "id": image_id})
        return {"accepted": sorted(self.state["accepted"])}

    def finalize(self):
        """锁定入选图像集（空集不允许 finalize）。"""
        if not self.state["accepted"]:
            raise ValueError("cannot finalize an empty selection")
        self.state["finalized"] = True
        self.state["log"].append({"op": "finalize", "n": len(self.state["accepted"])})
        return {"finalized": True, "accepted": sorted(self.state["accepted"])}
