# Method card: 垂直行业/企业办公环境 (domain_vertical)

> 在高保真行业系统（办公套件、报销审批、科学计算、医疗、安全运维）里搭任务，规则来自真实 SOP。

## Stages
- **S1** 写 SOP 规则表（阈值、审批层级、禁则）与业务对象 → `seed.json`
- **S2** Env 实现业务对象查询+变更工具，越权/违规操作抛错 → `env.py`
- **S3** 任务 = 按规定处理一批业务单据直到全部结案 → `scenario.json`
- **S4** checks 校验每张单据终态、总额、审计日志完整 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
终态与 SOP 一致；金额/数量可复算；审计日志含每步操作。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- OfficeBench https://arxiv.org/abs/2407.19056
- AppWorld https://arxiv.org/abs/2407.18901
- TheAgentCompany https://arxiv.org/abs/2412.14161
- ScienceBoard https://arxiv.org/abs/2505.19897
- SciAgentGym https://arxiv.org/abs/2602.12984
- Spreadsheet-RL https://arxiv.org/abs/2605.22642
- EnterpriseSynth https://arxiv.org/abs/2610.22412
- BixBench: a Comprehensive Benchmark for LLM-based Agents in Computational Biology https://arxiv.org/abs/2503.00096

## Skill card
`skills/envdream/references/methods/domain_vertical.md`
