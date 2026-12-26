# Method card: 具身与多智能体/社会模拟环境 (embodied_multiagent)

> 在网格/连续空间或多智能体社会里定义实体、动作、物理与社会规则，任务要求多主体协同达成目标。

## Stages
- **S1** 定义网格/坐标、实体、动作集与协同规则 → `seed.json`
- **S2** Env 实现移动/交互工具，越界与撞墙抛错，维护多智能体状态 → `env.py`
- **S3** 任务 = 两主体协作把物品搬到目标点并各回到站点 → `scenario.json`
- **S4** checks 校验物品位置、主体位置、碰撞与步数预算 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
所有主体终态满足目标；无碰撞/越界；步数预算内；物品守恒（防作弊）。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- ProcTHOR https://arxiv.org/abs/2206.06994
- Habitat 3.0 https://arxiv.org/abs/2310.13724
- BEHAVIOR-1K https://arxiv.org/abs/2403.09227
- MineDojo https://arxiv.org/abs/2206.08853
- Generative Agents https://arxiv.org/abs/2304.03442
- CAMEL https://arxiv.org/abs/2303.17760
- AgentVerse https://arxiv.org/abs/2308.10848
- MetaGPT https://arxiv.org/abs/2308.00352

## Skill card
`skills/envdream/references/methods/embodied_multiagent.md`
