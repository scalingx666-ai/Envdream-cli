#!/usr/bin/env python3
"""Isolated executor for Envdream-cli.

Usage: python3 runner.py <validate|call|validate_scenario|gates> <run_dir>
Payload JSON on stdin for "call". Prints exactly one JSON object on stdout.
Generated env.py / checks.py are imported in this subprocess only.
"""
import copy
import importlib.util
import itertools
import json
import os
import sys
import traceback

_COUNTER = itertools.count()
REQUIRED_FILES = ("env.py", "env.json", "scenario.json", "solution.json", "checks.py")


def _load_module(path, stem):
    name = f"{stem}_{next(_COUNTER)}"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _find_env_class(mod):
    if hasattr(mod, "Env") and isinstance(getattr(mod, "Env"), type):
        return getattr(mod, "Env")
    for obj in vars(mod).values():
        if isinstance(obj, type) and obj.__module__ == mod.__name__:
            return obj
    raise RuntimeError("no environment class found in env.py (expected class Env)")


def _make_env(cls, state=None):
    try:
        return cls(copy.deepcopy(state))
    except TypeError:
        env = cls()
        if state is not None:
            env.state = copy.deepcopy(state)
        return env


def _get_state(env):
    if hasattr(env, "get_state") and callable(env.get_state):
        return env.get_state()
    if hasattr(env, "state"):
        return env.state
    raise RuntimeError("env has neither get_state() nor state")


def _tools(env):
    return sorted(n for n in dir(env)
                  if not n.startswith("_") and callable(getattr(env, n)) and n != "get_state")


def _run_checks(checks_mod, state):
    names = sorted(n for n in dir(checks_mod) if n.startswith("check_") and callable(getattr(checks_mod, n)))
    out, errs = {}, []
    for n in names:
        try:
            out[n] = bool(getattr(checks_mod, n)(copy.deepcopy(state)))
        except Exception as e:  # noqa: BLE001
            out[n] = False
            errs.append(f"{n}: {type(e).__name__}: {e}")
    return out, errs


def _read_json(path, default=None):
    if not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8"))


def _solution_steps(solution):
    if isinstance(solution, dict) and "steps" in solution:
        solution = solution["steps"]
    return solution or []


def mode_validate(run):
    env_mod = _load_module(os.path.join(run, "env.py"), "envdream_env")
    cls = _find_env_class(env_mod)
    env = _make_env(cls, None)
    tools = _tools(env)
    state = _get_state(env)
    json.dumps(state, ensure_ascii=False)
    ok = isinstance(state, dict) and len(tools) >= 2
    return {"ok": bool(ok), "class_name": cls.__name__, "tools": tools,
            "state_keys": sorted(state.keys()) if isinstance(state, dict) else [],
            "errors": [] if ok else ["need a JSON-serializable dict state and at least 2 tool methods"]}


def mode_call(run, payload):
    env_mod = _load_module(os.path.join(run, "env.py"), "envdream_env")
    cls = _find_env_class(env_mod)
    env = _make_env(cls, payload.get("state"))
    tool = payload.get("tool")
    if not tool or tool not in _tools(env):
        raise ValueError(f"unknown tool: {tool}")
    result = getattr(env, tool)(**(payload.get("args") or {}))
    return {"ok": True, "tool": tool, "result": result, "state": _get_state(env), "errors": []}


def _replay(run):
    env_mod = _load_module(os.path.join(run, "env.py"), "envdream_env")
    cls = _find_env_class(env_mod)
    scenario = _read_json(os.path.join(run, "scenario.json"))
    if not isinstance(scenario, dict) or "task" not in scenario or "initial_state" not in scenario:
        raise ValueError("scenario.json must contain 'task' and 'initial_state'")
    checks_mod = _load_module(os.path.join(run, "checks.py"), "envdream_checks")
    solution = _solution_steps(_read_json(os.path.join(run, "solution.json")))
    if not solution:
        raise ValueError("solution.json missing or empty (a reference tool-call trace is required)")
    return cls, scenario, checks_mod, solution


def mode_validate_scenario(run):
    cls, scenario, checks_mod, solution = _replay(run)
    env = _make_env(cls, scenario["initial_state"])
    initial, errs = _run_checks(checks_mod, _get_state(env))
    if not initial:
        errs.append("checks.py must define at least one check_* function")
    for i, step in enumerate(solution):
        tool = step.get("tool")
        if tool not in _tools(env):
            raise ValueError(f"solution step {i}: unknown tool {tool}")
        getattr(env, tool)(**(step.get("args") or {}))
    final, errs2 = _run_checks(checks_mod, _get_state(env))
    errs += errs2
    checklist = [{"name": n, "initial": initial[n], "final": final[n]} for n in sorted(final)]
    ok = bool(final) and all(final.values()) and not all(initial.values()) and not errs
    return {"ok": bool(ok), "checklist": checklist, "solution_steps": len(solution),
            "initial_all_passed": bool(initial) and all(initial.values()),
            "errors": errs or ([] if ok else
                               ["validation failed: checks must all pass after solution and not all pass initially"])}


def _prefix_falsifier(cls, scenario, checks_mod, solution):
    rows = []
    for k in range(len(solution)):
        row = {"prefix": k, "steps_applied": k}
        try:
            env = _make_env(cls, scenario["initial_state"])
            for step in solution[:k]:
                getattr(env, step["tool"])(**(step.get("args") or {}))
            res, errs = _run_checks(checks_mod, _get_state(env))
            row["all_passed"] = bool(res) and all(res.values())
            row["failed"] = sorted(n for n, v in res.items() if not v)
            if errs:
                row["errors"] = errs
        except Exception as e:  # noqa: BLE001
            row["all_passed"] = False
            row["exception"] = f"{type(e).__name__}: {e}"
        rows.append(row)
    return rows


def mode_gates(run):
    gates = []

    missing = [f for f in REQUIRED_FILES if not os.path.exists(os.path.join(run, f))
               or os.path.getsize(os.path.join(run, f)) == 0]
    gates.append({"name": "artifacts", "ok": not missing,
                  "detail": "all required files present" if not missing else f"missing/empty: {missing}"})

    val = {"ok": False, "errors": []}
    try:
        val = mode_validate(run)
    except Exception as e:  # noqa: BLE001
        val = {"ok": False, "errors": [f"{type(e).__name__}: {e}"]}
    gates.append({"name": "env_interface", "ok": bool(val.get("ok")), "detail": val.get("errors") or val.get("tools")})

    scen = {"ok": False, "errors": []}
    if not missing:
        try:
            scen = mode_validate_scenario(run)
        except Exception as e:  # noqa: BLE001
            scen = {"ok": False, "errors": [f"{type(e).__name__}: {e}"]}
    gates.append({"name": "scenario_replay", "ok": bool(scen.get("ok")),
                  "detail": "initial not all true, final all true" if scen.get("ok") else scen.get("errors")})

    fals = {"ok": False, "prefixes": []}
    if not missing and scen.get("ok"):
        try:
            cls, scenario, checks_mod, solution = _replay(run)
            rows = _prefix_falsifier(cls, scenario, checks_mod, solution)
            fals = {"ok": all(not r.get("all_passed") for r in rows), "prefixes": rows}
        except Exception as e:  # noqa: BLE001
            fals = {"ok": False, "prefixes": [], "error": f"{type(e).__name__}: {e}"}
    gates.append({"name": "falsifiable", "ok": bool(fals.get("ok")),
                  "detail": f"{len(fals.get('prefixes', []))} proper prefixes all falsify the checklist"})

    out = {"ok": all(g["ok"] for g in gates), "gates": gates,
           "validation": scen, "falsifiability": fals}
    return out


def _probe_checks(checks_mod, state):
    names = sorted(n for n in dir(checks_mod) if n.startswith("check_") and callable(getattr(checks_mod, n)))
    out, errs = {}, []
    for n in names:
        try:
            out[n] = bool(getattr(checks_mod, n)(copy.deepcopy(state)))
        except Exception as e:  # noqa: BLE001
            out[n] = False
            errs.append("%s: %s: %s" % (n, type(e).__name__, e))
    return out, errs


def mode_review(run):
    cls, scenario, checks_mod, solution = _replay(run)
    init = copy.deepcopy(scenario["initial_state"])
    initial, e0 = _probe_checks(checks_mod, init)
    envf = _make_env(cls, init)
    for step in solution:
        getattr(envf, step["tool"])(**(step.get("args") or {}))
    final_state = _get_state(envf)
    final, e1 = _probe_checks(checks_mod, final_state)
    empty, e2 = _probe_checks(checks_mod, {})
    redundant = []
    for i in range(len(solution)):
        try:
            env2 = _make_env(cls, init)
            for j, step in enumerate(solution):
                if j == i:
                    continue
                getattr(env2, step["tool"])(**(step.get("args") or {}))
            res, _ = _probe_checks(checks_mod, _get_state(env2))
            if res and all(res.values()):
                redundant.append(i)
        except Exception:  # noqa: BLE001
            pass
    sensitivity = {}
    for k in sorted(final_state.keys()):
        if k in init and init[k] == final_state[k]:
            continue
        forged = copy.deepcopy(final_state)
        if k in init:
            forged[k] = copy.deepcopy(init[k])
        else:
            forged.pop(k, None)
        res, _ = _probe_checks(checks_mod, forged)
        killed = sorted(n for n, v in res.items() if not v)
        sensitivity[k] = {"killed": killed, "flips": bool(killed)}
    return {"ok": True, "initial": initial, "final": final, "empty": empty, "empty_errors": e2,
            "redundant_steps": redundant, "sensitivity": sensitivity,
            "final_state_keys": sorted(final_state.keys()), "errors": e0 + e1}


def main():
    mode = sys.argv[1]
    run = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.getcwd()
    try:
        if mode == "validate":
            out = mode_validate(run)
        elif mode == "call":
            out = mode_call(run, json.loads(sys.stdin.read() or "{}"))
        elif mode == "validate_scenario":
            out = mode_validate_scenario(run)
        elif mode == "gates":
            out = mode_gates(run)
        elif mode == "review":
            out = mode_review(run)
        else:
            out = {"ok": False, "errors": [f"unknown mode {mode}"]}
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "errors": [f"{type(e).__name__}: {e}"],
               "traceback": traceback.format_exc(limit=3)}
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
