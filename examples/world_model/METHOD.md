# Method card: 世界模型/LLM 模拟环境 (world_model)

> 用学到的或代码化的世界模型替代真实后端，让环境按内部动力学演化并输出可校验的反馈。

## Stages
- **S1** 定义隐状态、可观测量、可执行动作与动力学规则 → `seed.json`
- **S2** Env 实现 observe/control 两类工具，每步确定性地推进动力学 → `env.py`
- **S3** 任务 = 在有限步内把隐状态/可观测指标调到目标区间 → `scenario.json`
- **S4** checks 校验终态指标与动作预算；参考解为控制序列 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
动力学可复现（同输入同轨迹）；终态指标达标；步数预算满足。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- Simia (Simulating Environments with Reasoning Models) https://arxiv.org/abs/2511.01824
- Qwen-AgentWorld https://arxiv.org/abs/2606.24597
- TRACE https://arxiv.org/abs/2610.11678
- WildAWM (Agent World Model in the Wild) https://arxiv.org/abs/2610.26828
- LogicEnvGen https://arxiv.org/abs/2601.13556
- WebWorld https://arxiv.org/abs/2602.14721
- VirtualEnv https://arxiv.org/abs/2601.07553
- SimWorld Studio https://arxiv.org/abs/2605.09423

## Skill card
`skills/envdream/references/methods/world_model.md`
