"""Harbor task package builder for Envdream-cli (mirrors the FVCB Harbor layout)."""
import ast
import json
import os

BT = chr(96)
FENCE = BT * 3

INSTRUCTION_TMPL = (
    "# {title}\n\n"
    "## 目标\n\n{task}\n\n"
    "## 可用工具\n\n"
    "环境由 {bt}/app/env.py{bt} 的 {bt}Env{bt} 类定义，状态持久化在 {bt}/app/state.json{bt}（初始等于 {bt}/app/initial_state.json{bt}）。\n"
    "只能通过下面的命令行调用工具，**不要直接编辑 state.json**：\n\n"
    "{fence}bash\n"
    "python3 /app/envctl.py list-tools                 # 工具清单与参数\n"
    "python3 /app/envctl.py show-state                 # 当前状态\n"
    "python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json\n"
    "{fence}\n\n"
    "工具清单（参数为关键字参数）：\n\n{tools_md}\n\n"
    "## 交付物\n\n"
    "- 通过工具调用达成上述目标；完成后 {bt}/app/state.json{bt} 应处于目标终态。\n\n"
    "## 注意\n\n"
    "- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。\n"
    "- 不要修改 {bt}/app/env.py{bt}、{bt}/app/envctl.py{bt}、{bt}/app/initial_state.json{bt}。\n"
)

TASK_TOML = """schema_version = "1.4"

[task]
name = "{name}"
version = "0.1.0"
authors = []
keywords = []

[metadata]
difficulty = "{difficulty}"
category = "{category}"
tags = [{tags}]

[verifier]
timeout_sec = 600.0

[agent]
timeout_sec = 3600.0

[environment]
build_timeout_sec = 900.0
cpus = 2
memory_mb = 2048
storage_mb = 2048
gpus = 0
mcp_servers = []

[verifier.env]

[environment.env]
"""

DOCKERFILE = """FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY env.py envctl.py initial_state.json /app/
"""

ENVCTL = '''#!/usr/bin/env python3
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
'''

TEST_SH = '''#!/bin/bash
# Harbor verifier entry point (runs after the agent phase; /tests is injected at verification time).
set -uo pipefail

TESTS_DIR="${TESTS_DIR:-/tests}"
APP_DIR="${APP_DIR:-/app}"
LOGS_DIR="${LOGS_DIR:-/logs/verifier}"
mkdir -p "$LOGS_DIR"

python3 "$TESTS_DIR/verify/run.py" --tests-dir "$TESTS_DIR" --app-dir "$APP_DIR" --reward-file "$LOGS_DIR/reward.txt" --metrics-out "$LOGS_DIR/metrics.json" 2>&1 | tee "$LOGS_DIR/verifier.log"

exit 0
'''

VERIFY_RUN = '''#!/usr/bin/env python3
"""Harbor verifier: evaluate the final /app/state.json against the task check_* functions.

Reward is 1.0 only when every check passes; metrics.json always carries per-check detail.
"""
import argparse
import importlib.util
import json
import os
import sys


def load_checks(tests_dir):
    spec = importlib.util.spec_from_file_location("task_checks", os.path.join(tests_dir, "checks.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests-dir", default="/tests")
    ap.add_argument("--app-dir", default="/app")
    ap.add_argument("--reward-file", default="/logs/verifier/reward.txt")
    ap.add_argument("--metrics-out", default="/logs/verifier/metrics.json")
    a = ap.parse_args()

    checks_mod = load_checks(a.tests_dir)
    state_path = os.path.join(a.app_dir, "state.json")
    initial_path = os.path.join(a.app_dir, "initial_state.json")
    used = state_path if os.path.exists(state_path) else initial_path
    state = {}
    if os.path.exists(used):
        state = json.load(open(used, encoding="utf-8"))

    names = sorted(n for n in dir(checks_mod)
                   if n.startswith("check_") and callable(getattr(checks_mod, n)))
    results = {}
    for n in names:
        try:
            results[n] = bool(getattr(checks_mod, n)(json.loads(json.dumps(state))))
        except Exception:  # noqa: BLE001
            results[n] = False
    n_pass = sum(1 for v in results.values() if v)
    total = len(results) or 1
    strict = bool(results) and all(results.values())
    reward = 1.0 if strict else 0.0
    metrics = {
        "reward": reward,
        "strict": strict,
        "checks_passed": n_pass,
        "checks_total": len(results),
        "partial_score": round(n_pass / total, 4),
        "checks": results,
        "state_source": used,
        "state_exists": os.path.exists(state_path),
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.reward_file)), exist_ok=True)
    with open(a.reward_file, "w", encoding="utf-8") as f:
        f.write("%.4f\\n" % reward)
    os.makedirs(os.path.dirname(os.path.abspath(a.metrics_out)), exist_ok=True)
    with open(a.metrics_out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(json.dumps(metrics, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def env_tools_signature(env_py_path):
    """Parse env.py with ast (never executes it) into [{name, params, doc}]."""
    tree = ast.parse(open(env_py_path, encoding="utf-8").read())
    tools = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "Env":
            for fn in node.body:
                if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("_") and fn.name != "get_state":
                    params = [a.arg for a in fn.args.args][1:]
                    doc = ast.get_docstring(fn) or ""
                    doc = doc.strip().splitlines()[0] if doc.strip() else ""
                    tools.append({"name": fn.name, "params": params, "doc": doc})
    return sorted(tools, key=lambda t: t["name"])


def build(root, run_dir, harbor_root, task_id=None, env_meta=None, scenario=None, seed=None):
    env_py = os.path.join(run_dir, "env.py")
    checks_py = os.path.join(run_dir, "checks.py")
    tools = env_tools_signature(env_py)
    env_meta = env_meta or {}
    seed = seed or {}
    scenario = scenario or {}
    task_id = task_id or env_meta.get("env_id") or seed.get("id") or os.path.basename(run_dir)
    task_dir = os.path.join(harbor_root, task_id)
    env_dir = os.path.join(task_dir, "environment")
    tests_dir = os.path.join(task_dir, "tests")
    verify_dir = os.path.join(tests_dir, "verify")
    for d in (env_dir, verify_dir):
        os.makedirs(d, exist_ok=True)

    tools_md = "\n".join("- %s(%s) — %s" % (t["name"], ", ".join(t["params"]), t["doc"]) for t in tools) \
        or "- 见 /app/envctl.py list-tools"
    instruction = INSTRUCTION_TMPL.format(
        title=env_meta.get("topic") or task_id, task=scenario.get("task", ""),
        bt=BT, fence=FENCE, tools_md=tools_md)
    open(os.path.join(task_dir, "instruction.md"), "w", encoding="utf-8").write(instruction)

    tags = ["envdream", env_meta.get("method_id") or seed.get("method") or "unknown"]
    if seed.get("domain"):
        tags.append(seed["domain"])
    toml = TASK_TOML.format(
        name="envdream/" + task_id, difficulty=seed.get("difficulty", "medium"),
        category="envdream-" + (env_meta.get("method_id") or seed.get("method") or "unknown"),
        tags=", ".join('"%s"' % t for t in tags))
    open(os.path.join(task_dir, "task.toml"), "w", encoding="utf-8").write(toml)

    open(os.path.join(env_dir, "Dockerfile"), "w", encoding="utf-8").write(DOCKERFILE)
    open(os.path.join(env_dir, "env.py"), "w", encoding="utf-8").write(open(env_py, encoding="utf-8").read())
    open(os.path.join(env_dir, "envctl.py"), "w", encoding="utf-8").write(ENVCTL)
    os.chmod(os.path.join(env_dir, "envctl.py"), 0o755)
    with open(os.path.join(env_dir, "initial_state.json"), "w", encoding="utf-8") as f:
        json.dump(scenario.get("initial_state", {}), f, ensure_ascii=False, indent=2)
        f.write("\n")

    open(os.path.join(tests_dir, "test.sh"), "w", encoding="utf-8").write(TEST_SH)
    os.chmod(os.path.join(tests_dir, "test.sh"), 0o755)
    open(os.path.join(verify_dir, "run.py"), "w", encoding="utf-8").write(VERIFY_RUN)
    open(os.path.join(tests_dir, "checks.py"), "w", encoding="utf-8").write(open(checks_py, encoding="utf-8").read())
    files = sorted(os.path.relpath(os.path.join(dp, f), task_dir)
                   for dp, _, fs in os.walk(task_dir) for f in fs)
    return {"task_dir": task_dir, "task_id": task_id, "tools": tools, "files": files}
