#!/usr/bin/env python3
"""Generate skills/envdream/references/methods/<id>.md from catalog/methods.json + examples/."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_names(run):
    p = os.path.join(run, "checks.py")
    if not os.path.exists(p):
        return []
    return re.findall(r"^def (check_[a-z0-9_]+)\(", open(p, encoding="utf-8").read(), re.M)


def main():
    data = json.load(open(os.path.join(ROOT, "catalog", "methods.json"), encoding="utf-8"))
    out_root = os.path.join(ROOT, "skills", "envdream", "references", "methods")
    os.makedirs(out_root, exist_ok=True)
    for m in data["methods"]:
        run = os.path.join(ROOT, m["example"])
        meta = {}
        if os.path.exists(os.path.join(run, "env.json")):
            meta = json.load(open(os.path.join(run, "env.json"), encoding="utf-8"))
        lines = ["# %s（%s）" % (m["name"], m["id"]), "",
                 "> %s" % m["one_liner"], "",
                 "**何时用**：%s" % m["when_to_use"], "",
                 "**调研对应章节**：%s" % "、".join(m["survey_sections"]), "",
                 "**目录库条目数**：%s 条（catalog/entries.jsonl 中 primary family 为该方法的行）" % m.get("n_catalog_entries"), "",
                 "## 合成步骤", ""]
        for st in m["stages"]:
            lines.append("- **%s** — %s → 产物 '%s'" % (st["stage"], st["goal"], st["artifact"]))
        lines += ["", "## 必须落盘的产物", "",
                  "seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）", "",
                  "## 验证规则", "", m["verification"], "",
                  "## 质量闸门（gate_report 全过才能 export_record）", "",
                  "artifacts → env_interface → scenario_replay → falsifiable → provenance", "",
                  "## 本仓已通过校验的示例", "",
                  "- 目录：%s" % m["example"],
                  "- 环境 id：%s；工具：%s" % (meta.get("env_id", "?"), ", ".join(meta.get("tools", []))),
                  "- checks：%s" % ", ".join(check_names(run)), "",
                  "## 代表工作（来自 awesome-environment）", ""]
        for r in m.get("representative_works", [])[:10]:
            links = " ".join("[%s](%s)" % (l.get("label") or "link", l["url"]) for l in r.get("links", [])[:2])
            lines.append("- **%s** — %s %s" % (r["title"], (r.get("summary") or "")[:200].replace("|", "/"), links))
        lines += ["", "## 调用提示", "", "```",
                  'get_method(method_id="%s")' % m["id"],
                  'plan_run(method_id="%s", seed_id="<id>", topic="<主题>")' % m["id"],
                  "validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')",
                  "```", ""]
        with open(os.path.join(out_root, m["id"] + ".md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    print("wrote %d method cards to %s" % (len(data["methods"]), out_root))


if __name__ == "__main__":
    main()
