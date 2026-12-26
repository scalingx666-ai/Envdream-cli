# 难度自适应/能力边界校准（difficulty_adapt）

> 依据策略模型当前通过率或预测难度，把任务难度在线调到能力边界（可学习区间），产出课程化环境。

**何时用**：已经有环境但难度不匹配当前策略（太易/太难）；或要做课程学习。

**调研对应章节**：1. Difficulty, Benchmark Measurement & Verification Reliability、7. Task / Scenario Synthesis

**目录库条目数**：35 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 定义难度参数 d、策略能力参数与确定性通过率函数 → 产物 'seed.json'
- **S2** — Env 暴露 rollout()/adapt() 工具，记录每轮 (d, pass rate) → 产物 'env.py'
- **S3** — 任务 = 在 5 轮内把通过率校准到目标区间 [0.3, 0.7] → 产物 'scenario.json'
- **S4** — checks 校验最终通过率在区间、难度单调收敛、轮次记录完整 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

通过率函数确定且可复算；终末通过率落在目标带；每次调整有依据（记录完整）。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/difficulty_adapt
- 环境 id：difficulty_calibration；工具：commit, summary, try_difficulty
- checks：check_committed_exists, check_committed_in_band, check_rounds_match_logistic, check_budget_and_last_commit, check_band_respected

## 代表工作（来自 awesome-environment）

- **RLVE (Adaptive Verifiable Environments)** — Each verifiable environment dynamically adapts its difficulty distribution to the policy model's capabilities / 2025-11, **ICML 2026** / [arXiv:2511.07317](https://arxiv.org/abs/2511.07317) / ✅ New, c [arXiv:2511.07317](https://arxiv.org/abs/2511.07317)
- **GenEnv** — Difficulty alignment; co-evolution of Agent and environment simulator, generating tasks at the capability boundary / 2025 / [arXiv:2512.19682](https://arxiv.org/abs/2512.19682) / ✅ Confirmed [arXiv:2512.19682](https://arxiv.org/abs/2512.19682)
- **Easy2Hard-Bench: Standardized Difficulty Labels** — [arXiv:2409.18433](https://arxiv.org/abs/2409.18433) / Standardized difficulty labels; NeurIPS 2024 / ✅ Confirmed [arXiv:2409.18433](https://arxiv.org/abs/2409.18433)
- **Predicting Task Difficulty Without Rollouts** — [arXiv:2608.05797](https://arxiv.org/abs/2608.05797) / Predicts intrinsic task difficulty without rollouts, saving compute for environment designers and curriculum builders / ✅ New, confirmed [arXiv:2608.05797](https://arxiv.org/abs/2608.05797)
- **Depth Before Breadth** — Reverse-to-forward curriculum with advantage decomposition over a policy-induced capability region / 2026-11 / [arXiv:2611.24697](https://arxiv.org/abs/2611.24697) / ✅ New, confirmed [arXiv:2611.24697](https://arxiv.org/abs/2611.24697)
- **Curriculum RL from Easy to Hard** — [arXiv:2506.06632](https://arxiv.org/abs/2506.06632) / Curriculum-style RL training paradigm that goes from easy to hard / ✅ Confirmed [arXiv:2506.06632](https://arxiv.org/abs/2506.06632)
- **A Matter of TASTE: Improving Coverage and Difficulty of Agent Benchmarks** — [arXiv:2605.28556](https://arxiv.org/abs/2605.28556) / Procedurally generates harder tasks; performance on τ²-Bench Verified drops by -5% to -80% / ✅ Confirmed [arXiv:2605.28556](https://arxiv.org/abs/2605.28556)

## 调用提示

```
get_method(method_id="difficulty_adapt")
plan_run(method_id="difficulty_adapt", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
