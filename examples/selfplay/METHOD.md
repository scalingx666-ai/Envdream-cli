# Method card: 设计师↔求解者自博弈 (selfplay)

> 一个角色造/调环境，另一个角色求解，用求解结果反过来调节环境难度，形成闭环共演化。

## Stages
- **S1** 定义设计师可调参数与求解者策略集合 → `seed.json`
- **S2** Env 暴露 design/attempt/score 工具，记录每轮配置与结果 → `env.py`
- **S3** 任务 = 跑 2 轮共演化：设计师加难，求解者仍需可解 → `scenario.json`
- **S4** checks 校验轮数、难度单调上升、每轮求解结果被记录 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
每轮都有 design→attempt→score 闭环；难度参数递进；不得跳过记录直接改状态。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- SPADE https://arxiv.org/abs/2608.19197
- GenEnv https://arxiv.org/abs/2512.19682
- Self-Play SWE-RL (SSR) https://arxiv.org/abs/2512.18552
- EAU (Environment-Agent-User Co-evolution) https://arxiv.org/abs/2610.16523
- Skill Self-Play https://arxiv.org/abs/2607.22529
- Darwin-Claw https://arxiv.org/abs/2610.23574
- Multi-Agent Evolve https://arxiv.org/abs/2510.23595
- Digital Red Queen https://arxiv.org/abs/2601.03335

## Skill card
`skills/envdream/references/methods/selfplay.md`
