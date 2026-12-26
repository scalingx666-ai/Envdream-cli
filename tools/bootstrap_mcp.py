#!/usr/bin/env python3
"""Write a project .mcp.json for a run directory with correct LOCAL absolute paths.

Usage:
    python3 tools/bootstrap_mcp.py                       # repo root itself as the run dir
    python3 tools/bootstrap_mcp.py examples/world_model  # one example / run dir
    python3 tools/bootstrap_mcp.py --all                 # every examples/* dir
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write_mcp(run_dir):
    run_dir = os.path.abspath(run_dir)
    cfg = {"mcpServers": {"envdream": {
        "type": "stdio", "command": "python3",
        "args": [os.path.join(ROOT, "mcp_server", "server.py"),
                 "--root", ROOT, "--run", run_dir,
                 "--export", os.path.join(ROOT, "datasets", "examples.jsonl")],
        "enabled": True}}}
    path = os.path.join(run_dir, ".mcp.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", nargs="?", default=None)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.all:
        base = os.path.join(ROOT, "examples")
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            if os.path.isdir(d):
                print(write_mcp(d))
    else:
        print(write_mcp(a.run or ROOT))


if __name__ == "__main__":
    main()
