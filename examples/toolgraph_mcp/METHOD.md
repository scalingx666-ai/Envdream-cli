# Method card: 工具依赖图 / MCP 生态环境 (toolgraph_mcp)

> 以工具集合与依赖图为骨架，按依赖逐步解锁并组合工具，构造多轮长程可执行任务。

## Stages
- **S1** 列工具清单+依赖边+每个工具的输入输出契约 → `seed.json`
- **S2** Env 维护已解锁工具集合与调用日志；未解锁调用抛错 → `env.py`
- **S3** 任务 = 依次解锁并调用三条依赖工具链产出目标工件 → `scenario.json`
- **S4** checks 校验解锁集合、调用顺序合法性与目标工件 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
每个已调用工具的前置依赖都已解锁；目标工件与调用日志一致。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- ToolVerse https://arxiv.org/abs/2607.15660
- MCP-Universe RL https://arxiv.org/abs/2608.22167
- MCP-Universe RL https://arxiv.org/abs/2608.22167
- SynthAPI (Scaling Laws for Tool-Use Agents) https://arxiv.org/abs/2610.37648
- EE-MCP https://arxiv.org/abs/2604.09815
- MCP-Flow https://arxiv.org/abs/2510.24284
- ToolSandbox (Apple) https://github.com/apple/ToolSandbox
- ToolSpace https://arxiv.org/abs/2611.05036

## Skill card
`skills/envdream/references/methods/toolgraph_mcp.md`
