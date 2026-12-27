import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(HERE, "runner.py")
REQUIRED_ARTIFACTS = ["seed.json", "env.py", "env.json", "scenario.json", "solution.json", "checks.py"]


# ---------------------------------------------------------------- helpers
def run_helper(run, mode, payload=None, timeout=90):
    try:
        p = subprocess.run([sys.executable, RUNNER, mode, run], input=json.dumps(payload or {}),
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "errors": [f"runner timed out after {timeout}s"]}
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    if not lines:
        return {"ok": False, "errors": ["runner produced no output", (p.stderr or "")[-500:]]}
    try:
        return json.loads(lines[-1])
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "errors": [f"cannot parse runner output: {e}", lines[-1][:300]]}


def _read_json(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _read(root, fn):
    p = os.path.join(root, fn)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None


def load_methods(root):
    return (_read_json(os.path.join(root, "catalog", "methods.json"), {}) or {}).get("methods", [])


def _method(root, method_id):
    for m in load_methods(root):
        if m["id"] == method_id:
            return m
    return None


def _entries(root):
    p = os.path.join(root, "catalog", "entries.jsonl")
    out = []
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


# ---------------------------------------------------------------- catalog tools
def tool_list_methods(root, family=None):
    ms = load_methods(root)
    if family:
        ms = [m for m in ms if m["id"] == family]
    return {"ok": True, "n_methods": len(ms),
            "methods": [{"id": m["id"], "name": m["name"], "name_en": m["name_en"],
                         "one_liner": m["one_liner"], "n_catalog_entries": m.get("n_catalog_entries"),
                         "example": m.get("example")} for m in ms]}


def tool_get_method(root, method_id):
    m = _method(root, method_id or "")
    if m is None:
        return {"ok": False, "errors": [f"unknown method: {method_id}",
                                        "call list_methods to see valid ids"]}
    return {"ok": True, "method": m}


def tool_search_catalog(root, query, section=None, limit=10):
    q = (query or "").lower().strip()
    if not q:
        return {"ok": False, "errors": ["query is required"]}
    hits = []
    for e in _entries(root):
        if section and section.lower() not in e["section"].lower():
            continue
        hay = (e["title"] + " " + e["summary"]).lower()
        if q in hay:
            hits.append(e)
    shown = hits[: int(limit or 10)]
    for e in shown:
        _kb_add(root, text=(e["title"] + " | " + e["summary"][:600]),
                title=e["title"], kind="catalog", source="awesome-environment:" + e["section"],
                meta={"links": e["links"][:2], "families": e.get("families")},
                doc_id="catalog:" + e["id"])
    return {"ok": True, "query": query, "n_hits": len(hits),
            "hits": [{"title": e["title"], "section": e["section"], "families": e["families"],
                      "summary": e["summary"][:240], "links": e["links"][:2]}
                     for e in shown]}


def tool_plan_run(root, run, method_id, seed_id=None, topic=None, write_mcp=True):
    m = _method(root, method_id or "")
    if m is None:
        return {"ok": False, "errors": [f"unknown method: {method_id}"]}
    run = os.path.abspath(run or os.path.join(root, m["example"]))
    os.makedirs(run, exist_ok=True)
    seed_path = os.path.join(run, "seed.json")
    existing = _read_json(seed_path)
    seed = existing or {
        "id": seed_id or os.path.basename(run),
        "method": m["id"],
        "family": m["name"],
        "topic": topic or "",
        "created_by": "envdream plan_run",
    }
    seed.setdefault("method", m["id"])
    seed.setdefault("id", seed_id or os.path.basename(run))
    rc = _read_json(os.path.join(root, "catalog", "rsi_constraints.json"), {}) or {}
    if rc.get("constraints"):
        seed["rsi_constraints"] = rc["constraints"]
    if topic:
        seed["topic"] = topic
    with open(seed_path, "w", encoding="utf-8") as f:
        json.dump(seed, f, ensure_ascii=False, indent=2)
        f.write("\n")

    cards = ["# Method card: %s (%s)" % (m["name"], m["id"]), "",
             "> %s" % m["one_liner"], "",
             "## Stages"]
    for st in m["stages"]:
        cards.append(f"- **{st['stage']}** {st['goal']} → `{st['artifact']}`")
    cards += ["", "## Verification", m["verification"], "",
              "## Required artifacts", ", ".join("`%s`" % a for a in REQUIRED_ARTIFACTS), "",
              "## Gates", ", ".join("`%s`" % g for g in m["gates"]), "",
              "## Representative works (from awesome-environment)"]
    for r in m.get("representative_works", [])[:8]:
        link = r["links"][0]["url"] if r.get("links") else ""
        cards.append(f"- {r['title']} {link}".rstrip())
    cards += ["", "## Skill card", "`%s`" % m["skill_card"], ""]
    with open(os.path.join(run, "METHOD.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(cards))

    if write_mcp:
        _write_mcp_json(root, run, os.path.join(os.path.abspath(root), "datasets", m["id"] + ".jsonl"),
                        method=m["id"])

    _kb_add(root, text=("seed %s | method=%s | topic=%s | hint=%s" % (
                seed.get("id"), m["id"], seed.get("topic") or "", seed.get("hint") or "")),
            title="seed: " + str(seed.get("id")), kind="seed", source="plan_run:" + m["id"],
            meta={"method": m["id"], "run": os.path.relpath(run, os.path.abspath(root))},
            doc_id="seed:" + str(seed.get("id")))
    return {"ok": True, "run": run, "method": m["id"],
            "files": sorted(os.listdir(run)),
            "required_artifacts": REQUIRED_ARTIFACTS,
            "next": "write env.py → validate_env → scenario.json+solution.json+checks.py → validate_scenario → gate_report → export_record"}


# ---------------------------------------------------------------- validation tools
def tool_validate_env(run):
    return run_helper(run, "validate")


def tool_call_tool(run, tool, args=None, state=None):
    if not tool:
        return {"ok": False, "errors": ["tool is required"]}
    return run_helper(run, "call", {"tool": tool, "args": args or {}, "state": state})


def tool_validate_scenario(run):
    return run_helper(run, "validate_scenario")


def tool_gate_report(root, run):
    base = run_helper(run, "gates")
    gates = list(base.get("gates", []))
    env_meta = _read_json(os.path.join(run, "env.json"), {}) or {}
    seed = _read_json(os.path.join(run, "seed.json"), {}) or {}
    method_id = env_meta.get("method_id") or seed.get("method")
    m = _method(root, method_id or "")
    prov = env_meta.get("provenance") or seed.get("provenance") or []
    ok_prov = bool(m) and isinstance(prov, list) and len(prov) >= 1 and all(
        isinstance(p, dict) and p.get("url") for p in prov)
    detail = {"method_id": method_id, "method_known": bool(m), "n_provenance": len(prov)}
    if m is None:
        detail["problem"] = "env.json must set method_id to a catalog method, or seed.json must carry 'method'"
    elif not ok_prov:
        detail["problem"] = "env.json must carry provenance: [{name, url}] with at least one real source url"
    gates.append({"name": "provenance", "ok": bool(ok_prov), "detail": detail})
    out = {"ok": all(g["ok"] for g in gates), "gates": gates,
           "validation": base.get("validation", {}), "falsifiability": base.get("falsifiability", {}),
           "method_id": method_id}
    return out


def tool_export_record(root, run, export_path, record_id=None, seed_id=None):
    gates = tool_gate_report(root, run)
    if not gates.get("ok"):
        return {"ok": False, "errors": ["gate_report failed; fix and re-run gate_report before exporting"],
                "gates": gates.get("gates"), "validation": gates.get("validation")}
    seed = _read_json(os.path.join(run, "seed.json"), {}) or {}
    env_meta = _read_json(os.path.join(run, "env.json"), {}) or {}
    rid = record_id or seed.get("id") or os.path.basename(os.path.abspath(run))
    export_path = os.path.abspath(export_path)
    os.makedirs(os.path.dirname(export_path), exist_ok=True)
    rows = []
    if os.path.exists(export_path):
        for line in open(export_path, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    m = _method(root, gates.get("method_id") or "")
    record = {
        "record_id": rid,
        "seed_id": seed_id or seed.get("id"),
        "method_id": gates.get("method_id"),
        "method_name": m["name"] if m else None,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "envdream-cli",
        "env_meta": env_meta,
        "provenance": env_meta.get("provenance") or seed.get("provenance") or [],
        "scenario": _read_json(os.path.join(run, "scenario.json")),
        "solution": _read_json(os.path.join(run, "solution.json")),
        "env_code": _read(run, "env.py"),
        "checks_code": _read(run, "checks.py"),
        "validation": gates.get("validation", {}),
        "gates": gates.get("gates", []),
        "falsifiability": gates.get("falsifiability", {}),
    }
    replaced = any(r.get("record_id") == rid for r in rows)
    rows = [r for r in rows if r.get("record_id") != rid] + [record]
    with open(export_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    scen = record.get("scenario") or {}
    checks = [c["name"] for c in record.get("validation", {}).get("checklist", [])]
    _kb_add(root, text=("记录 %s | 方法 %s | 任务: %s | 工具: %s | checks: %s | 解 %d 步" % (
                rid, record.get("method_id"), scen.get("task", "")[:400],
                ", ".join((record.get("env_meta") or {}).get("tools", [])), ", ".join(checks),
                len(record.get("solution") or []))),
            title="record: " + str(rid), kind="record", source="export_record:" + record["method_id"],
            meta={"record_id": rid, "method_id": record.get("method_id"),
                  "dataset": os.path.relpath(export_path, os.path.abspath(root))},
            doc_id="record:" + str(rid))
    return {"ok": True, "record_id": rid, "method_id": record["method_id"], "path": export_path,
            "replaced_existing": replaced, "n_records": len(rows),
            "n_checks": len(gates.get("validation", {}).get("checklist", []))}


def tool_get_status(root, run, export_path):
    files = sorted(os.listdir(run)) if run and os.path.isdir(run) else []
    n = 0
    if os.path.exists(export_path):
        n = sum(1 for l in open(export_path, encoding="utf-8") if l.strip())
    return {"ok": True, "root": root, "run": run, "files": files,
            "n_methods": len(load_methods(root)), "export_path": export_path, "n_records": n}


# ---------------------------------------------------------------- routing / batch / harbor
def _write_method_card(run, m):
    lines = ["# Method card: %s (%s)" % (m["name"], m["id"]), "",
             "> %s" % m["one_liner"], "", "## Stages"]
    for st in m["stages"]:
        lines.append("- **%s** %s → `%s`" % (st["stage"], st["goal"], st["artifact"]))
    lines += ["", "## Verification", m["verification"], "",
              "## Gates", ", ".join("`%s`" % g for g in m["gates"]), "",
              "## Representative works (from awesome-environment)"]
    for r in m.get("representative_works", [])[:8]:
        link = r["links"][0]["url"] if r.get("links") else ""
        lines.append("- %s %s" % (r["title"], link))
    lines.append("")
    with open(os.path.join(run, "METHOD.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _write_mcp_json(root, run, export_path, method=None):
    name = ("envdream-" + method) if method else "envdream"
    args = [os.path.join(HERE, "server.py"), "--root", os.path.abspath(root)]
    if method:
        args += ["--method", method]
    args += ["--run", os.path.abspath(run), "--export", os.path.abspath(export_path)]
    cfg = {"mcpServers": {name: {"type": "stdio", "command": "python3", "args": args, "enabled": True}}}
    with open(os.path.join(run, ".mcp.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def tool_route_intent(root, intent, n_tasks=None, output_format=None):
    import routing  # local import keeps the module graph flat
    if not intent:
        return {"ok": False, "errors": ["intent is required"]}
    res = routing.route(root, intent, n_tasks, output_format)
    r = res["routing"]
    _kb_add(root, text=("意图: %s | 领域: %s | 主方法: %s | 任务: %s" % (
                intent, r.get("domain"), r.get("primary_method"),
                ", ".join(t["task_id"] for t in res["plan"]))),
            title="路由: " + intent[:40], kind="route", source="route_intent",
            meta={"intent": intent, "primary_method": r.get("primary_method"),
                  "domain": r.get("domain"), "n_tasks": res["n_tasks"],
                  "output_format": res["output_format"]},
            doc_id="route:" + __import__("hashlib").sha1(intent.encode("utf-8")).hexdigest()[:12])
    return {"ok": True, **res,
            "next": "plan_batch(intent=..., run_dir=..., batch_id=...)"}


def tool_plan_batch(root, intent=None, run_dir=None, batch_id=None, n_tasks=None,
                    output_format=None, export=None):
    import routing
    if not intent:
        return {"ok": False, "errors": ["intent is required"]}
    r = routing.route(root, intent, n_tasks, output_format)
    plan, routing_meta, fmt = r["plan"], r["routing"], r["output_format"]
    batch_id = batch_id or "batch"
    run_dir = os.path.abspath(run_dir or os.path.join(root, "runs", batch_id))
    export_path = os.path.abspath(export or os.path.join(root, "datasets", batch_id + ".jsonl"))
    os.makedirs(run_dir, exist_ok=True)
    tasks = []
    for t in plan:
        m = _method(root, t["method_id"])
        if m is None:
            return {"ok": False, "errors": ["unknown method in plan: %s" % t["method_id"]]}
        d = os.path.join(run_dir, t["task_id"])
        os.makedirs(d, exist_ok=True)
        seed = {
            "id": t["task_id"], "method": m["id"], "family": m["name"],
            "topic": t["topic"], "hint": t.get("hint", ""),
            "domain": t.get("domain"), "output_format": t.get("output_format", fmt),
            "batch": batch_id, "created_by": "envdream plan_batch",
        }
        rc = _read_json(os.path.join(root, "catalog", "rsi_constraints.json"), {}) or {}
        if rc.get("constraints"):
            seed["rsi_constraints"] = rc["constraints"]
        with open(os.path.join(d, "seed.json"), "w", encoding="utf-8") as f:
            json.dump(seed, f, ensure_ascii=False, indent=2)
            f.write("\n")
        _write_method_card(d, m)
        _write_mcp_json(root, d, export_path, method=m["id"])
        _kb_add(root, text=("seed %s | method=%s | topic=%s | hint=%s" % (
                    seed["id"], m["id"], seed.get("topic"), seed.get("hint") or "")),
                title="seed: " + seed["id"], kind="seed", source="plan_batch:" + m["id"],
                meta={"method": m["id"], "batch": batch_id, "domain": seed.get("domain")},
                doc_id="seed:" + seed["id"])
        tasks.append({"task_id": t["task_id"], "method_id": m["id"], "topic": t["topic"],
                      "run_dir": d, "output_format": seed["output_format"]})
    manifest = {"batch_id": batch_id, "intent": intent, "output_format": fmt,
                "routing": routing_meta, "export": export_path,
                "tasks": [{"task_id": x["task_id"], "method_id": x["method_id"],
                           "topic": x["topic"], "run_dir": os.path.relpath(x["run_dir"], root)}
                          for x in tasks]}
    with open(os.path.join(run_dir, "batch.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return {"ok": True, "batch_id": batch_id, "run_dir": run_dir, "n_tasks": len(tasks),
            "output_format": fmt, "export": export_path, "routing": routing_meta,
            "tasks": [{"task_id": x["task_id"], "method_id": x["method_id"], "topic": x["topic"]}
                      for x in tasks],
            "next": "for each task: write env.py/env.json/scenario.json/solution.json/checks.py → gate_report → export_record → export_harbor"}


def tool_export_harbor(root, run, out_dir=None, task_id=None):
    import harbor
    gates = tool_gate_report(root, run)
    if not gates.get("ok"):
        return {"ok": False, "errors": ["gate_report failed; fix before exporting harbor"],
                "gates": gates.get("gates")}
    env_meta = _read_json(os.path.join(run, "env.json"), {}) or {}
    seed = _read_json(os.path.join(run, "seed.json"), {}) or {}
    scenario = _read_json(os.path.join(run, "scenario.json"), {}) or {}
    hroot = os.path.abspath(out_dir or os.path.join(root, "harbor"))
    info = harbor.build(root, run, hroot, task_id=task_id, env_meta=env_meta,
                        scenario=scenario, seed=seed)
    manifest_path = os.path.join(hroot, "manifest.json")
    manifest = _read_json(manifest_path, {}) or {"tasks": []}
    entry = {
        "task_id": info["task_id"], "task_dir": os.path.relpath(info["task_dir"], root),
        "method_id": env_meta.get("method_id") or seed.get("method"), "domain": seed.get("domain"),
        "run_dir": os.path.relpath(os.path.abspath(run), root), "env_id": env_meta.get("env_id"),
        "record_id": seed.get("id") or os.path.basename(run),
        "tools": [t["name"] for t in info["tools"]],
        "files": info["files"],
    }
    manifest["tasks"] = [t for t in manifest.get("tasks", []) if t.get("task_id") != entry["task_id"]] + [entry]
    manifest["n_tasks"] = len(manifest["tasks"])
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    instr_path = os.path.join(info["task_dir"], "instruction.md")
    instr = open(instr_path, encoding="utf-8").read() if os.path.exists(instr_path) else ""
    tools = ", ".join(t["name"] for t in info.get("tools", []))
    _kb_add(root, text=("Harbor 任务 %s | 方法 %s | 工具: %s | 指令: %s" % (
                info["task_id"], entry.get("method_id"), tools, instr[:700])),
            title="harbor: " + info["task_id"], kind="harbor", source="export_harbor:" + str(entry.get("method_id")),
            meta={"task_id": info["task_id"], "task_dir": os.path.relpath(info["task_dir"], os.path.abspath(root)),
                  "tools": tools},
            doc_id="harbor:" + str(info["task_id"]))
    return {"ok": True, "task_id": info["task_id"], "task_dir": info["task_dir"],
            "files": info["files"], "manifest": manifest_path, "n_tasks": manifest["n_tasks"]}


# ---------------------------------------------------------------- per-method knowledge tools
def _knowledge(root, method_id):
    data = _read_json(os.path.join(root, "catalog", "method_knowledge.json"), {}) or {}
    return (data.get("methods") or {}).get(method_id)


def tool_get_knowledge(root, method_id):
    k = _knowledge(root, method_id or "")
    if k is None:
        return {"ok": False, "errors": ["unknown method: %s" % method_id]}
    return {"ok": True, "knowledge": k}


def tool_get_example(root, method_id):
    m = _method(root, method_id or "")
    if m is None:
        return {"ok": False, "errors": ["unknown method: %s" % method_id]}
    ex = os.path.join(root, m["example"])
    files = {}
    for f in ("env.py", "env.json", "scenario.json", "solution.json", "checks.py", "seed.json"):
        p = os.path.join(ex, f)
        if os.path.exists(p):
            files[f] = open(p, encoding="utf-8").read()
    return {"ok": True, "method_id": m["id"], "example_dir": m["example"], "files": files}


def tool_list_catalog_entries(root, method_id, limit=10):
    hits = []
    for e in _entries(root):
        if method_id in (e.get("families") or []):
            hits.append({"title": e["title"], "section": e["section"],
                         "summary": e["summary"][:220], "links": e["links"][:2]})
    return {"ok": True, "method_id": method_id, "n_hits": len(hits),
            "entries": hits[: int(limit or 10)]}


# ---------------------------------------------------------------- knowledge base (zvec hybrid index)
def _kb(root):
    import kb as kbmod  # noqa: PLC0415
    return kbmod.KB(root)


def _kb_add(root, text, title=None, kind="note", source="", meta=None, doc_id=None):
    """Best-effort ingest: never let a knowledge-base failure break the main tool path."""
    try:
        return _kb(root).add(text=text, title=title, kind=kind, source=source, meta=meta, doc_id=doc_id)
    except Exception:  # noqa: BLE001
        return None


def tool_kb_add(root, text, title=None, kind="note", source="", meta=None, doc_id=None):
    if not text:
        return {"ok": False, "errors": ["text is required"]}
    return {"ok": True, **_kb(root).add(text=text, title=title, kind=kind or "note",
                                        source=source or "", meta=meta or {}, doc_id=doc_id)}


def tool_kb_search(root, query, topk=5, kind=None):
    if not query:
        return {"ok": False, "errors": ["query is required"]}
    hits = _kb(root).search(query, topk=topk or 5, kind=kind)
    return {"ok": True, "query": query, "n_hits": len(hits), "hits": hits}


def tool_kb_stats(root):
    return {"ok": True, **_kb(root).stats()}


def tool_kb_list(root, kind=None, limit=20):
    rows = _kb(root).list(kind=kind, limit=limit or 20)
    return {"ok": True, "n": len(rows), "documents": rows}


def tool_quality_review(root, run, save=True):
    """Checker role: run review.review_run on a run directory (optionally persist review.json)."""
    import review as revmod  # noqa: PLC0415
    rep = revmod.review_run(root, run)
    if rep.get("ok") and save:
        try:
            with open(os.path.join(run, "review.json"), "w", encoding="utf-8") as f:
                json.dump(rep, f, ensure_ascii=False, indent=2)
                f.write("\n")
            rep["saved"] = os.path.join(run, "review.json")
        except Exception:  # noqa: BLE001
            pass
    return rep


def tool_coverage_report(root, export_path):
    ms = load_methods(root)
    records = []
    if os.path.exists(export_path):
        for line in open(export_path, encoding="utf-8"):
            line = line.strip()
            if line:
                records.append(json.loads(line))
    by_method = {}
    for m in ms:
        ex = os.path.join(root, m["example"])
        rec = next((r for r in records if r.get("method_id") == m["id"] and r.get("record_id")), None)
        by_method[m["id"]] = {
            "method_name": m["name"],
            "n_catalog_entries": m.get("n_catalog_entries"),
            "example": m["example"],
            "example_exists": os.path.exists(os.path.join(ex, "env.py")),
            "records": sum(1 for r in records if r.get("method_id") == m["id"]),
            "verified": bool(rec) and all(g.get("ok") for g in rec.get("gates", [])),
            "n_checks": len(rec.get("validation", {}).get("checklist", [])) if rec else 0,
        }
    return {"ok": True, "n_methods": len(ms), "n_records": len(records),
            "examples_present": sum(1 for v in by_method.values() if v["example_exists"]),
            "verified_methods": sum(1 for v in by_method.values() if v["verified"]),
            "methods": by_method}
