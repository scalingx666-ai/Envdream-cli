# Method card: 桌面/OS 沙箱环境 (cua_sandbox)

> 以虚拟机/容器/模拟桌面为环境本体，把真实软件操作（点击、输入、快捷键）变成可重置、可评分的环境。

## Stages
- **S1** 定义可观测元素集（窗口/控件/文件）与可用动作集 → `seed.json`
- **S2** Env 维护桌面状态：open/click/type/hotkey 都改变 state 或抛错 → `env.py`
- **S3** 任务 = 用 UI 完成一个可检查的目标（保存文件 / 打开设置） → `scenario.json`
- **S4** 参考解 = 动作序列；checks 校验最终文件内容或系统设置 → `solution.json, checks.py`
- **S5** 过闸门导出 → `datasets/examples.jsonl`

## Verification
终态文件/设置与目标一致；动作合法性受状态约束（打开前不可点击）。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- OSWorld-MCP https://arxiv.org/abs/2510.24563
- OSWorld-MCP https://arxiv.org/abs/2510.24563
- Gym-Anything: Turn any Software into an Agent Environment https://arxiv.org/abs/2604.06126
- Windows Agent Arena https://arxiv.org/abs/2409.08264
- macOSWorld https://arxiv.org/abs/2506.04135
- CUA-GYM https://arxiv.org/abs/2605.25624
- OSUniverse https://arxiv.org/abs/2505.03570
- MobileWorld https://arxiv.org/abs/2512.19432

## Skill card
`skills/envdream/references/methods/cua_sandbox.md`
