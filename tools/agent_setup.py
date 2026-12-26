#!/usr/bin/env python3
"""Generate MCP config for a target agent harness (mcode / claude / codex / gemini / cursor / generic).

Usage:
  python3 tools/agent_setup.py --target mcode --run examples/ls01-cell-qc
  python3 tools/agent_setup.py --target codex --run examples/ls01-cell-qc --print
The run's seed.json "method" decides method-bound mode (envdream-<method>).
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(run_dir, method=None):
    run_dir = os.path.abspath(run_dir)
    if method is None:
        p = os.path.join(run_dir, "seed.json")
        if os.path.exists(p):
            method = json.load(open(p, encoding="utf-8")).get("method")
    name = ("envdream-" + method) if method else "envdream"
    args = [os.path.join(ROOT, "mcp_server", "server.py"), "--root", ROOT]
    if method:
        args += ["--method", method]
    args += ["--run", run_dir,
             "--export", os.path.join(ROOT, "datasets", (method + ".jsonl") if method else "examples.jsonl")]
    return name, args


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="generic",
                    choices=["mcode", "claude", "codex", "gemini", "cursor", "generic"])
    ap.add_argument("--run", default=None)
    ap.add_argument("--method", default=None)
    ap.add_argument("--print", action="store_true", help="print the config instead of writing it")
    a = ap.parse_args()
    run_dir = os.path.abspath(a.run or os.path.join(ROOT, "examples", "ls01-cell-qc"))
    name, args = build(run_dir, a.method)
    if a.target == "codex":
        text = "[mcp_servers.%s]\ncommand = \"python3\"\nargs = [%s]\n" % (
            name, ", ".join('"%s"' % x for x in args))
        path = os.path.join(run_dir, "AGENT_MCP_CODEX.toml")
    elif a.target == "gemini":
        text = json.dumps({"mcpServers": {name: {"command": "python3", "args": args}}}, indent=2) + "\n"
        path = os.path.join(run_dir, "AGENT_MCP_GEMINI.json")
    elif a.target == "cursor":
        cfg = {"mcpServers": {name: {"command": "python3", "args": args}}}
        text = json.dumps(cfg, indent=2) + "\n"
        path = os.path.join(run_dir, ".cursor", "mcp.json")
    elif a.target == "generic":
        cfg = {"mcpServers": {name: {"command": "python3", "args": args, "env": {}}}}
        text = json.dumps(cfg, indent=2) + "\n"
        path = os.path.join(run_dir, "AGENT_MCP_GENERIC.json")
    else:  # mcode / claude both use .mcp.json with type=stdio/enabled
        cfg = {"mcpServers": {name: {"type": "stdio", "command": "python3", "args": args, "enabled": True}}}
        text = json.dumps(cfg, indent=2) + "\n"
        path = os.path.join(run_dir, ".mcp.json")
    if a.print:
        print("# target=%s name=%s" % (a.target, name))
        print(text)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("%s -> %s" % (name, path))


if __name__ == "__main__":
    main()
