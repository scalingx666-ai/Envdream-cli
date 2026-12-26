# Method card: 程序化/规则生成环境 (procedural)

> 完全不用 LLM，靠规则/生成器从种子展开大量实例化任务，零边际成本且可无限出新实例。

## Stages
- **S1** 写好实例生成规则与合法性约束（种子 → 参数化实例） → `seed.json`
- **S2** Env 暴露 generate(n) / verify(id) 两个规则工具，保证确定性 → `env.py`
- **S3** 任务 = 生成 N 个互异且可验证的实例 → `scenario.json`
- **S4** checks 校验数量、互异性、每个实例通过规则验证、种子未被篡改 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
确定性（同 seed 同实例）；互异性；规则校验全过；生成器不可被绕过（防作弊）。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- PhantomEnvironments https://arxiv.org/abs/2609.40221
- RandomWorld (Procedural Environment Generation for Tool-Use Agents) https://arxiv.org/abs/2506.11045
- Reasoning Gym https://arxiv.org/abs/2505.24760
- Gym-V https://arxiv.org/abs/2603.15432
- AgentDrive https://arxiv.org/abs/2601.16964
- gg-bench: Measuring General Intelligence with Generated Games https://arxiv.org/abs/2505.07215
- Agentick https://arxiv.org/abs/2605.06869
- State2State https://arxiv.org/abs/2608.04934

## Skill card
`skills/envdream/references/methods/procedural.md`
