#!/usr/bin/env python3
"""Envdream-cli MCP server (stdio, newline-delimited JSON-RPC 2.0, stdlib only).

Usage: python3 server.py --root <envdream-cli_root> [--run <run_dir>] [--export <dataset.jsonl>]
Tools: list_methods, get_method, search_catalog, plan_run, validate_env, call_tool,
       validate_scenario, gate_report, export_record, get_status, coverage_report
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

_T = [
    ("list_methods", "List the synthesis method families in the catalog (optionally one family).",
     {"family": {"type": "string"}}, []),
    ("get_method", "Get one method family recipe: stages, artifacts, verification rules, provenance works.",
     {"method_id": {"type": "string"}}, ["method_id"]),
    ("search_catalog", "Search the 755-row awesome-environment catalog (titles + key points).",
     {"query": {"type": "string"}, "section": {"type": "string"}, "limit": {"type": "integer"}}, ["query"]),
    ("plan_run", "Create a run directory for a method: seed.json, METHOD.md card, project .mcp.json.",
     {"method_id": {"type": "string"}, "run": {"type": "string"}, "seed_id": {"type": "string"},
      "topic": {"type": "string"}, "write_mcp": {"type": "boolean"}}, ["method_id"]),
    ("validate_env", "Import env.py, check JSON-serializable dict state and >=2 public tool methods.",
     {"run": {"type": "string"}}, []),
    ("call_tool", "Execute one public tool method on an optional state; returns result + new state.",
     {"tool": {"type": "string"}, "args": {"type": "object"}, "state": {"type": "object"},
      "run": {"type": "string"}}, ["tool"]),
    ("validate_scenario", "Replay solution.json through env tools; require checks all true at the end and not all true initially.",
     {"run": {"type": "string"}}, []),
    ("gate_report", "Run all six quality gates (artifacts, env_interface, scenario_replay, falsifiable, provenance).",
     {"run": {"type": "string"}}, []),
    ("export_record", "Export the run as one JSONL dataset record; refuses if gate_report fails.",
     {"record_id": {"type": "string"}, "seed_id": {"type": "string"}, "run": {"type": "string"}}, []),
    ("get_status", "Show run files, catalog size and dataset record count.", {"run": {"type": "string"}}, []),
    ("coverage_report", "Per-method coverage: catalog entries, example presence, verified records, check counts.",
     {}, []),
    ("route_intent", "Route a natural-language synthesis intent to method families + a task plan (auto-routing).",
     {"intent": {"type": "string"}, "n_tasks": {"type": "integer"}, "output_format": {"type": "string"}}, ["intent"]),
    ("plan_batch", "Route the intent and create one run directory per task (seed.json/METHOD.md/.mcp.json) + batch.json.",
     {"intent": {"type": "string"}, "run_dir": {"type": "string"}, "batch_id": {"type": "string"},
      "n_tasks": {"type": "integer"}, "output_format": {"type": "string"}, "export": {"type": "string"}}, ["intent"]),
    ("export_harbor", "Export a gate-passing run as a Harbor task package (instruction.md/task.toml/environment/tests).",
     {"run": {"type": "string"}, "out_dir": {"type": "string"}, "task_id": {"type": "string"}}, []),
]
TOOLS = [{"name": n, "description": d, "inputSchema": {"type": "object", "properties": p,
          "required": r, "additionalProperties": False}} for n, d, p, r in _T]


def handle(req, root, default_run, export):
    method = req.get("method")
    rid = req.get("id")
    if rid is None:
        return None
    if method == "initialize":
        params = req.get("params") or {}
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "envdream", "version": "0.1.0"}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        run = os.path.abspath(args.get("run") or default_run or os.getcwd())
        try:
            if name == "list_methods":
                out = core.tool_list_methods(root, args.get("family"))
            elif name == "get_method":
                out = core.tool_get_method(root, args.get("method_id"))
            elif name == "search_catalog":
                out = core.tool_search_catalog(root, args.get("query"), args.get("section"), args.get("limit"))
            elif name == "plan_run":
                out = core.tool_plan_run(root, args.get("run"), args.get("method_id"),
                                         args.get("seed_id"), args.get("topic"),
                                         args.get("write_mcp", True))
            elif name == "validate_env":
                out = core.tool_validate_env(run)
            elif name == "call_tool":
                out = core.tool_call_tool(run, args.get("tool"), args.get("args"), args.get("state"))
            elif name == "validate_scenario":
                out = core.tool_validate_scenario(run)
            elif name == "gate_report":
                out = core.tool_gate_report(root, run)
            elif name == "export_record":
                out = core.tool_export_record(root, run, export, args.get("record_id"), args.get("seed_id"))
            elif name == "get_status":
                out = core.tool_get_status(root, run, export)
            elif name == "coverage_report":
                out = core.tool_coverage_report(root, export)
            elif name == "route_intent":
                out = core.tool_route_intent(root, args.get("intent"), args.get("n_tasks"), args.get("output_format"))
            elif name == "plan_batch":
                out = core.tool_plan_batch(root, args.get("intent"), args.get("run_dir"), args.get("batch_id"),
                                           args.get("n_tasks"), args.get("output_format"), args.get("export"))
            elif name == "export_harbor":
                out = core.tool_export_harbor(root, run, args.get("out_dir"), args.get("task_id"))
            else:
                return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"unknown tool {name}"}}
        except Exception as e:  # noqa: BLE001
            out = {"ok": False, "errors": [f"{type(e).__name__}: {e}"]}
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
            "isError": not bool(out.get("ok", True))}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--run", default=None)
    ap.add_argument("--export", default=None)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    export = a.export or os.environ.get("ENVISION_EXPORT") or os.environ.get("ENVDREAM_EXPORT") or os.path.join(
        root, "datasets", "examples.jsonl")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        resp = handle(req, root, a.run, export)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
