"""结构域注释检查：4 个蛋白都注释且与打分 argmax 一致，打分与家族表未被改。"""
EXPECTED_SCORES = {
    "Pr1": {"Kinase": 0.90, "Ig": 0.10, "ZincFinger": 0.00, "Transporter": 0.05},
    "Pr2": {"Kinase": 0.20, "Ig": 0.85, "ZincFinger": 0.05, "Transporter": 0.00},
    "Pr3": {"Kinase": 0.10, "Ig": 0.05, "ZincFinger": 0.92, "Transporter": 0.00},
    "Pr4": {"Kinase": 0.00, "Ig": 0.10, "ZincFinger": 0.05, "Transporter": 0.88},
}
EXPECTED_ANNOT = {"Pr1": "Kinase", "Pr2": "Ig", "Pr3": "ZincFinger", "Pr4": "Transporter"}


def _argmax(scores):
    return sorted(scores, key=lambda k: (-scores[k], k))[0]


def check_all_annotated(state):
    """4 个蛋白都被注释，无未注释残留。"""
    ann = state.get("annotations", {})
    return set(ann) == set(EXPECTED_SCORES) == set(EXPECTED_ANNOT)


def check_annotation_matches_argmax(state):
    """每个蛋白的注释等于其打分的 argmax，且与期望一致。"""
    ann = state.get("annotations", {})
    for pid, scores in EXPECTED_SCORES.items():
        if _argmax(scores) != EXPECTED_ANNOT[pid] or ann.get(pid) != EXPECTED_ANNOT[pid]:
            return False
    return True


def check_scores_intact(state):
    """所有蛋白的家族打分未被篡改（防作弊）。"""
    return state.get("proteins") == EXPECTED_SCORES


def check_families_intact(state):
    """allowed_families 与 rules 未被篡改，且注释值都在允许集合内。"""
    allowed = ["Ig", "Kinase", "Transporter", "ZincFinger"]
    return state.get("allowed_families") == allowed and state.get("rules") == {"vector": "pick argmax family score"} \
        and all(v in allowed for v in state.get("annotations", {}).values())
