#!/usr/bin/env python3
"""Seed the persistent knowledge base (kb/documents.jsonl) from everything already in the repo.

Ingests: catalog entries (755), method recipes (14), method knowledge (14), life-science examples + their
Harbor instructions, exported records, and the verification report. Idempotent (doc_id dedupe).

Usage: python3 tools/kb_bootstrap.py [--reset]
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
import kb as kbmod  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    if a.reset:
        store = os.path.join(ROOT, "kb", "documents.jsonl")
        if os.path.exists(store):
            os.remove(store)
        idx = os.environ.get("ENVDREAM_KB_INDEX_DIR") or os.path.join(
            __import__("tempfile").gettempdir(), "envdream_kb_index")
        import shutil
        shutil.rmtree(idx, ignore_errors=True)
    K = kbmod.KB(ROOT)
    counts = {"catalog": 0, "method": 0, "method_knowledge": 0, "example": 0, "harbor": 0, "record": 0, "report": 0, "doc": 0}

    def add(text, title, kind, source, doc_id, meta=None):
        r = K.add(text=text, title=title, kind=kind, source=source, meta=meta or {}, doc_id=doc_id)
        if not r.get("skipped"):
            counts[kind] = counts.get(kind, 0) + 1

    # 1) catalog
    p = os.path.join(ROOT, "catalog", "entries.jsonl")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            e = json.loads(line)
            add(e["title"] + " | " + e["summary"][:600], e["title"], "catalog",
                "awesome-environment:" + e["section"], "catalog:" + e["id"],
                {"links": e["links"][:2], "families": e.get("families")})

    # 2) method recipes + knowledge
    mj = json.load(open(os.path.join(ROOT, "catalog", "methods.json"), encoding="utf-8"))["methods"]
    for m in mj:
        stages = "; ".join("%s %s -> %s" % (s["stage"], s["goal"], s["artifact"]) for s in m["stages"])
        add("%s (%s): %s | 何时用: %s | 步骤: %s | 验证: %s" % (
                m["name"], m["id"], m["one_liner"], m["when_to_use"], stages, m["verification"]),
            "方法: " + m["name"], "method", "catalog/methods.json", "method:" + m["id"],
            {"skill": "envdream-" + m["id"], "mcp": "envdream-" + m["id"]})
    mk = json.load(open(os.path.join(ROOT, "catalog", "method_knowledge.json"), encoding="utf-8"))["methods"]
    for mid, k in mk.items():
        text = " | ".join([
            "何时用: " + k["when_to_use"], "不用: " + k["when_not"],
            "状态: " + " ; ".join(k["state_design"]), "工具: " + " ; ".join(k["tools_design"]),
            "硬规则: " + " ; ".join(k["rules"]), "checks必查: " + " ; ".join(k["checks_must"]),
            "常见坑: " + " ; ".join(k["pitfalls"])])
        add(text, "方法知识: " + k["name"], "method_knowledge", "catalog/method_knowledge.json",
            "method_knowledge:" + mid, {"method_id": mid})

    # 3) life-science examples + harbor instructions
    for d in sorted(glob.glob(os.path.join(ROOT, "examples", "ls*"))):
        if not os.path.isdir(d):
            continue
        tid = os.path.basename(d)
        meta = json.load(open(os.path.join(d, "env.json"), encoding="utf-8"))
        scen = json.load(open(os.path.join(d, "scenario.json"), encoding="utf-8"))
        seed = json.load(open(os.path.join(d, "seed.json"), encoding="utf-8")) if os.path.exists(os.path.join(d, "seed.json")) else {}
        sol = json.load(open(os.path.join(d, "solution.json"), encoding="utf-8"))
        checks = [l.split("(")[0].replace("def ", "").strip() for l in open(os.path.join(d, "checks.py"), encoding="utf-8") if l.startswith("def check_")]
        add("任务: %s | 方法: %s | 工具: %s | checks: %s | 参考解 %d 步 | 提示: %s" % (
                scen.get("task", "")[:500], meta.get("method_id"), ", ".join(meta.get("tools", [])),
                ", ".join(checks), len(sol), (seed.get("hint") or "")[:300]),
            "示例: " + (seed.get("topic") or tid), "example", "examples/" + tid,
            "example:" + tid, {"method_id": meta.get("method_id"), "env_id": meta.get("env_id")})
        for ins in glob.glob(os.path.join(d, "harbor", "*", "instruction.md")):
            text = open(ins, encoding="utf-8").read()[:1400]
            add(text, "Harbor: " + tid, "harbor", os.path.relpath(ins, ROOT), "harbor_instruction:" + tid,
                {"task": tid, "method_id": meta.get("method_id")})

    # 4) exported records
    rec_path = os.path.join(ROOT, "datasets", "life-science-20.jsonl")
    if os.path.exists(rec_path):
        for line in open(rec_path, encoding="utf-8"):
            r = json.loads(line)
            scen = r.get("scenario") or {}
            add("记录 %s | 方法 %s | 任务: %s | 工具: %s" % (
                    r.get("record_id"), r.get("method_id"), (scen.get("task") or "")[:400],
                    ", ".join((r.get("env_meta") or {}).get("tools", []))),
                "记录: " + str(r.get("record_id")), "record", "datasets/life-science-20.jsonl",
                "record:" + str(r.get("record_id")), {"method_id": r.get("method_id")})

    # 5) reports & docs
    for rep in ("reports/life-science-20.md", "reports/per-method-skills.md", "docs/AGENT_COMPAT.md"):
        rp = os.path.join(ROOT, rep)
        if os.path.exists(rp):
            add(open(rp, encoding="utf-8").read()[:4000], "文档: " + rep, "report" if rep.startswith("reports/") else "doc",
                rep, "doc:" + rep)

    print("ingested:", counts)
    st = K.stats()
    print("stats:", {k: st[k] for k in ("n_docs", "by_kind", "backend", "vector_dim", "zvec_installed", "zvec_error")})


if __name__ == "__main__":
    main()
