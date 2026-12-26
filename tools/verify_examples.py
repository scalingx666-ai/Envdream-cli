#!/usr/bin/env python3
"""Verify every life-science example: five gates -> JSONL export -> Harbor package -> local Harbor replay.

For each examples/ls*/:
  gate_report -> export_record (datasets/life-science-20.jsonl) -> export_harbor (examples/<task>/harbor)
Then replay each Harbor package without Docker: untouched initial state must score 0.0000, the reference
solution replayed through envctl.py must score 1.0000.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mcp_client import MCPClient  # noqa: E402

SERVER = os.path.join(ROOT, "mcp_server", "server.py")
EXAMPLES = os.path.join(ROOT, "examples")
EXPORT = os.path.join(ROOT, "datasets", "life-science-20.jsonl")
SCRATCH = os.path.join(ROOT, "reports", "_harbor_scratch")


def run(cmd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT)


def replay_harbor(task_dir, solution):
    app = os.path.join(SCRATCH, os.path.basename(task_dir), "app")
    logs = os.path.join(SCRATCH, os.path.basename(task_dir), "logs")
    if os.path.exists(app):
        shutil.rmtree(app)
    os.makedirs(app, exist_ok=True)
    os.makedirs(logs, exist_ok=True)
    for f in ("env.py", "envctl.py", "initial_state.json"):
        shutil.copy(os.path.join(task_dir, "environment", f), os.path.join(app, f))
    tenv = {"TESTS_DIR": os.path.join(task_dir, "tests"), "APP_DIR": app, "LOGS_DIR": logs}
    run(["bash", os.path.join(task_dir, "tests", "test.sh")], env=tenv)
    rew0 = open(os.path.join(logs, "reward.txt")).read().strip() if os.path.exists(os.path.join(logs, "reward.txt")) else "NA"
    state = os.path.join(app, "state.json")
    for step in solution:
        p = run([sys.executable, os.path.join(app, "envctl.py"), "call", step["tool"],
                 json.dumps(step.get("args") or {}, ensure_ascii=False)], env={"ENV_STATE": state})
        if p.returncode != 0:
            return {"reward_initial": rew0, "reward_after": "ERR", "detail": (p.stdout or p.stderr)[-200:]}
    run(["bash", os.path.join(task_dir, "tests", "test.sh")], env=tenv)
    rew1 = open(os.path.join(logs, "reward.txt")).read().strip() if os.path.exists(os.path.join(logs, "reward.txt")) else "NA"
    metrics = json.load(open(os.path.join(logs, "metrics.json"), encoding="utf-8")) if os.path.exists(os.path.join(logs, "metrics.json")) else {}
    return {"reward_initial": rew0, "reward_after": rew1,
            "checks_passed": metrics.get("checks_passed"), "checks_total": metrics.get("checks_total")}


def main():
    if os.path.exists(EXPORT):
        os.remove(EXPORT)
    rows = []
    for name in sorted(os.listdir(EXAMPLES)):
        run_dir = os.path.join(EXAMPLES, name)
        if not name.startswith("ls") or not os.path.isdir(run_dir):
            continue
        meta = json.load(open(os.path.join(run_dir, "env.json"), encoding="utf-8"))
        sol = json.load(open(os.path.join(run_dir, "solution.json"), encoding="utf-8"))
        cli = MCPClient(SERVER, ROOT, run_dir, EXPORT)
        try:
            gates = cli.call("gate_report", {})
            ex = cli.call("export_record", {"record_id": name, "seed_id": name})
            hb = cli.call("export_harbor", {"out_dir": os.path.join(run_dir, "harbor")})
        finally:
            cli.close()
        htask = hb.get("task_dir") if hb.get("ok") else None
        rep = replay_harbor(htask, sol) if htask else {"reward_initial": "NA", "reward_after": "NA"}
        ok = bool(gates.get("ok") and ex.get("ok") and hb.get("ok")
                  and rep.get("reward_initial") == "0.0000" and rep.get("reward_after") == "1.0000")
        rows.append({"task": name, "env_id": meta.get("env_id"), "method_id": meta.get("method_id"),
                     "tools": len(meta.get("tools") or []),
                     "checks": len(gates.get("validation", {}).get("checklist", [])),
                     "steps": gates.get("validation", {}).get("solution_steps"),
                     "harbor": bool(hb.get("ok")), "reward_initial": rep.get("reward_initial"),
                     "reward_after": rep.get("reward_after"), "ok": ok,
                     "failed_gates": [g["name"] for g in gates.get("gates", []) if not g.get("ok")]})
        print("%-28s %s  method=%-17s checks=%s/%s  harbor=%s  reward %s -> %s" % (
            name, "PASS" if ok else "FAIL", meta.get("method_id"), rep.get("checks_passed"),
            rep.get("checks_total"), bool(hb.get("ok")), rep.get("reward_initial"), rep.get("reward_after")))
        if not ok:
            print("   gates:", gates.get("ok"), "export:", ex.get("ok"), "hb:", hb.get("ok"), hb.get("errors"))
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    ok_all = all(r["ok"] for r in rows)
    report = {"n_tasks": len(rows), "all_ok": ok_all, "dataset": EXPORT,
              "n_domain": "life_science", "tasks": rows}
    with open(os.path.join(ROOT, "reports", "harbor_verification.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    lines = ["# 生命科学 20 个 RL Env Harbor 包验证", "",
             "- 任务数：%d，全部通过：%s" % (len(rows), ok_all),
             "- 导出数据集：datasets/life-science-20.jsonl（%d 条）" % len(rows), "",
             "| task | method | 工具 | checks | 参考解步数 | Harbor 回放 初始→参考解 | 状态 |",
             "|---|---|---:|---:|---:|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %d | %d | %s | %s → %s | %s |" % (
            r["task"], r["method_id"], r["tools"], r["checks"], r["steps"],
            r["reward_initial"], r["reward_after"], "PASS" if r["ok"] else "FAIL"))
    with open(os.path.join(ROOT, "reports", "life-science-20.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("life-science examples verified: %d/%d  all_ok=%s" % (sum(1 for r in rows if r["ok"]), len(rows), ok_all))
    return 0 if ok_all and rows else 1


if __name__ == "__main__":
    sys.exit(main())
