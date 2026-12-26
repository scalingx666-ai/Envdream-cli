# Method card: 规格→有状态工具环境 (spec2stateful)

> 把一段业务规格/领域描述编译成确定性、可查询、可改状态、工具可调用的环境，再用任务+终态验证函数封口。

## Stages
- **S1** 从 seed 抽状态 schema 与工具清单（资源、字段、不变量） → `seed.json`
- **S2** 写 Env 类：JSON 可序列化 state + ≥2 个公开工具方法 + 业务规则抛 ValueError → `env.py`
- **S3** 写初始状态与自然语言任务（初始状态必须与默认不同且任务非空操作） → `scenario.json`
- **S4** 写 1 条参考工具调用序列与 check_*(state) 终态奖励函数 → `solution.json, checks.py`
- **S5** 过六道闸门后导出 JSONL 记录 → `datasets/examples.jsonl`

## Verification
solution 回放后所有 check 为真；初始状态不全真；solution 每个真前缀至少一条 check 为假（可证伪）；env 规则对非法操作抛错。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- EnvScaler https://arxiv.org/abs/2601.05808
- Agent-World https://arxiv.org/abs/2604.18292
- Agent-World https://arxiv.org/abs/2604.18292
- ScaleEnv https://arxiv.org/abs/2602.06820
- AgentMercury https://arxiv.org/abs/2608.20634
- ClawEnvKit https://arxiv.org/abs/2604.18543
- EnvCraft https://arxiv.org/abs/2609.05576
- SynthTools https://arxiv.org/abs/2511.09572

## Skill card
`skills/envdream/references/methods/spec2stateful.md`
