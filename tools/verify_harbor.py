#!/usr/bin/env python3
"""Verify Harbor task packages end to end without Docker.

For every task in harbor/manifest.json:
  1. copy environment/ -> scratch app dir, run tests/test.sh on the untouched initial state (expect reward 0)
  2. replay the run's solution.json through envctl.py (the CLI the agent gets), then run tests/test.sh (expect reward 1)
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARBOR = os.path.join(ROOT, "harbor")
SCRATCH = os.path.join(ROOT, "reports", "_harbor_scratch")


def run(cmd, env=None, cwd=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=cwd or ROOT)


def verify_task(entry, manifest_dir):
    task_dir = os.path.join(ROOT, entry["task_dir"])
    app = os.path.join(SCRATCH, entry["task_id"], "app")
    logs = os.path.join(SCRATCH, entry["task_id"], "logs")
    if os.path.exists(app):
        shutil.rmtree(app)
    os.makedirs(app, exist_ok=True)
    os.makedirs(logs, exist_ok=True)
    for f in ("env.py", "envctl.py", "initial_state.json"):
        shutil.copy(os.path.join(task_dir, "environment", f), os.path.join(app, f))
    tests_env = {"TESTS_DIR": os.path.join(task_dir, "tests"), "APP_DIR": app, "LOGS_DIR": logs}

    # 1) untouched initial state must NOT pass
    p0 = run(["bash", os.path.join(task_dir, "tests", "test.sh")], env=tests_env)
    rew0 = open(os.path.join(logs, "reward.txt")).read().strip() if os.path.exists(os.path.join(logs, "reward.txt")) else "NA"

    # 2) replay solution via envctl
    run_dir = os.path.join(ROOT, entry["run_dir"])
    sol_path = os.path.join(run_dir, "solution.json")
    sol = json.load(open(sol_path, encoding="utf-8"))
    if isinstance(sol, dict):
        sol = sol.get("steps", [])
    state = os.path.join(app, "state.json")
    env = {"ENV_STATE": state}
    for step in sol:
        p = run([sys.executable, os.path.join(app, "envctl.py"), "call", step["tool"],
                 json.dumps(step.get("args") or {}, ensure_ascii=False)], env=env)
        if p.returncode != 0:
            return {"task_id": entry["task_id"], "ok": False, "stage": "envctl",
                    "detail": (p.stdout or p.stderr)[-300:], "reward_initial": rew0}
    p1 = run(["bash", os.path.join(task_dir, "tests", "test.sh")], env=tests_env)
    rew1 = open(os.path.join(logs, "reward.txt")).read().strip() if os.path.exists(os.path.join(logs, "reward.txt")) else "NA"
    metrics = json.load(open(os.path.join(logs, "metrics.json"), encoding="utf-8")) if os.path.exists(os.path.join(logs, "metrics.json")) else {}
    ok = (rew0 == "0.0000") and (rew1 == "1.0000") and bool(metrics.get("strict"))
    return {"task_id": entry["task_id"], "ok": ok, "reward_initial": rew0, "reward_after_solution": rew1,
            "checks_passed": metrics.get("checks_passed"), "checks_total": metrics.get("checks_total"),
            "n_steps": len(sol)}


def main():
    manifests = [a for a in sys.argv[1:] if a.endswith(".json")]
    if not manifests:
        manifests = [os.path.join(HARBOR, "manifest.json")]
    manifest_paths = []
    for m in manifests:
        mp = m if os.path.isabs(m) else os.path.join(ROOT, m)
        if os.path.isdir(mp):
            mp = os.path.join(mp, "manifest.json")
        if os.path.exists(mp):
            manifest_paths.append(mp)
    if not manifest_paths:
        print("no harbor manifest found; run export_harbor first")
        return 1
    rows = []
    for manifest_path in manifest_paths:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
        for entry in manifest.get("tasks", []):
            r = verify_task(entry, manifest_path)
            rows.append(r)
            print("%-28s %s  initial=%s after_solution=%s checks=%s/%s steps=%s%s" % (
                r["task_id"], "PASS" if r["ok"] else "FAIL", r.get("reward_initial"),
                r.get("reward_after_solution"), r.get("checks_passed"), r.get("checks_total"),
                r.get("n_steps"), (" detail=" + str(r.get("detail"))) if r.get("detail") else ""))
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    ok = all(r["ok"] for r in rows)
    report = {"n_tasks": len(rows), "all_ok": ok, "manifests": manifest_paths, "tasks": rows}
    with open(os.path.join(ROOT, "reports", "harbor_verification.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("harbor verified: %d/%d" % (sum(1 for r in rows if r["ok"]), len(rows)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
