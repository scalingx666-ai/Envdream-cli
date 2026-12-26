#!/usr/bin/env python3
"""CLI front-end for this task environment.

Usage:
    python3 /app/envctl.py list-tools
    python3 /app/envctl.py show-state
    python3 /app/envctl.py call <tool> '<json args>'
State lives in /app/state.json (override with ENV_STATE); it is created from
/app/initial_state.json on first use.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("ENV_STATE") or os.path.join(HERE, "state.json")
INITIAL = os.path.join(HERE, "initial_state.json")


def load_env_cls():
    spec = importlib.util.spec_from_file_location("task_env", os.path.join(HERE, "env.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Env


def read_state():
    path = STATE if os.path.exists(STATE) else INITIAL
    return json.load(open(path, encoding="utf-8"))


def write_state(state):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    Env = load_env_cls()
    tools = None
    env0 = Env(read_state())
    tools = sorted(n for n in dir(env0) if not n.startswith("_") and callable(getattr(env0, n)) and n != "get_state")
    if argv[1] == "list-tools":
        print(json.dumps({n: (getattr(env0, n).__doc__ or "").strip() for n in tools}, ensure_ascii=False, indent=2))
        return 0
    if argv[1] == "show-state":
        print(json.dumps(read_state(), ensure_ascii=False, indent=2))
        return 0
    if argv[1] == "call":
        if len(argv) < 3:
            print(json.dumps({"ok": False, "error": "tool name is required"}))
            return 2
        tool = argv[2]
        args = json.loads(argv[3]) if len(argv) > 3 and argv[3].strip() else {}
        if tool not in tools:
            print(json.dumps({"ok": False, "error": "unknown tool: %s" % tool}, ensure_ascii=False))
            return 2
        try:
            result = getattr(env0, tool)(**args)
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"ok": False, "error": "%s: %s" % (type(e).__name__, e)}, ensure_ascii=False))
            return 1
        write_state(env0.get_state())
        print(json.dumps({"ok": True, "tool": tool, "result": result}, ensure_ascii=False))
        return 0
    print(json.dumps({"ok": False, "error": "unknown command: %s" % argv[1]}))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
