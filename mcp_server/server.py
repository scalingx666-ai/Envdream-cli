#!/usr/bin/env python3
"""Envdream-cli MCP server (stdio, newline-delimited JSON-RPC 2.0, stdlib only).

Two modes:
  * router mode (no --method): catalog/routing tools + validation pipeline (14 tools)
  * method-bound mode (--method <id>): serverInfo name is envdream-<id>; exposes the validation
    pipeline plus method knowledge tools (get_method_recipe / get_knowledge / get_example /
    list_catalog_entries) and a plan_run bound to that method.

Usage: python3 server.py --root <repo_root> [--method <id>] [--run <run_dir>] [--export <dataset.jsonl>]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

S = {"type": "string"}
O = {"type": "object"}
I = {"type": "integer"}

VALIDATION_TOOLS = [
    ("validate_env", "Import env.py, check JSON-serializable dict state and >=2 public tool methods.",
     {"run": S}, []),
    ("call_tool", "Execute one public tool method on an optional state; returns result + new state.",
     {"tool": S, "args": O, "state": O, "run": S}, ["tool"]),
    ("validate_scenario", "Replay solution.json through env tools; require checks all true at the end and not all true initially.",
     {"run": S}, []),
    ("gate_report", "Run all five quality gates (artifacts, env_interface, scenario_replay, falsifiable, provenance).",
     {"run": S}, []),
    ("export_record", "Export the run as one JSONL dataset record; refuses if gate_report fails.",
     {"record_id": S, "seed_id": S, "run": S}, []),
    ("export_harbor", "Export a gate-passing run as a Harbor task package (instruction.md/task.toml/environment/tests).",
     {"run": S, "out_dir": S, "task_id": S}, []),
    ("get_status", "Show run files, catalog size and dataset record count.", {"run": S}, []),
]

ROUTER_TOOLS = [
    ("list_methods", "List the 14 synthesis method families (each has its own skill and method-bound MCP).",
     {"family": S}, []),
    ("get_method", "Get one method family recipe: stages, artifacts, verification rules, provenance works.",
     {"method_id": S}, ["method_id"]),
    ("search_catalog", "Search the 755-row awesome-environment catalog (titles + key points).",
     {"query": S, "section": S, "limit": I}, ["query"]),
    ("plan_run", "Create a run directory for a method: seed.json, METHOD.md card, method-bound .mcp.json.",
     {"method_id": S, "run": S, "seed_id": S, "topic": S, "write_mcp": {"type": "boolean"}}, ["method_id"]),
    ("route_intent", "Route a natural-language synthesis intent to method families + a task plan (auto-routing).",
     {"intent": S, "n_tasks": I, "output_format": S}, ["intent"]),
    ("plan_batch", "Route the intent and create one run directory per task (seed.json/METHOD.md/.mcp.json) + batch.json.",
     {"intent": S, "run_dir": S, "batch_id": S, "n_tasks": I, "output_format": S, "export": S}, ["intent"]),
    ("coverage_report", "Per-method coverage: catalog entries, example presence, verified records, check counts.",
     {}, []),
    ("kb_add", "Ingest a document into the persistent knowledge base (zvec FTS + vector).",
     {"text": S, "title": S, "kind": S, "source": S, "meta": O, "doc_id": S}, ["text"]),
    ("kb_search", "Hybrid search over the knowledge base: zvec FTS (jieba BM25) + dense vector, RRF fused.",
     {"query": S, "topk": I, "kind": S}, ["query"]),
    ("kb_stats", "Knowledge base stats: n_docs, by_kind, backend, vector_dim, store/index paths.", {}, []),
    ("kb_list", "List recent knowledge-base documents (optionally by kind).", {"kind": S, "limit": I}, []),
    ("quality_review", "Checker: score the run on realism / interaction / verifier / anti-cheat / falsifiability and return a verdict (pass|needs_revision|reject).",
     {"run": S, "save": {"type": "boolean"}}, []),
    ("ops_list", "List DataJuicer-style operators available on environment records (filter / mapper / deduplicator / selector).",
     {"kind": S}, []),
    ("pipeline_run", "Run the operator pipeline (default pipelines/env-quality.json) over reviewed examples; returns per-op stats.",
     {"config": S, "write": {"type": "boolean"}}, []),
    ("rsi_status", "Show RSI state: round, learned constraints, learned ops, recent history.", {}, []),
    ("rsi_step", "Run one RSI round: audit -> derive constraints -> evolve operator pipeline -> persist round report.", {}, []),
] + VALIDATION_TOOLS

METHOD_TOOLS = [
    ("get_method_recipe", "Recipe of the method this server is bound to: stages, artifacts, verification, provenance.",
     {}, []),
    ("get_knowledge", "Method knowledge: state design, tool design, hard rules, required checks, pitfalls.",
     {}, []),
    ("get_example", "The validated worked example for this method (env.py/scenario/solution/checks/env.json).",
     {}, []),
    ("list_catalog_entries", "Catalog rows from awesome-environment attributed to this method.",
     {"limit": I}, []),
    ("plan_run", "Create a run directory for this bound method (seed.json, METHOD.md, method-bound .mcp.json).",
     {"seed_id": S, "topic": S, "run": S, "write_mcp": {"type": "boolean"}}, []),
    ("kb_add", "Ingest a document into the persistent knowledge base (zvec FTS + vector).",
     {"text": S, "title": S, "kind": S, "source": S, "meta": O, "doc_id": S}, ["text"]),
    ("kb_search", "Hybrid search over the knowledge base: zvec FTS (jieba BM25) + dense vector, RRF fused.",
     {"query": S, "topk": I, "kind": S}, ["query"]),
    ("kb_stats", "Knowledge base stats: n_docs, by_kind, backend, vector_dim, store/index paths.", {}, []),
    ("kb_list", "List recent knowledge-base documents (optionally by kind).", {"kind": S, "limit": I}, []),
    ("quality_review", "Checker: score the run on realism / interaction / verifier / anti-cheat / falsifiability and return a verdict (pass|needs_revision|reject).",
     {"run": S, "save": {"type": "boolean"}}, []),
    ("ops_list", "List DataJuicer-style operators available on environment records (filter / mapper / deduplicator / selector).",
     {"kind": S}, []),
    ("pipeline_run", "Run the operator pipeline (default pipelines/env-quality.json) over reviewed examples; returns per-op stats.",
     {"config": S, "write": {"type": "boolean"}}, []),
    ("rsi_status", "Show RSI state: round, learned constraints, learned ops, recent history.", {}, []),
    ("rsi_step", "Run one RSI round: audit -> derive constraints -> evolve operator pipeline -> persist round report.", {}, []),
] + VALIDATION_TOOLS


def build_tools(method):
    spec = METHOD_TOOLS if method else ROUTER_TOOLS
    return [{"name": n, "description": d,
             "inputSchema": {"type": "object", "properties": p, "required": r,
                             "additionalProperties": False}}
            for n, d, p, r in spec]


def handle(req, root, method, default_run, export):
    m = req.get("method")
    rid = req.get("id")
    if rid is None:
        return None
    if m == "initialize":
        params = req.get("params") or {}
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": ("envdream-" + method) if method else "envdream", "version": "0.2.0"}}}
    if m == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if m == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": build_tools(method)}}
    if m == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        run = os.path.abspath(args.get("run") or default_run or os.getcwd())
        try:
            out = dispatch(name, args, root, method, run, export)
            if out is None:
                return {"jsonrpc": "2.0", "id": rid,
                        "error": {"code": -32602, "message": "unknown tool %s" % name}}
        except Exception as e:  # noqa: BLE001
            out = {"ok": False, "errors": ["%s: %s" % (type(e).__name__, e)]}
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
            "isError": not bool(out.get("ok", True))}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found: %s" % m}}


def dispatch(name, args, root, method, run, export):
    # ---- method-bound knowledge tools
    if name == "get_method_recipe":
        return core.tool_get_method(root, method)
    if name == "get_knowledge":
        return core.tool_get_knowledge(root, method)
    if name == "get_example":
        return core.tool_get_example(root, method)
    if name == "list_catalog_entries":
        return core.tool_list_catalog_entries(root, method, args.get("limit"))
    # ---- catalog / routing (router mode)
    if name == "list_methods":
        return core.tool_list_methods(root, args.get("family"))
    if name == "get_method":
        return core.tool_get_method(root, args.get("method_id"))
    if name == "search_catalog":
        return core.tool_search_catalog(root, args.get("query"), args.get("section"), args.get("limit"))
    if name == "route_intent":
        return core.tool_route_intent(root, args.get("intent"), args.get("n_tasks"), args.get("output_format"))
    if name == "plan_batch":
        return core.tool_plan_batch(root, args.get("intent"), args.get("run_dir"), args.get("batch_id"),
                                    args.get("n_tasks"), args.get("output_format"), args.get("export"))
    if name == "coverage_report":
        return core.tool_coverage_report(root, export)
    # ---- plan_run (bound vs router)
    if name == "plan_run":
        if method:
            seed_id = args.get("seed_id")
            run_dir = args.get("run") or os.path.join(root, "runs", method, seed_id or "run")
            return core.tool_plan_run(root, run_dir, method, seed_id, args.get("topic"),
                                      args.get("write_mcp", True))
        return core.tool_plan_run(root, args.get("run"), args.get("method_id"),
                                  args.get("seed_id"), args.get("topic"), args.get("write_mcp", True))
    if name == "quality_review":
        return core.tool_quality_review(root, run, args.get("save", True))
    if name == "ops_list":
        import ops  # noqa: PLC0415
        return {"ok": True, "n_ops": len(ops.list_ops(args.get("kind"))), "ops": ops.list_ops(args.get("kind"))}
    if name == "pipeline_run":
        import ops, rsi  # noqa: PLC0415
        cfg = args.get("config") or os.path.join(root, "pipelines", "env-quality.json")
        if not os.path.isabs(cfg):
            cfg = os.path.join(root, cfg)
        specs = (json.load(open(cfg, encoding="utf-8")) or {}).get("pipeline", []) if os.path.exists(cfg) else []
        items = rsi.dataset_from_examples(root)
        kept, stats, dropped = ops.run_pipeline(items, specs)
        if args.get("write", True):
            outp = os.path.join(root, "datasets", "curated.jsonl")
            os.makedirs(os.path.dirname(outp), exist_ok=True)
            with open(outp, "w", encoding="utf-8") as f:
                for it in kept:
                    f.write(json.dumps(it, ensure_ascii=False) + "\n")
        return {"ok": True, "config": cfg, "n_input": len(items), "n_kept": len(kept),
                "n_dropped": len(dropped), "stats": stats, "kept": [it.get("task") for it in kept],
                "dropped": dropped}
    if name == "rsi_status":
        import rsi  # noqa: PLC0415
        return {"ok": True, **rsi.rsi_status(root)}
    if name == "rsi_step":
        import rsi  # noqa: PLC0415
        return rsi.rsi_step(root)
    # ---- knowledge base
    if name == "kb_add":
        return core.tool_kb_add(root, args.get("text"), args.get("title"), args.get("kind"),
                                args.get("source"), args.get("meta"), args.get("doc_id"))
    if name == "kb_search":
        return core.tool_kb_search(root, args.get("query"), args.get("topk"), args.get("kind"))
    if name == "kb_stats":
        return core.tool_kb_stats(root)
    if name == "kb_list":
        return core.tool_kb_list(root, args.get("kind"), args.get("limit"))
    # ---- validation pipeline
    if name == "validate_env":
        return core.tool_validate_env(run)
    if name == "call_tool":
        return core.tool_call_tool(run, args.get("tool"), args.get("args"), args.get("state"))
    if name == "validate_scenario":
        return core.tool_validate_scenario(run)
    if name == "gate_report":
        return core.tool_gate_report(root, run)
    if name == "export_record":
        return core.tool_export_record(root, run, export, args.get("record_id"), args.get("seed_id"))
    if name == "export_harbor":
        return core.tool_export_harbor(root, run, args.get("out_dir"), args.get("task_id"))
    if name == "get_status":
        return core.tool_get_status(root, run, export)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--method", default=None)
    ap.add_argument("--run", default=None)
    ap.add_argument("--export", default=None)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    method = a.method or None
    if method and core._method(root, method) is None:
        sys.stderr.write("unknown --method %s\n" % method)
        sys.exit(2)
    default_export = os.path.join(root, "datasets", (method + ".jsonl") if method else "examples.jsonl")
    export = a.export or os.environ.get("ENVDREAM_EXPORT") or default_export
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        resp = handle(req, root, method, a.run, export)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
