# Method card: 网站/应用→可验证副本环境 (web2replica)

> 把真实网站或应用规格重建/克隆成可离线执行、内部状态可控且可验证的 web/GUI 环境。

## Stages
- **S1** 把站点/应用写成路由、字段、业务规则三张表（统一规格） → `seed.json`
- **S2** Env 实现页面路由、表单提交、会话状态；非法提交返回错误 → `env.py`
- **S3** 任务 = 一段跨页面流程（搜→加购→用券→下单） → `scenario.json`
- **S4** 参考解 = 工具调用轨迹；checks 校验终态业务对象（订单金额/购物车） → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
终态数据库/业务对象正确且页面状态一致；非法路径被拒绝；关键页面文本不变量保持。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- InfiniteWeb https://arxiv.org/abs/2601.04126
- VeriEnv (Safe and Scalable Web Agent Learning via Recreated Websites) https://arxiv.org/abs/2603.10505
- WebUniverse https://arxiv.org/abs/2610.33149
- WebHarbor https://arxiv.org/abs/2611.03634
- RecreationWorld https://arxiv.org/abs/2609.22000
- WebArena-Infinity https://github.com/web-arena-x/webarena-infinity
- Weblica https://arxiv.org/abs/2605.06761
- GUI-Genesis https://arxiv.org/abs/2602.14093

## Skill card
`skills/envdream/references/methods/web2replica.md`
