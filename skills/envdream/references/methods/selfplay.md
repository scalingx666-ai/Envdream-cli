# 设计师↔求解者自博弈（selfplay）

> 一个角色造/调环境，另一个角色求解，用求解结果反过来调节环境难度，形成闭环共演化。

**何时用**：想在没有人工任务的情况下持续产出“刚好有挑战”的环境-任务对。

**调研对应章节**：2. Environment Synthesis、3. Experience / Interaction Synthesis

**目录库条目数**：36 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 定义设计师可调参数与求解者策略集合 → 产物 'seed.json'
- **S2** — Env 暴露 design/attempt/score 工具，记录每轮配置与结果 → 产物 'env.py'
- **S3** — 任务 = 跑 2 轮共演化：设计师加难，求解者仍需可解 → 产物 'scenario.json'
- **S4** — checks 校验轮数、难度单调上升、每轮求解结果被记录 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

每轮都有 design→attempt→score 闭环；难度参数递进；不得跳过记录直接改状态。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/selfplay
- 环境 id：grid_selfplay；工具：attempt, best_solvable, design, list_rounds
- checks：check_three_rounds_closed, check_outcomes_match_rule, check_difficulty_progression, check_best_solvable_is_frontier, check_designs_and_rounds_aligned

## 代表工作（来自 awesome-environment）

- **SPADE** — Self-play: an environment designer generates Gym-style executable environments ↔ a reasoning Agent solves them; BFCL v4 multi-turn +5.3, ACEBench-Agent +5.7 / 2026-08 / [arXiv:2608.19197](https://arxi [arXiv:2608.19197](https://arxiv.org/abs/2608.19197)
- **GenEnv** — Difficulty alignment; co-evolution of Agent and environment simulator, generating tasks at the capability boundary / 2025 / [arXiv:2512.19682](https://arxiv.org/abs/2512.19682) / ✅ Confirmed [arXiv:2512.19682](https://arxiv.org/abs/2512.19682)
- **Self-Play SWE-RL (SSR)** — Self-play drives software agent training while minimizing dependence on human knowledge and hand-curated environments; **ICML 2026** / 2025-12 / [arXiv:2512.18552](https://arxiv.org/abs/2512.18552) /  [arXiv:2512.18552](https://arxiv.org/abs/2512.18552)
- **EAU (Environment-Agent-User Co-evolution)** — Brings the user simulator and environment into the training loop, evolving them jointly to remove instability and verifier defects / 2026-10 / [arXiv:2610.16523](https://arxiv.org/abs/2610.16523) / ✅  [arXiv:2610.16523](https://arxiv.org/abs/2610.16523)
- **Skill Self-Play** — Uses agent skills as a middle ground to reconcile task diversity with verification reliability / 2026-07 / [arXiv:2607.22529](https://arxiv.org/abs/2607.22529) / ✅ New, confirmed [arXiv:2607.22529](https://arxiv.org/abs/2607.22529)
- **Darwin-Claw** — Environment-adaptive experience consolidation; selects and merges historical interactions instead of injecting raw trajectories indiscriminately / 2026-10 / [arXiv:2610.23574](https://arxiv.org/abs/26 [arXiv:2610.23574](https://arxiv.org/abs/2610.23574)
- **Multi-Agent Evolve** — Self-play co-evolution that removes the dependence on human-curated datasets and verifiable rewards / 2025-10 / [arXiv:2510.23595](https://arxiv.org/abs/2510.23595) / ✅ New, confirmed [arXiv:2510.23595](https://arxiv.org/abs/2510.23595)
- **Digital Red Queen** — A self-play algorithm embracing open-ended Red Queen dynamics, continually adapting to an evolving opponent / 2026-01 / [arXiv:2601.03335](https://arxiv.org/abs/2601.03335) / ✅ New, confirmed [arXiv:2601.03335](https://arxiv.org/abs/2601.03335)

## 调用提示

```
get_method(method_id="selfplay")
plan_run(method_id="selfplay", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
