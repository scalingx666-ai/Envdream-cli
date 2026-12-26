# Method card: 任务递归演化/加难 (terminal_evolution)

> 从已验证的可解种子任务出发，递归扩展参考解并同步加严 verifier 与指令，生成更难但可复核的任务。

## Stages
- **S1** 选种子任务（含参考解与 verifier） → `seed.json`
- **S2** Env 暴露 add_requirement / submit / evolve 等演化工具并维护版本 → `env.py`
- **S3** 任务 = 增加一条更严约束并让参考解升级到 version 2 → `scenario.json`
- **S4** checks 校验新约束已入 verifier、旧解会被拒、新解通过 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
演化后 verifier 拒绝旧解、接受新解；任务描述与 verifier 同步；版本号单调增。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- RST (Recursive Synthetic Terminal Tasks) https://arxiv.org/abs/2608.05466
- GEvol: Graph-Guided Benchmark Evolution for Terminal Agents https://arxiv.org/abs/2612.29820
- BenchEvolver: Frontier Task Synthesis via Solution-Centric Evolution https://arxiv.org/abs/2606.01286
- SkillSynth（Toward Scalable Terminal Task Synthesis via Skill Graphs） https://arxiv.org/abs/2604.25727
- Depth Measurement for Terminal Tasks https://arxiv.org/abs/2611.01927
- TURTLE: Evolving Self-tuning Benchmarks for Long-Horizon Tool Use https://arxiv.org/abs/2610.27307
- TRACE https://arxiv.org/abs/2610.11678

## Skill card
`skills/envdream/references/methods/terminal_evolution.md`
