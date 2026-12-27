#!/usr/bin/env python3
"""Run one or more RSI rounds on the current example set."""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
import rsi  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=1)
    a = ap.parse_args()
    for _ in range(a.rounds):
        r = rsi.rsi_step(ROOT)
        print(json.dumps({k: r[k] for k in ("round", "avg_score", "verdicts", "flag_counts")}, ensure_ascii=False))
        print("new_constraints:", len(r["new_constraints"]), "new_ops:", r["new_ops"])
    print(json.dumps(rsi.rsi_status(ROOT), ensure_ascii=False, indent=2)[:700])


if __name__ == "__main__":
    main()
