# 世界模型/LLM 模拟环境（world_model）

> 用学到的或代码化的世界模型替代真实后端，让环境按内部动力学演化并输出可校验的反馈。

**何时用**：真实后端不可得或不稳定；环境按规律演化（温度、库存、路线）且要可重现。

**调研对应章节**：6. Model-Based Simulation & Language World Models、2. Environment Synthesis

**目录库条目数**：57 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 定义隐状态、可观测量、可执行动作与动力学规则 → 产物 'seed.json'
- **S2** — Env 实现 observe/control 两类工具，每步确定性地推进动力学 → 产物 'env.py'
- **S3** — 任务 = 在有限步内把隐状态/可观测指标调到目标区间 → 产物 'scenario.json'
- **S4** — checks 校验终态指标与动作预算；参考解为控制序列 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

动力学可复现（同输入同轨迹）；终态指标达标；步数预算满足。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/world_model
- 环境 id：datacenter_plant；工具：control, observe
- checks：check_temp_target, check_humidity_target, check_alarm_off, check_budget_respected, check_dynamics_consistent

## 代表工作（来自 awesome-environment）

- **Simia (Simulating Environments with Reasoning Models)** — Shows LLMs can simulate realistic environment feedback without real testbed data or APIs; Simia-SFT + Simia-RL / 2025-11 / [arXiv:2511.01824](https://arxiv.org/abs/2511.01824) / ✅ New, confirmed [arXiv:2511.01824](https://arxiv.org/abs/2511.01824)
- **Qwen-AgentWorld** — A language world model that simulates general-purpose Agent environments; 35B-A3B / 397B-A17B / 2026-06, Qwen / [arXiv:2606.24597](https://arxiv.org/abs/2606.24597) / ✅ Confirmed [arXiv:2606.24597](https://arxiv.org/abs/2606.24597)
- **TRACE** — [arXiv:2610.11678](https://arxiv.org/abs/2610.11678) / Turns score changes into testable diagnoses by perturbing one part of an evaluation, separating capability gains from verifier brittleness. / ✅ N [arXiv:2610.11678](https://arxiv.org/abs/2610.11678)
- **WildAWM (Agent World Model in the Wild)** — Synthesizes entire personal computers (GUI + MCP + CLI on shared state); 36 personas / 640 world states, ~170K DB records per world; XAI cross-interface tasks average 4.2 sub-tasks and 3.1 interface s [arXiv:2610.26828](https://arxiv.org/abs/2610.26828) [GitHub](https://github.com/MSR-Orchard/WildAWM)
- **LogicEnvGen** — Task-logic driven generation of logically diverse simulated environments for embodied AI, prioritizing test-view diversity over visual realism. / 2026-01 / [arXiv:2601.13556](https://arxiv.org/abs/260 [arXiv:2601.13556](https://arxiv.org/abs/2601.13556)
- **WebWorld** — Large-scale open Web simulator; trained on 1M+ real Web interactions; supports 30+ step long-horizon simulation; trained Qwen3-14B gains +9.2% on WebArena; inference-time search as a world model surpa [arXiv:2602.14721](https://arxiv.org/abs/2602.14721)
- **VirtualEnv** — Open-source simulation platform; programmatic task generation + game-like mechanics / 2026 / [arXiv:2601.07553](https://arxiv.org/abs/2601.07553) / ✅ Confirmed [arXiv:2601.07553](https://arxiv.org/abs/2601.07553)
- **SimWorld Studio** — UE5-based open platform whose SimCoder coding agent writes and executes engine-level code to build physically grounded 3D embodied environments with verifiable tasks, self-evolving from execution feed [arXiv:2605.09423](https://arxiv.org/abs/2605.09423)

## 调用提示

```
get_method(method_id="world_model")
plan_run(method_id="world_model", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
