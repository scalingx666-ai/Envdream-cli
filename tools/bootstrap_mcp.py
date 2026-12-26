#!/usr/bin/env python3
"""Write a project .mcp.json for a run directory with correct LOCAL absolute paths.

The server name is method-bound (envdream-<method>) when the run has a seed.json with "method".

Usage:
    python3 tools/bootstrap_mcp.py                       # repo root itself as router (no --method)
    python3 tools/bootstrap_mcp.py examples/world_model  # one example / run dir (auto --method)
    python3 tools/bootstrap_mcp.py --method verifier_synth runs/vs-x
    python3 tools/bootstrap_mcp.py --all                 # every examples/* and runs/*/* dir
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def seed_method(run_dir):
    p = os.path.join(run_dir, "seed.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8")).get("method")
        except Exception:  # noqa: BLE001
            return None
    return None


def write_mcp(run_dir, method=None):
    run_dir = os.path.abspath(run_dir)
    method = method or seed_method(run_dir)
    name = ("envdream-" + method) if method else "envdream"
    args = [os.path.join(ROOT, "mcp_server", "server.py"), "--root", ROOT]
    if method:
        args += ["--method", method]
    args += ["--run", run_dir,
             "--export", os.path.join(ROOT, "datasets", (method + ".jsonl") if method else "examples.jsonl")]
    cfg = {"mcpServers": {name: {"type": "stdio", "command": "python3", "args": args, "enabled": True}}}
    path = os.path.join(run_dir, ".mcp.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", nargs="?", default=None)
    ap.add_argument("--method", default=None)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.all:
        targets = []
        ex = os.path.join(ROOT, "examples")
        for name in sorted(os.listdir(ex)):
            if os.path.isdir(os.path.join(ex, name)):
                targets.append(os.path.join(ex, name))
        runs = os.path.join(ROOT, "runs")
        if os.path.isdir(runs):
            for b in sorted(os.listdir(runs)):
                bd = os.path.join(runs, b)
                if not os.path.isdir(bd):
                    continue
                for t in sorted(os.listdir(bd)):
                    d = os.path.join(bd, t)
                    if os.path.isdir(d) and os.path.exists(os.path.join(d, "seed.json")):
                        targets.append(d)
        for t in targets:
            print(write_mcp(t))
    else:
        print(write_mcp(a.run or ROOT, a.method))


if __name__ == "__main__":
    main()
