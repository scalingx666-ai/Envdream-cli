# 程序化/规则生成环境（procedural）

> 完全不用 LLM，靠规则/生成器从种子展开大量实例化任务，零边际成本且可无限出新实例。

**何时用**：有明确可参数化的规则族（网格、约束满足、随机图、口诀题）；需要防污染或海量实例。

**调研对应章节**：7. Task / Scenario Synthesis、2. Environment Synthesis

**目录库条目数**：11 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 写好实例生成规则与合法性约束（种子 → 参数化实例） → 产物 'seed.json'
- **S2** — Env 暴露 generate(n) / verify(id) 两个规则工具，保证确定性 → 产物 'env.py'
- **S3** — 任务 = 生成 N 个互异且可验证的实例 → 产物 'scenario.json'
- **S4** — checks 校验数量、互异性、每个实例通过规则验证、种子未被篡改 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

确定性（同 seed 同实例）；互异性；规则校验全过；生成器不可被绕过（防作弊）。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/procedural
- 环境 id：subset_sum_generator；工具：generate, list_instances, verify
- checks：check_five_instances, check_all_verified, check_witnesses_valid, check_deterministic_from_seed

## 代表工作（来自 awesome-environment）

- **PhantomEnvironments** — Synthetic environments generated entirely by rules (no LLM, zero marginal cost) train capable search agents, avoiding hallucination and contamination / 2026-09 / [arXiv:2609.40221](https://arxiv.org/a [arXiv:2609.40221](https://arxiv.org/abs/2609.40221)
- **RandomWorld (Procedural Environment Generation for Tool-Use Agents)** — Procedurally generates interactive tools and compositional tool-use data, fixing the non-interactive / non-compositional gap; **EMNLP 2025** / 2025-05 / [arXiv:2506.11045](https://arxiv.org/abs/2506.1 [arXiv:2506.11045](https://arxiv.org/abs/2506.11045)
- **Reasoning Gym** — Over 100 reasoning-environment data generators and verifiers with adjustable complexity and unbounded generation; **NeurIPS 2025 Spotlight** / 2025-05 / [arXiv:2505.24760](https://arxiv.org/abs/2505.2 [arXiv:2505.24760](https://arxiv.org/abs/2505.24760)
- **Gym-V** — 179 procedural visual environments across 10 domains, with controllable difficulty / 2026 / [arXiv:2603.15432](https://arxiv.org/abs/2603.15432) / ✅ Confirmed [arXiv:2603.15432](https://arxiv.org/abs/2603.15432)
- **AgentDrive** — LLM prompt generates JSON driving scenarios; 300K scenarios / 2026-01 / [arXiv:2601.16964](https://arxiv.org/abs/2601.16964) / ✅ Confirmed [arXiv:2601.16964](https://arxiv.org/abs/2601.16964)
- **gg-bench: Measuring General Intelligence with Generated Games** — [arXiv:2505.07215](https://arxiv.org/abs/2505.07215) / LLM generates game descriptions implemented as Gym environments; a data-generating process that can emit new evaluation instances on demand / ✅ N [arXiv:2505.07215](https://arxiv.org/abs/2505.07215)
- **Agentick** — Procedurally generates 37 tasks with a Gymnasium interface + oracle policy + SFT data / General sequential decision-making evaluation; [arXiv:2605.06869](https://arxiv.org/abs/2605.06869) [arXiv:2605.06869](https://arxiv.org/abs/2605.06869)
- **State2State** — Derives intermediate training tasks from environment exploration states, with state-matching verification / 2026-08, THUNLP / [arXiv:2608.04934](https://arxiv.org/abs/2608.04934) / ✅ Confirmed [arXiv:2608.04934](https://arxiv.org/abs/2608.04934)
- **Graph2Eval** — Knowledge-graph-driven multimodal task generation; document understanding + Web interaction; 1319 tasks / 2025-10, **CVPR 2026** / [arXiv:2510.00507](https://arxiv.org/abs/2510.00507) / ✅ Confirmed [arXiv:2510.00507](https://arxiv.org/abs/2510.00507)

## 调用提示

```
get_method(method_id="procedural")
plan_run(method_id="procedural", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
