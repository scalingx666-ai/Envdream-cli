# Method card: 难度自适应/能力边界校准 (difficulty_adapt)

> 依据策略模型当前通过率或预测难度，把任务难度在线调到能力边界（可学习区间），产出课程化环境。

## Stages
- **S1** 定义难度参数 d、策略能力参数与确定性通过率函数 → `seed.json`
- **S2** Env 暴露 rollout()/adapt() 工具，记录每轮 (d, pass rate) → `env.py`
- **S3** 任务 = 在 5 轮内把通过率校准到目标区间 [0.3, 0.7] → `scenario.json`
- **S4** checks 校验最终通过率在区间、难度单调收敛、轮次记录完整 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
通过率函数确定且可复算；终末通过率落在目标带；每次调整有依据（记录完整）。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- RLVE (Adaptive Verifiable Environments) https://arxiv.org/abs/2511.07317
- GenEnv https://arxiv.org/abs/2512.19682
- Easy2Hard-Bench: Standardized Difficulty Labels https://arxiv.org/abs/2409.18433
- Predicting Task Difficulty Without Rollouts https://arxiv.org/abs/2608.05797
- Depth Before Breadth https://arxiv.org/abs/2611.24697
- Curriculum RL from Easy to Hard https://arxiv.org/abs/2506.06632
- A Matter of TASTE: Improving Coverage and Difficulty of Agent Benchmarks https://arxiv.org/abs/2605.28556

## Skill card
`skills/envdream/references/methods/difficulty_adapt.md`
