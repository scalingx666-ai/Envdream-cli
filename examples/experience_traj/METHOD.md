# Method card: 经验/交互轨迹合成 (experience_traj)

> 从演示、教程、真实轨迹或探针交互里合成可执行的流程/轨迹数据，要求目标状态达成且路径合法。

## Stages
- **S1** 把流程写成合法前置条件图（步骤→前置步骤） → `seed.json`
- **S2** Env 暴露 observe/act 工具，乱序步骤抛 ValueError，记录轨迹 → `env.py`
- **S3** 任务 = 产出并执行一条完整合法的流程轨迹 → `scenario.json`
- **S4** checks 校验轨迹步骤与顺序、每步副作用、终态目标达成 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
轨迹顺序合法；每步在轨迹中被记录；终态目标达成；乱序被拒绝。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- AgentTrek https://arxiv.org/abs/2412.09605
- AgentSynth https://github.com/sunblaze-ucb/AgentSynth
- ASTRA https://arxiv.org/abs/2601.21558
- Trajectory2Gym https://arxiv.org/abs/2610.33568
- SWE-Synth https://arxiv.org/abs/2504.14757
- SWE-Flow https://arxiv.org/abs/2506.09003
- TOUCAN https://arxiv.org/abs/2510.01179
- COVERT (Controllable and Verifiable Tool-Use Data Synthesis) https://arxiv.org/abs/2604.09813

## Skill card
`skills/envdream/references/methods/experience_traj.md`
