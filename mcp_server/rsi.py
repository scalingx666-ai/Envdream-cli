"""Recursive Self-Improvement (RSI) loop for environment synthesis quality.

Each rsi_step:
  1. audits every examples/ls* with review.review_run -> avg score / verdicts / flag counts;
  2. derives generation constraints from the observed flags (constraint templates below);
  3. evolves the operator pipeline (pipelines/env-quality.json) by appending a filter for each
     flag that the pipeline does not cover yet (datajuicer-style learned ops);
  4. persists the round in rsi/state.json, writes catalog/rsi_constraints.json (consumed by
     plan_run / plan_batch so the next generator round sees the constraints) and a round report.
The loop is recursive: the next generation round fixes the flagged defects, the next audit sees
fewer flags, new constraints/ops are added, and the quality floor keeps rising.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402
import ops  # noqa: E402
import review as rev  # noqa: E402

FLAG_CONSTRAINTS = {
    "no_data_source": "env.json 必须声明 data_source{dataset, accession, metric}，初始状态数值须来自真实实测数据（实体≥15、数值字段≥25、去重值≥10）",
    "hardcoded_entity_ids_in_checks": "checks 禁止用字面量实体 id（C1/P1/S1…）逐条比对，必须写 _helper 从 state 重算",
    "vacuous_check_on_empty_state": "每条 check 对空 state {} 必须返回 False 且不抛异常（用 bool(state.get(...)) 守卫）",
    "redundant_solution_steps": "solution 每步都必须不可省略：删掉任意一步后终态不得全绿",
    "checks_insensitive_to_state": "至少半数被 solution 修改的 state 键还原为初态后，必须打挂至少一条 check",
    "initial_state_all_passing": "初始状态不得所有 check 全真（保留性检查可以为真，但至少一条必须为假）",
    "final_state_not_passing": "参考解回放后的终态所有 check 必须全真",
}
FLAG_FILTER_OPS = {
    "no_data_source": {"name": "filter_has_data_source"},
    "hardcoded_entity_ids_in_checks": {"name": "filter_max_literal_ids", "max_literal_ids": 0},
    "vacuous_check_on_empty_state": {"name": "filter_flags_absent", "banned": ["vacuous_check_on_empty_state"]},
    "redundant_solution_steps": {"name": "filter_flags_absent", "banned": ["redundant_solution_steps"]},
    "checks_insensitive_to_state": {"name": "filter_min_sensitivity", "min_ratio": 0.5},
    "initial_state_all_passing": {"name": "filter_verdict", "verdicts": ["pass"]},
    "final_state_not_passing": {"name": "filter_verdict", "verdicts": ["pass"]},
}
PIPELINE_PATH = os.path.join("pipelines", "env-quality.json")


def dataset_from_examples(root):
    items = []
    ex = os.path.join(root, "examples")
    if not os.path.isdir(ex):
        return items
    for name in sorted(os.listdir(ex)):
        d = os.path.join(ex, name)
        if not name.startswith("ls") or not os.path.isdir(d):
            continue
        rep = rev.review_run(root, d)
        if not rep.get("ok"):
            continue
        scen = rev._read_json(os.path.join(d, "scenario.json"), {}) or {}
        m = rep["metrics"]
        items.append({"task": name, "task_id": name, "method_id": rep.get("method_id"),
                      "score": rep["score"], "verdict": rep["verdict"], "flags": rep["flags"],
                      "dimensions": rep["dimensions"], "entities": m["entities"],
                      "has_data_source": m["has_data_source"], "literal_ids": len(m["literal_id_refs"]),
                      "sensitivity": m["sensitivity_ratio"], "n_checks": m["n_checks"],
                      "n_tools": m["n_tools"], "n_steps": m["n_solution_steps"],
                      "task_text": (scen.get("task") or "")[:400], "domain": "life_science"})
    return items


def _state(root):
    p = os.path.join(root, "rsi", "state.json")
    return rev._read_json(p, None) or {"round": 0, "history": [], "constraints": [], "learned_ops": []}


def _ensure_pipeline_ops(root, flags_new):
    path = os.path.join(root, PIPELINE_PATH)
    cfg = rev._read_json(path, {"pipeline": []}) or {"pipeline": []}
    have = {(s.get("name"), json.dumps(s.get("banned")) if "banned" in s else s.get("min_ratio") or s.get("max_literal_ids"))
            for s in cfg["pipeline"]}
    added = []
    insert_at = next((i for i, s in enumerate(cfg["pipeline"]) if s.get("name") == "filter_min_score"),
                     len(cfg["pipeline"]))
    for flag in flags_new:
        spec = FLAG_FILTER_OPS.get(flag)
        if not spec:
            continue
        key = (spec["name"], json.dumps(spec.get("banned")) if "banned" in spec else spec.get("min_ratio") or spec.get("max_literal_ids"))
        if key in have:
            continue
        cfg["pipeline"].insert(insert_at, dict(spec))
        insert_at += 1
        have.add(key)
        added.append(spec)
    if added:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return added


def rsi_step(root):
    state = _state(root)
    items = dataset_from_examples(root)
    if not items:
        return {"ok": False, "errors": ["no reviewed examples found"]}
    flag_counts = {}
    verdicts = {}
    for it in items:
        verdicts[it["verdict"]] = verdicts.get(it["verdict"], 0) + 1
        for f in it["flags"]:
            flag_counts[f] = flag_counts.get(f, 0) + 1
    avg = round(sum(it["score"] for it in items) / len(items), 1)
    prev = state["history"][-1] if state["history"] else None
    new_round = state.get("round", 0) + 1
    known = set(state.get("constraints", []))
    added_constraints = []
    for flag in sorted(flag_counts):
        c = FLAG_CONSTRAINTS.get(flag)
        if c and c not in known:
            added_constraints.append(c)
            known.add(c)
    learned_ops = _ensure_pipeline_ops(root, sorted(flag_counts))
    state["round"] = new_round
    state.setdefault("constraints", []).extend(added_constraints)
    state.setdefault("learned_ops", []).extend(learned_ops)
    entry = {"round": new_round, "ts": int(time.time()), "n_envs": len(items), "avg_score": avg,
             "verdicts": verdicts, "flag_counts": dict(sorted(flag_counts.items(), key=lambda kv: -kv[1])),
             "new_constraints": added_constraints, "new_ops": learned_ops,
             "prev_avg_score": (prev or {}).get("avg_score")}
    state["history"].append(entry)
    os.makedirs(os.path.join(root, "rsi"), exist_ok=True)
    with open(os.path.join(root, "rsi", "state.json"), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")
    cat = os.path.join(root, "catalog", "rsi_constraints.json")
    with open(cat, "w", encoding="utf-8") as f:
        json.dump({"round": new_round, "constraints": state["constraints"],
                   "learned_ops": state["learned_ops"], "avg_score": avg}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    lines = ["# RSI 第 %d 轮（Recursive Self-Improvement）" % new_round, "",
             "- 审计环境数：%d；平均分：%.1f（上一轮：%s）" % (
                 len(items), avg, entry["prev_avg_score"] if entry["prev_avg_score"] is not None else "—"),
             "- 判定分布：" + "，".join("%s=%d" % (k, v) for k, v in verdicts.items()),
             "- flags 频次：" + "，".join("%s=%d" % (k, v) for k, v in entry["flag_counts"].items()), "",
             "## 本轮新学到的生成约束（注入下一轮 seed / 生成者提示）"]
    for c in added_constraints or ["（无新增）"]:
        lines.append("- " + c)
    lines += ["", "## 本轮自动追加的算子（pipelines/env-quality.json）"]
    for o in learned_ops or [{"name": "（无新增）"}]:
        lines.append("- " + json.dumps(o, ensure_ascii=False))
    lines += ["", "## 下一轮生成指令", "",
              "- 生成者（envdream-<method>）在写新环境时必须满足上面全部约束；",
              "- 检查者（envdream-checker）用 quality_review 逐条复核，verdict=pass 才能 export；",
              "- 重新运行 tools/review_examples.py 与 tools/rsi_loop.py --once 观察均分与 flags 是否下降。", ""]
    rp = os.path.join(root, "reports", "rsi_round-%02d.md" % new_round)
    with open(rp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return {"ok": True, "round": new_round, "avg_score": avg, "verdicts": verdicts,
            "flag_counts": entry["flag_counts"], "new_constraints": added_constraints,
            "new_ops": learned_ops, "report": rp, "state": os.path.join(root, "rsi", "state.json")}


def rsi_status(root):
    st = _state(root)
    return {"round": st.get("round", 0), "constraints": len(st.get("constraints", [])),
            "learned_ops": st.get("learned_ops", []), "history": st.get("history", [])[-5:]}
