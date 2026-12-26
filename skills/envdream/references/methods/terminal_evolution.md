# 任务递归演化/加难（terminal_evolution）

> 从已验证的可解种子任务出发，递归扩展参考解并同步加严 verifier 与指令，生成更难但可复核的任务。

**何时用**：已有可解任务池，想提升难度/长度并保持可验证性。

**调研对应章节**：5. Terminal / Coding Environment Synthesis、7. Task / Scenario Synthesis

**目录库条目数**：33 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 选种子任务（含参考解与 verifier） → 产物 'seed.json'
- **S2** — Env 暴露 add_requirement / submit / evolve 等演化工具并维护版本 → 产物 'env.py'
- **S3** — 任务 = 增加一条更严约束并让参考解升级到 version 2 → 产物 'scenario.json'
- **S4** — checks 校验新约束已入 verifier、旧解会被拒、新解通过 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

演化后 verifier 拒绝旧解、接受新解；任务描述与 verifier 同步；版本号单调增。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/terminal_evolution
- 环境 id：csv_task_evolution；工具：add_requirement, evolve, get_task, submit_solution
- checks：check_version_evolved, check_requirement_and_test_added, check_new_verifier_rejects_v1, check_new_solution_passes_all, check_history_logged

## 代表工作（来自 awesome-environment）

- **RST (Recursive Synthetic Terminal Tasks)** — Recursive verified synthesis that extends reference solutions from seed tasks and realigns verifier and instruction, keeping long-horizon tasks consistent at scale. / 2026-08 / [arXiv:2608.05466](http [arXiv:2608.05466](https://arxiv.org/abs/2608.05466)
- **GEvol: Graph-Guided Benchmark Evolution for Terminal Agents** — Builds task dependency graphs over resources, operations, states, and goals to compose executable edits; preserves original verifiers while adding checks, validated by an independent constructor and f [arXiv:2612.29820](https://arxiv.org/abs/2612.29820)
- **BenchEvolver: Frontier Task Synthesis via Solution-Centric Evolution** — Solution-centric evolution: evolves reference solutions first and grounds problem statements and tests in executable semantics, producing harder verified variants on LiveCodeBench and SciCode. / 2026- [arXiv:2606.01286](https://arxiv.org/abs/2606.01286)
- **SkillSynth（Toward Scalable Terminal Task Synthesis via Skill Graphs）** — Models trajectories as scenario and skill sequences over a skill graph, sampling paths with inverse-frequency weighting to balance scenario-skill coverage; shows trajectory diversity drives training g [arXiv:2604.25727](https://arxiv.org/abs/2604.25727)
- **Depth Measurement for Terminal Tasks** — Shows turn count reflects model habits rather than task demands and LLM difficulty labels poorly track pass rates; re-characterizes depth by the actual work a task requires. / 2026-11 / [arXiv:2611.01 [arXiv:2611.01927](https://arxiv.org/abs/2611.01927)
- **TURTLE: Evolving Self-tuning Benchmarks for Long-Horizon Tool Use** — Unsupervised Environment Design (UED) for long-horizon tool use: a proposer, solver, and feedback generator co-evolve hard-yet-solvable tasks while summarizing solver failure modes to guide the next r [arXiv:2610.27307](https://arxiv.org/abs/2610.27307)
- **TRACE** — [arXiv:2610.11678](https://arxiv.org/abs/2610.11678) / Turns score changes into testable diagnoses by perturbing one part of an evaluation, separating capability gains from verifier brittleness. / ✅ N [arXiv:2610.11678](https://arxiv.org/abs/2610.11678)

## 调用提示

```
get_method(method_id="terminal_evolution")
plan_run(method_id="terminal_evolution", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
