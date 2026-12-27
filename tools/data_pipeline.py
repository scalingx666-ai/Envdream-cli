#!/usr/bin/env python3
"""Run a DataJuicer-style operator pipeline over reviewed life-science examples.

Usage:
  python3 tools/data_pipeline.py                      # review all examples/ls*, apply pipelines/env-quality.json
  python3 tools/data_pipeline.py --config pipelines/env-quality.json --out datasets/curated.jsonl
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
import review as rev  # noqa: E402
import ops  # noqa: E402


def dataset_from_examples(root):
    items = []
    ex = os.path.join(root, "examples")
    for name in sorted(os.listdir(ex)):
        d = os.path.join(ex, name)
        if not name.startswith("ls") or not os.path.isdir(d):
            continue
        rep = rev.review_run(root, d)
        if not rep.get("ok"):
            continue
        scen = json.load(open(os.path.join(d, "scenario.json"), encoding="utf-8"))
        m = rep["metrics"]
        items.append({
            "task": name, "task_id": name, "method_id": rep.get("method_id"),
            "score": rep["score"], "verdict": rep["verdict"], "flags": rep["flags"],
            "dimensions": rep["dimensions"], "entities": m["entities"],
            "has_data_source": m["has_data_source"], "literal_ids": len(m["literal_id_refs"]),
            "sensitivity": m["sensitivity_ratio"], "n_checks": m["n_checks"],
            "n_tools": m["n_tools"], "n_steps": m["n_solution_steps"],
            "task_text": (scen.get("task") or "")[:400],
            "domain": "life_science",
        })
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--config", default=os.path.join(ROOT, "pipelines", "env-quality.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "datasets", "curated.jsonl"))
    a = ap.parse_args()
    dataset = dataset_from_examples(a.root)
    specs = json.load(open(a.config, encoding="utf-8"))["pipeline"] if os.path.exists(a.config) else []
    kept, stats, dropped = ops.run_pipeline(dataset, specs)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for it in kept:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print("dataset: %d items -> kept %d, dropped %d" % (len(dataset), len(kept), len(dropped)))
    for st in stats:
        print("  %-28s %-13s total=%2d kept=%2d removed=%2d (%.1f ms)" % (
            st["op"], st["kind"], st["total"], st["kept"], st["removed"], st["time_ms"]))
    if dropped:
        print("dropped:", dropped)
    lines = ["# 数据算子流水线（DataJuicer-style ops on environment records）", "",
             "- 输入：%d 条（examples/ls* 的 review 结果）" % len(dataset),
             "- 配置：%s" % a.config,
             "- 输出：%s（%d 条）" % (os.path.relpath(a.out, ROOT), len(kept)), "",
             "| op | kind | total | kept | removed | time_ms |", "|---|---|---:|---:|---:|---:|"]
    for st in stats:
        lines.append("| %s | %s | %d | %d | %d | %.2f |" % (
            st["op"], st["kind"], st["total"], st["kept"], st["removed"], st["time_ms"]))
    if dropped:
        lines += ["", "**被丢弃**：" + ", ".join(dropped)]
    with open(os.path.join(ROOT, "reports", "data_pipeline.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
