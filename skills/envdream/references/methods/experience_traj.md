# 经验/交互轨迹合成（experience_traj）

> 从演示、教程、真实轨迹或探针交互里合成可执行的流程/轨迹数据，要求目标状态达成且路径合法。

**何时用**：需要轨迹级 SFT/RL 数据；有流程顺序约束的任务（报销、开户、部署等）。

**调研对应章节**：3. Experience / Interaction Synthesis、13. Data Synthesis (Trajectories / Tool-Use / Reasoning Data)

**目录库条目数**：80 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 把流程写成合法前置条件图（步骤→前置步骤） → 产物 'seed.json'
- **S2** — Env 暴露 observe/act 工具，乱序步骤抛 ValueError，记录轨迹 → 产物 'env.py'
- **S3** — 任务 = 产出并执行一条完整合法的流程轨迹 → 产物 'scenario.json'
- **S4** — checks 校验轨迹步骤与顺序、每步副作用、终态目标达成 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

轨迹顺序合法；每步在轨迹中被记录；终态目标达成；乱序被拒绝。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/experience_traj
- 环境 id：passport_renewal_flow；工具：act, observe, summary
- checks：check_all_steps_completed, check_trajectory_logged, check_receipt_issued, check_no_duplicate_or_unknown_steps, check_trajectory_matches_completed

## 代表工作（来自 awesome-environment）

- **AgentTrek** — Three-stage scalable synthesis pipeline: harvest and filter tutorial texts, guiding replay, trajectory generation; **ICLR 2025 Spotlight** / 2024-12 / [arXiv:2412.09605](https://arxiv.org/abs/2412.096 [arXiv:2412.09605](https://arxiv.org/abs/2412.09605)
- **AgentSynth** — Scalable task generation for generalist computer-use agents (ICLR 2026). / 2025-05 / [sunblaze-ucb/AgentSynth](https://github.com/sunblaze-ucb/AgentSynth) / ✅ New, confirmed [sunblaze-ucb/AgentSynth](https://github.com/sunblaze-ucb/AgentSynth)
- **ASTRA** — Automated synthesis of agentic trajectories and reinforcement arenas without manual intervention / 2026-01 / [arXiv:2601.21558](https://arxiv.org/abs/2601.21558) / ✅ New, confirmed [arXiv:2601.21558](https://arxiv.org/abs/2601.21558)
- **Trajectory2Gym** — Successful trajectories are not automatically useful supervision; requires compositional coverage and decision grounding (each action justified by learner-visible history) before turning trajectories  [arXiv:2610.33568](https://arxiv.org/abs/2610.33568)
- **SWE-Synth** — Repository-level synthesis of realistic, verifiable, process-aware bug-fix datasets / 2025-04 / [arXiv:2504.14757](https://arxiv.org/abs/2504.14757) / ✅ New, confirmed [arXiv:2504.14757](https://arxiv.org/abs/2504.14757)
- **SWE-Flow** — Infers incremental development steps from unit tests (TDD-grounded synthesis) via a Runtime Dependency Graph; **ICML 2025** / 2025-06 / [arXiv:2506.09003](https://arxiv.org/abs/2506.09003) / ✅ New, co [arXiv:2506.09003](https://arxiv.org/abs/2506.09003)
- **TOUCAN** — 1.5M trajectories / ~500 real MCP environments; currently the largest public tool-Agent dataset; after fine-tuning, BFCL V3 surpasses larger closed-source models and advances the MCP-Universe Bench Pa [arXiv:2510.01179](https://arxiv.org/abs/2510.01179)
- **COVERT (Controllable and Verifiable Tool-Use Data Synthesis)** — Two-stage pipeline: self-evolving synthesis with multi-level validation, then oracle-preserving augmentation (distractor tools, ambiguous queries, noise) to raise environment complexity for RL. / 2026 [arXiv:2604.09813](https://arxiv.org/abs/2604.09813)
- **SkillGym** — Crawls internet agent skills, keeps only offline-reproducible ones; a builder-reviewer pipeline makes difficulty-controlled tasks with reference solutions and executable verifiers (6.8K envs, 19K veri [arXiv:2609.37539](https://arxiv.org/abs/2609.37539)
- **Mock Worlds, Real Skills** — The SYNTHAGENT framework: LLM user simulator + mock tool system + rubric rewards; significant gains on 14 datasets / 2026, **ACL 2026 Long** / [arXiv:2601.22511](https://arxiv.org/abs/2601.22511) / ✅  [arXiv:2601.22511](https://arxiv.org/abs/2601.22511)

## 调用提示

```
get_method(method_id="experience_traj")
plan_run(method_id="experience_traj", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
