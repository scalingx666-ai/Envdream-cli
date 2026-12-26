# Method card: 验证器/奖励合成与防作弊 (verifier_synth)

> 和任务一起合成检查函数/奖励/评分准则，并主动注入 hack 来证明 verifier 能识破捷径。

## Stages
- **S1** 列出可观测提交字段 + 已知捷径（hack）清单 → `seed.json`
- **S2** Env 暴露 add_check/evaluate 工具，检查项为声明式谓词 → `env.py`
- **S3** 任务 = 补检查项，使所有植入 hack 被拒且合法提交全过 → `scenario.json`
- **S4** checks 校验 hack 拒绝率=1、合法通过率=1、检查项不过度（合法项不被误杀） → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
对所有植入 hack 判决为 fail；对合法样本判决为 pass；新增检查项可解释。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- Hack-Verifiable Environments (HVE) https://arxiv.org/abs/2605.20744
- Hack-Verifiable Terminal Bench https://arxiv.org/abs/2608.22103
- SpecBench https://arxiv.org/abs/2605.21384
- Cheap Reward Hacking Detection https://arxiv.org/abs/2606.08893
- Reward Hacking Benchmark (RHB) https://arxiv.org/abs/2605.02964
- Agentic Rubrics as Contextual Verifiers for SWE Agents https://arxiv.org/abs/2601.04171
- EvilGenie https://arxiv.org/abs/2511.21654
- AgentV-RL https://arxiv.org/abs/2604.16004

## Skill card
`skills/envdream/references/methods/verifier_synth.md`
