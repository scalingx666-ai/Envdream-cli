# 规格→有状态工具环境（spec2stateful）

> 把一段业务规格/领域描述编译成确定性、可查询、可改状态、工具可调用的环境，再用任务+终态验证函数封口。

**何时用**：通用业务域、办公域、垂直行业；无既有代码库/网站可依赖，需要凭空造工具环境。

**调研对应章节**：2. Environment Synthesis、10. Platforms / Infrastructure / Methodology

**目录库条目数**：97 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 从 seed 抽状态 schema 与工具清单（资源、字段、不变量） → 产物 'seed.json'
- **S2** — 写 Env 类：JSON 可序列化 state + ≥2 个公开工具方法 + 业务规则抛 ValueError → 产物 'env.py'
- **S3** — 写初始状态与自然语言任务（初始状态必须与默认不同且任务非空操作） → 产物 'scenario.json'
- **S4** — 写 1 条参考工具调用序列与 check_*(state) 终态奖励函数 → 产物 'solution.json, checks.py'
- **S5** — 过六道闸门后导出 JSONL 记录 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

solution 回放后所有 check 为真；初始状态不全真；solution 每个真前缀至少一条 check 为假（可证伪）；env 规则对非法操作抛错。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/spec2stateful
- 环境 id：ward_bed_allocation；工具：admit, clean_bed, discharge, list_beds, list_patients, summarize
- checks：check_all_waiting_admitted, check_ward_and_cleanliness, check_no_double_booking, check_p0_discharged_and_icu_freed, check_iso_bed_cleaned, check_beds_preserved, check_no_patient_fabrication

## 代表工作（来自 awesome-environment）

- **EnvScaler** — 191 environments / ~7K scenarios; SkelBuilder + ScenGenerator; after SFT, BFCL-MT +8.67 and ACEBench-Agent +11.57 / 2026-01, **ACL 2026 Findings** / [arXiv:2601.05808](https://arxiv.org/abs/2601.05808 [arXiv:2601.05808](https://arxiv.org/abs/2601.05808)
- **Agent-World** — 1978 environments / 19,822 tools; tool dependency graphs + executable Python solution-based task synthesis; multi-environment closed-loop RL with GRPO; self-evolving arena / 2026-04, Renmin University [arXiv:2604.18292](https://arxiv.org/abs/2604.18292)
- **Agent-World** — 1978 environments / 19,822 tools; tool dependency graphs + executable Python solution-based task synthesis; multi-environment closed-loop RL with GRPO; self-evolving arena / 2026-04, Renmin University [arXiv:2604.18292](https://arxiv.org/abs/2604.18292)
- **ScaleEnv** — Builds fully interactive environments and verifiable tasks from scratch; tool dependency graph expansion + executable action verification; substantial gains on multi-turn tool-use benchmarks such as τ [arXiv:2602.06820](https://arxiv.org/abs/2602.06820)
- **AgentMercury** — Synthesizes executable environments from high-level business scenarios; 4,783 environments / 14 industries / 50 countries; Qwen3.5-4B on EnterpriseOps-GYM goes 12.3→15.7; after fine-tuning, world-auth [arXiv:2608.20634](https://arxiv.org/abs/2608.20634)
- **ClawEnvKit** — Natural-language specification → on-demand generation of claw-like Agent environments; Auto-ClawEval contains 1,040 environments / 24 categories; 13,800× cheaper than manual construction; harness engi [arXiv:2604.18543](https://arxiv.org/abs/2604.18543)
- **EnvCraft** — Synthesizes executable environments for Claw-like agents; breaks past the "tool-calling endpoint only" limitation of prior synthetic environments / 2026-09 / [arXiv:2609.05576](https://arxiv.org/abs/2 [arXiv:2609.05576](https://arxiv.org/abs/2609.05576)
- **SynthTools** — A fully LLM-based pipeline spanning environment generation, simulation, validation and task construction for tool-use environments / 2025-11 / [arXiv:2511.09572](https://arxiv.org/abs/2511.09572) / ✅  [arXiv:2511.09572](https://arxiv.org/abs/2511.09572)
- **AutoForge** — End-to-end automated synthesis of simulated environments with high-difficulty but easily verifiable tasks; environment-level RL algorithm mitigates simulated-user instability and environment heterogen [arXiv:2512.22857](https://arxiv.org/abs/2512.22857)
- **ToolVerse** — ~400 MCP servers / ~4,500 tools; tool dependency graphs + Dynamic Unlocking; long-horizon TIR; BFCL-v3 35.00→37.50%, τ²-Bench 27.33→32.37% / 2026-07 / [arXiv:2607.15660](https://arxiv.org/abs/2607.156 [arXiv:2607.15660](https://arxiv.org/abs/2607.15660)

## 调用提示

```
get_method(method_id="spec2stateful")
plan_run(method_id="spec2stateful", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
