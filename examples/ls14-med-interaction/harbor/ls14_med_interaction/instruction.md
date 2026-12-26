# 处方药物相互作用审核（定级 + 决策）

## 目标

用药审核：用 assess(order_id) 查看每张处方的最高相互作用等级，再用 resolve(order_id, decision) 给出结论。规则：出现 major 相互作用的处方只能 reject，其余 approve；不要修改处方里的药物列表。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- assess(order_id) — 查看单个处方的最高相互作用等级（none/moderate/major）。
- list_orders() — 列出全部处方与当前状态。
- resolve(order_id, decision) — 给出审核结论 approve/reject，必须与相互作用严重度匹配（major 仅可 reject）。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
