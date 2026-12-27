#!/usr/bin/env python3
"""Audit every life-science example with the quality reviewer and write reports/quality_audit.{md,json}."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
sys.path.insert(0, ROOT)
import review as rev  # noqa: E402
import core  # noqa: E402


def main():
    rows = []
    ex = os.path.join(ROOT, "examples")
    for name in sorted(os.listdir(ex)):
        d = os.path.join(ex, name)
        if not name.startswith("ls") or not os.path.isdir(d):
            continue
        rep = rev.review_run(ROOT, d)
        if not rep.get("ok"):
            print("FAIL", name, rep.get("errors"))
            rows.append({"task": name, "ok": False, "errors": rep.get("errors")})
            continue
        rows.append({"task": name, "ok": True, "score": rep["score"], "verdict": rep["verdict"],
                     "flags": rep["flags"], "dimensions": rep["dimensions"],
                     "entities": rep["metrics"]["entities"], "has_ds": rep["metrics"]["has_data_source"],
                     "literal_ids": len(rep["metrics"]["literal_id_refs"]),
                     "sensitivity": rep["metrics"]["sensitivity_ratio"]})
        print("%-28s %3d %-15s %s" % (name, rep["score"], rep["verdict"], ",".join(rep["flags"])))
    ok = [r for r in rows if r.get("ok")]
    avg = sum(r["score"] for r in ok) / len(ok) if ok else 0
    dim_avg = {}
    for k in ("realism", "interaction", "verifier", "anticheat", "falsifiable"):
        dim_avg[k] = round(sum(r["dimensions"][k] for r in ok) / len(ok), 1) if ok else 0
    flag_counts = {}
    for r in ok:
        for f in r["flags"]:
            flag_counts[f] = flag_counts.get(f, 0) + 1
    verdicts = {}
    for r in ok:
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
    report = {"n": len(rows), "avg_score": round(avg, 1), "dim_avg": dim_avg,
              "verdicts": verdicts, "flag_counts": flag_counts, "rows": rows}
    with open(os.path.join(ROOT, "reports", "quality_audit.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    lines = ["# 环境质量审计（envdream-checker）", "",
             "- 审计数：%d；平均分：%.1f / 100" % (len(rows), avg),
             "- 判定分布：" + "，".join("%s=%d" % (k, v) for k, v in verdicts.items()),
             "- 五维均分：" + "，".join("%s=%.1f" % (k, v) for k, v in dim_avg.items()),
             "- 高频问题：" + "，".join("%s=%d" % (k, v) for k, v in sorted(flag_counts.items(), key=lambda kv: -kv[1])),
             "", "| task | 分数 | 判定 | realism | interaction | verifier | anticheat | falsifiable | entities | data_source | literal_ids | 问题 |",
             "|---|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---|"]
    for r in ok:
        d = r["dimensions"]
        lines.append("| %s | %d | %s | %d | %d | %d | %d | %d | %d | %s | %d | %s |" % (
            r["task"], r["score"], r["verdict"], d["realism"], d["interaction"], d["verifier"],
            d["anticheat"], d["falsifiable"], r["entities"], "yes" if r["has_ds"] else "no",
            r["literal_ids"], ", ".join(r["flags"])))
    with open(os.path.join(ROOT, "reports", "quality_audit.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\naudited %d envs, avg %.1f, verdicts %s" % (len(rows), avg, verdicts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
