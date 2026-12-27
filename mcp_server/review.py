"""Quality reviewer for synthesized environments (the checker side of generator <-> checker).

Scores an envdream run on five dimensions (0-100) using static AST analysis of env.py / checks.py,
structure statistics of initial_state, the gate report, and dynamic probes from runner.py review mode:
  * realism / data provenance (25)  - data_source accession, entity count, numeric richness
  * interaction depth (20)          - tool count, mutating tools, solution length
  * verifier strength (25)          - check count, initial all false, state sensitivity, no literal-id hardcode
  * anti-cheat & robustness (15)    - anti-cheat keywords, checks behave on empty state
  * falsifiability & minimality (15)- falsifiable gate, no redundant solution step
Verdict: pass (>=70 and no critical flag) | needs_revision | reject (<50 or critical).
"""
import ast
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402
sys.path.insert(0, HERE)
import core  # noqa: E402

READONLY_HINTS = ("list", "get_", "inspect", "summary", "observe", "score_", "evaluate", "compute",
                  "assess", "look", "browse", "snapshot", "view", "unannotated", "probe", "preview")
ANTICHEAT_KW = ("intact", "tamper", "original", "unchanged", "snapshot", "anti", "未改", "篡改", "防作弊", "原")


def _read_json(p, default=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def _walk_numeric(o, out):
    if isinstance(o, bool):
        return
    if isinstance(o, (int, float)):
        out.append(round(float(o), 4))
    elif isinstance(o, dict):
        for v in o.values():
            _walk_numeric(v, out)
    elif isinstance(o, list):
        for v in o:
            _walk_numeric(v, out)


def _max_entities(state):
    best = 0
    if isinstance(state, dict):
        for v in state.values():
            if isinstance(v, dict):
                best = max(best, len(v))
            elif isinstance(v, list):
                best = max(best, len(v))
    return best


def _inner_keys(state):
    """Keys of nested dicts (entity ids and field names) used to detect literal-id hardcoding in checks."""
    keys = set()

    def walk(o, depth=0):
        if depth > 4:
            return
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (dict, list)):
                    keys.add(str(k))
                    walk(v, depth + 1)
        elif isinstance(o, list):
            for x in o[:60]:
                walk(x, depth + 1)
    walk(state)
    return {k for k in keys if 1 < len(k) <= 24}


def _ast_metrics(run, initial_state):
    out = {}
    env_src = open(os.path.join(run, "env.py"), encoding="utf-8").read()
    checks_src = open(os.path.join(run, "checks.py"), encoding="utf-8").read()
    env_tree, checks_tree = ast.parse(env_src), ast.parse(checks_src)
    tools = []
    for node in env_tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "Env":
            for fn in node.body:
                if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("_") and fn.name != "get_state":
                    tools.append(fn.name)
    read_only = [t for t in tools if any(t.startswith(h) or t == h for h in READONLY_HINTS)]
    mutating = [t for t in tools if t not in read_only]
    helper_defs = [n.name for n in checks_tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("_")]
    checks_names = [n.name for n in checks_tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("check_")]
    id_keys = _inner_keys(initial_state)
    literal_ids, numeric_literals, helper_calls = set(), 0, 0
    for node in ast.walk(checks_tree):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str) and node.value in id_keys:
                literal_ids.add(node.value)
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                numeric_literals += 1
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in helper_defs:
            helper_calls += 1
    out.update({
        "tools": tools, "n_tools": len(tools), "n_mutating": len(mutating),
        "n_checks": len(checks_names), "helper_defs": helper_defs, "helper_calls": helper_calls,
        "literal_id_refs": sorted(literal_ids), "numeric_literals_in_checks": numeric_literals,
        "anticheat_keyword": any(k in checks_src.lower() for k in ANTICHEAT_KW),
    })
    return out


def review_run(root, run):
    env_meta = _read_json(os.path.join(run, "env.json"), {}) or {}
    seed = _read_json(os.path.join(run, "seed.json"), {}) or {}
    scen = _read_json(os.path.join(run, "scenario.json"), {}) or {}
    sol = _read_json(os.path.join(run, "solution.json"), []) or []
    init = scen.get("initial_state") or {}
    gates = core.tool_gate_report(root, run)
    probe = core.run_helper(run, "review")
    if not probe.get("ok"):
        return {"ok": False, "errors": ["review probe failed: %s" % (probe.get("errors"),)]}
    am = _ast_metrics(run, init)
    nums = []
    _walk_numeric(init, nums)
    distinct = len(set(nums))
    entities = _max_entities(init)
    ds = env_meta.get("data_source") or {}
    prov = env_meta.get("provenance") or []
    has_ds = bool(ds.get("accession") and ds.get("dataset"))

    initial = probe.get("initial") or {}
    final = probe.get("final") or {}
    empty = probe.get("empty") or {}
    sens = probe.get("sensitivity") or {}
    changed = len(sens)
    flipped = sum(1 for v in sens.values() if v.get("flips"))
    sens_ratio = (flipped / changed) if changed else 0.0
    initial_not_all_passing = bool(initial) and not all(initial.values())
    initial_all_passing = bool(initial) and all(initial.values())
    final_all_true = bool(final) and all(final.values())
    empty_ok = (not probe.get("empty_errors")) and (not any(empty.values()))
    n_lid = len(am["literal_id_refs"])
    redundant = probe.get("redundant_steps") or []
    flags = []

    # ---- dimension scores
    real = (10 if has_ds else 0) + (7 if entities >= 15 else 0) + (8 if (len(nums) >= 25 and distinct >= 10) else 0)
    inter = (7 if am["n_tools"] >= 3 else 0) + (5 if am["n_mutating"] >= 1 else 0) + (8 if len(sol) >= 3 else 0)
    verif = (5 if am["n_checks"] >= 4 else 0) + (5 if initial_not_all_passing else 0) \
        + (7 if sens_ratio >= 0.5 else (3 if sens_ratio >= 0.25 else 0)) \
        + (8 if n_lid == 0 else max(0, 8 - 4 * n_lid))
    anticheat = (5 if am["anticheat_keyword"] else 0) + (10 if empty_ok else 0)
    fals = (8 if gates.get("gates") and next((g["ok"] for g in gates["gates"] if g["name"] == "falsifiable"), False) else 0) \
        + (7 if not redundant else 0)
    dims = {"realism": real, "interaction": inter, "verifier": verif, "anticheat": anticheat,
            "falsifiable": fals}
    score = int(sum(dims.values()))

    # ---- critical flags
    if any(empty.values()):
        flags.append("vacuous_check_on_empty_state")
    if initial_all_passing:
        flags.append("initial_state_all_passing")
    if not final_all_true:
        flags.append("final_state_not_passing")
    if changed == 0:
        flags.append("solution_changes_nothing")
    elif sens_ratio < 0.25:
        flags.append("checks_insensitive_to_state")
    if n_lid >= 2:
        flags.append("hardcoded_entity_ids_in_checks")
    if redundant:
        flags.append("redundant_solution_steps")
    if not has_ds:
        flags.append("no_data_source")          # not critical, but blocks 'realism' full marks
    critical = {"vacuous_check_on_empty_state", "initial_state_all_passing", "final_state_not_passing",
                "solution_changes_nothing", "checks_insensitive_to_state"}
    has_critical = any(f in critical for f in flags)
    if score >= 70 and not has_critical:
        verdict = "pass"
    elif score < 50 or has_critical:
        verdict = "reject" if score < 50 else "needs_revision"
    else:
        verdict = "needs_revision"

    report = {
        "ok": True, "run": os.path.abspath(run), "task": os.path.basename(os.path.normpath(run)),
        "method_id": env_meta.get("method_id") or seed.get("method"),
        "score": score, "verdict": verdict, "flags": flags, "dimensions": dims,
        "metrics": {
            "entities": entities, "numeric_fields": len(nums), "distinct_numeric": distinct,
            "has_data_source": has_ds, "data_source": ds, "provenance_n": len(prov),
            "n_tools": am["n_tools"], "n_mutating_tools": am["n_mutating"], "tools": am["tools"],
            "n_checks": am["n_checks"], "literal_id_refs": am["literal_id_refs"],
            "helper_defs": am["helper_defs"], "helper_calls": am["helper_calls"],
            "n_solution_steps": len(sol), "redundant_steps": redundant,
            "sensitivity_changed_keys": changed, "sensitivity_flipped_keys": flipped,
            "sensitivity_ratio": round(sens_ratio, 3), "initial_not_all_passing": initial_not_all_passing, "initial_all_passing": initial_all_passing,
            "final_all_true": final_all_true, "empty_state_ok": empty_ok,
            "anticheat_keyword": am["anticheat_keyword"],
        },
        "gates_ok": gates.get("ok"),
    }
    return report
