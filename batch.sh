#!/usr/bin/env bash
# Batch driver: one run dir per seed, one project-level .mcp.json per run dir.
# Usage: SEEDS_DIR=seeds bash batch.sh     (requires the mcode CLI on PATH)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
SEEDS_DIR="${SEEDS_DIR:-$ROOT/seeds}"
RUNS_DIR="${RUNS_DIR:-$ROOT/runs}"
EXPORT="${ENVDREAM_EXPORT:-$ROOT/datasets/examples.jsonl}"
MODEL_ARGS="${MODEL_ARGS:-}"
mkdir -p "$RUNS_DIR" "$(dirname "$EXPORT")"
shopt -s nullglob
for seed in "$SEEDS_DIR"/*.json; do
  id="$(basename "$seed" .json)"
  run="$RUNS_DIR/$id"
  mkdir -p "$run"
  cp "$seed" "$run/seed.json"
  mid="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("method","spec2stateful"))' "$seed")"
  python3 "$ROOT/tools/bootstrap_mcp.py" "$run" >/dev/null
  echo "=== synthesizing $id (method=$mid) ==="
  mcode exec --cwd "$run" --output-format json --prompt-mode coding --permission smart $MODEL_ARGS \
    "使用 envdream skill 按 METHOD.md 合成 seed.json：写 env.py / env.json / scenario.json / solution.json / checks.py，用 envdream MCP 工具 validate_env → validate_scenario → gate_report 全过后 export_record，最后一句话总结。"
done
echo "dataset: $EXPORT ($(wc -l < "$EXPORT" 2>/dev/null || echo 0) records)"
