"""实验工具图检查：全部解锁并调用、调用/解锁顺序正确、QC 报告精确、world 未改。"""
EXPECTED_REPORT = "ASSAY QC | samples=3 libs=3 status=PASS"


def check_all_tools_unlocked(state):
    """四个工具全部解锁。"""
    return len(state.get("tools", {})) == 4 and all(t["unlocked"] for t in state["tools"].values())


def check_unlock_order(state):
    """解锁顺序为 extract_dna → sequence_lib → qc_report。"""
    return state.get("unlocks") == ["extract_dna", "sequence_lib", "qc_report"]


def check_invocations(state):
    """调用序列：登记 3 个样本后依次 extract_dna / sequence_lib / qc_report。"""
    inv = state.get("invocations", [])
    return inv[:3] == ["register_sample"] * 3 and inv[3:] == ["extract_dna", "sequence_lib", "qc_report"] \
        and len(inv) == 6


def check_report_exact(state):
    """最终报告文本与登记样本数一致且精确匹配。"""
    return (state.get("artifacts") or {}).get("report") == EXPECTED_REPORT


def check_world_intact(state):
    """原始样本表未被篡改（防作弊）。"""
    samples = (state.get("world") or {}).get("samples", [])
    return len(samples) == 3 and [s["id"] for s in samples] == ["S1", "S2", "S3"]
