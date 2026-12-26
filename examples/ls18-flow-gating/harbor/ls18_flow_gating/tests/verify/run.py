#!/usr/bin/env python3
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
        f.write("%.4f\n" % reward)
    os.makedirs(os.path.dirname(os.path.abspath(a.metrics_out)), exist_ok=True)
    with open(a.metrics_out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(json.dumps(metrics, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
