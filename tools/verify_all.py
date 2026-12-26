#!/usr/bin/env python3
"""Run every example through the Envdream MCP server over stdio and write reports/.

For each examples/<x>/: plan_run -> validate_env -> gate_report -> export_record.
Exits non-zero if any example fails, or if coverage_report says a method has no verified record.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mcp_client import MCPClient  # noqa: E402

SERVER = os.path.join(ROOT, "mcp_server", "server.py")
EXPORT = os.path.join(ROOT, "datasets", "examples.jsonl")
EXAMPLES = os.path.join(ROOT, "examples")


def main():
    if os.path.exists(EXPORT):
        os.remove(EXPORT)
    rows = []
    for name in sorted(os.listdir(EXAMPLES)):
        run = os.path.join(EXAMPLES, name)
        if not os.path.exists(os.path.join(run, "env.py")):
            continue
        meta = json.load(open(os.path.join(run, "env.json"), encoding="utf-8"))
        mid = meta["method_id"]
        cli = MCPClient(SERVER, ROOT, run, EXPORT)
        try:
            plan = cli.call("plan_run", {"method_id": mid, "run": run, "seed_id": mid})
            val = cli.call("validate_env", {})
            gates = cli.call("gate_report", {})
            ex = cli.call("export_record", {"record_id": mid, "seed_id": mid})
        finally:
            cli.close()
        ok = bool(plan.get("ok") and val.get("ok") and gates.get("ok") and ex.get("ok"))
        failed_gates = [g["name"] for g in gates.get("gates", []) if not g.get("ok")]
        row = {"method_id": mid, "example": "examples/" + name, "ok": ok,
               "tools": val.get("tools", []), "n_checks": len(
                   gates.get("validation", {}).get("checklist", [])),
               "solution_steps": gates.get("validation", {}).get("solution_steps"),
               "prefixes": len(gates.get("falsifiability", {}).get("prefixes", [])),
               "failed_gates": failed_gates,
               "gate_names": [g["name"] for g in gates.get("gates", [])],
               "n_records": ex.get("n_records")}
        rows.append(row)
        print("%-22s %s  tools=%d checks=%d steps=%s prefixes=%d %s" % (
            name, "PASS" if ok else "FAIL", len(row["tools"]), row["n_checks"],
            row["solution_steps"], row["prefixes"],
            ("FAILED=" + ",".join(failed_gates)) if failed_gates else ""))
        if not ok:
            print(json.dumps(gates, ensure_ascii=False, indent=1)[:2500])

    cli = MCPClient(SERVER, ROOT, None, EXPORT)
    try:
        cov = cli.call("coverage_report", {})
    finally:
        cli.close()
    all_ok = all(r["ok"] for r in rows)
    report = {"n_examples": len(rows), "all_ok": all_ok,
              "verified_methods": cov.get("verified_methods"), "n_methods": cov.get("n_methods"),
              "examples": rows, "coverage": cov.get("methods", {})}
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "verification.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    lines = ["# Verification report", "",
             "- examples verified: %d/%d" % (sum(1 for r in rows if r["ok"]), len(rows)),
             "- methods with a verified record: %s/%s" % (cov.get("verified_methods"), cov.get("n_methods")),
             "",
             "| method | example | tools | checks | solution steps | falsifying prefixes | status |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %d | %d | %s | %d | %s |" % (
            r["method_id"], r["example"], len(r["tools"]), r["n_checks"], r["solution_steps"],
            r["prefixes"], "PASS" if r["ok"] else "FAIL"))
    with open(os.path.join(ROOT, "reports", "verification.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\nverified methods: %s/%s  all_ok=%s" % (cov.get("verified_methods"), cov.get("n_methods"), all_ok))
    return 0 if (all_ok and cov.get("verified_methods") == cov.get("n_methods")) else 1


if __name__ == "__main__":
    sys.exit(main())
