# 临床队列随机化（LCG 确定性生成 + 均衡分臂）

## 目标

对临床试验队列做随机化：先用 generate_cohort(5) 生成 5 个受试者 P1–P5，再用 randomize() 按 seed 做均衡分臂（分到 A/B 两臂），最后调 balance_check() 记录均衡检查。不要修改 seed，也不要手动改 patients。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- balance_check() — 检查两臂人数差 <=1 并记录 log。
- generate_cohort(n) — 按 seed 生成 n 个受试者（n 在 4..8）：年龄 25..69，性别 F/M 由 LCG 决定。
- randomize() — 对已生成队列做确定性随机化：按 (LCG 分值, id) 排序后交替分到 A/B 臂。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
