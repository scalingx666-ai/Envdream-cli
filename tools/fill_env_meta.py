#!/usr/bin/env python3
"""Fill env.json with class_name/tools (from validate_env) and provenance (from catalog methods.json)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
import core  # noqa: E402

REPO_URL = "https://github.com/scalingx666-ai/awesome-environment"


def main():
    methods = {m["id"]: m for m in core.load_methods(ROOT)}
    targets = []
    ex_root = os.path.join(ROOT, "examples")
    for name in sorted(os.listdir(ex_root)):
        targets.append(os.path.join(ex_root, name))
    runs_root = os.path.join(ROOT, "runs")
    if os.path.isdir(runs_root):
        for batch in sorted(os.listdir(runs_root)):
            bdir = os.path.join(runs_root, batch)
            if os.path.isdir(bdir):
                for name in sorted(os.listdir(bdir)):
                    d = os.path.join(bdir, name)
                    if os.path.isdir(d) and os.path.exists(os.path.join(d, "seed.json")):
                        targets.append(d)
    for run in targets:
        name = os.path.relpath(run, ROOT)
        meta_path = os.path.join(run, "env.json")
        if not os.path.exists(meta_path):
            continue
        meta = json.load(open(meta_path, encoding="utf-8"))
        mid = meta.get("method_id")
        m = methods.get(mid)
        if m is None:
            print("!! %s: unknown method_id %r" % (name, mid))
            continue
        val = core.tool_validate_env(run)
        meta["class_name"] = val.get("class_name", "Env")
        meta["tools"] = val.get("tools", [])
        meta["state_keys"] = val.get("state_keys", [])
        prov = []
        for w in m.get("representative_works", []):
            for link in w.get("links", []):
                if link["url"] not in [p["url"] for p in prov]:
                    prov.append({"name": w["title"], "url": link["url"]})
                    break
        meta["provenance"] = [{"name": "awesome-environment (%s)" % m["name"], "url": REPO_URL}] + prov
        meta["provenance"] = meta["provenance"][:5]
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("%-22s method=%-18s tools=%d state_keys=%s prov=%d" % (
            name, mid, len(meta["tools"]), ",".join(meta["state_keys"]), len(meta["provenance"])))


if __name__ == "__main__":
    main()
