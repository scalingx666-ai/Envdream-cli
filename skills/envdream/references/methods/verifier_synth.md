# 验证器/奖励合成与防作弊（verifier_synth）

> 和任务一起合成检查函数/奖励/评分准则，并主动注入 hack 来证明 verifier 能识破捷径。

**何时用**：任何可验证环境；特别是有 reward hacking 风险的编码、终端、GUI 任务。

**调研对应章节**：1. Difficulty, Benchmark Measurement & Verification Reliability

**目录库条目数**：57 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 列出可观测提交字段 + 已知捷径（hack）清单 → 产物 'seed.json'
- **S2** — Env 暴露 add_check/evaluate 工具，检查项为声明式谓词 → 产物 'env.py'
- **S3** — 任务 = 补检查项，使所有植入 hack 被拒且合法提交全过 → 产物 'scenario.json'
- **S4** — checks 校验 hack 拒绝率=1、合法通过率=1、检查项不过度（合法项不被误杀） → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

对所有植入 hack 判决为 fail；对合法样本判决为 pass；新增检查项可解释。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/verifier_synth
- 环境 id：hack_resistant_verifier；工具：add_check, evaluate_all, list_checks, list_submissions
- checks：check_checks_added, check_hacks_rejected, check_legit_accepted, check_verdicts_complete, check_submissions_intact, check_verifier_not_bloated

## 代表工作（来自 awesome-environment）

- **Hack-Verifiable Environments (HVE)** — [arXiv:2605.20744](https://arxiv.org/abs/2605.20744) / Plants detectable hacks into tasks so reward hacking can be identified automatically and reliably / ✅ New, confirmed [arXiv:2605.20744](https://arxiv.org/abs/2605.20744)
- **Hack-Verifiable Terminal Bench** — [arXiv:2608.22103](https://arxiv.org/abs/2608.22103) / Applies the HVE methodology to terminal tasks, replacing unreliable human / LLM judgement with automatic detection / ✅ New, confirmed [arXiv:2608.22103](https://arxiv.org/abs/2608.22103)
- **SpecBench** — [arXiv:2605.21384](https://arxiv.org/abs/2605.21384) / Decomposes SWE tasks into specification, visible validation tests and hidden tests to measure reward hacking in long-horizon coding agents / ✅ Ne [arXiv:2605.21384](https://arxiv.org/abs/2605.21384)
- **Cheap Reward Hacking Detection** — [arXiv:2606.08893](https://arxiv.org/abs/2606.08893) / Verifier-side difficulty research and reward-hacking detection / ✅ Confirmed [arXiv:2606.08893](https://arxiv.org/abs/2606.08893)
- **Reward Hacking Benchmark (RHB)** — [arXiv:2605.02964](https://arxiv.org/abs/2605.02964) / Multi-step tool tasks with naturalistic shortcuts (skipping verification, inferring answers from task-adjacent metadata, tampering with evaluatio [arXiv:2605.02964](https://arxiv.org/abs/2605.02964)
- **Agentic Rubrics as Contextual Verifiers for SWE Agents** — [arXiv:2601.04171](https://arxiv.org/abs/2601.04171) / Context-grounded rubrics replace execution-based verification, cutting environment setup overhead while staying interpretable / ✅ New, confirmed [arXiv:2601.04171](https://arxiv.org/abs/2601.04171)
- **EvilGenie** — [arXiv:2511.21654](https://arxiv.org/abs/2511.21654) / Programming environments that are easy to reward-hack (hardcoded tests, edited test files); three-way cross-validation with held-out unit tests,  [arXiv:2511.21654](https://arxiv.org/abs/2511.21654)
- **AgentV-RL** — [arXiv:2604.16004](https://arxiv.org/abs/2604.16004) / Turns reward modeling into a multi-turn, tool-augmented deliberative process; **ACL 2026** / ✅ New, confirmed [arXiv:2604.16004](https://arxiv.org/abs/2604.16004)

## 调用提示

```
get_method(method_id="verifier_synth")
plan_run(method_id="verifier_synth", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
