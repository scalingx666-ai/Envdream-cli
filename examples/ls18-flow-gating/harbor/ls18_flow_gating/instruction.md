# 流式细胞术门控序列（有序轨迹 + 回执）

## 目标

按流式细胞术的合法门控顺序完成全部五步：fsc_ssc → singlets → live_cells → cd45_pos → cd3_pos。每一步都必须用 act(gate) 执行，不能跳步或乱序；cd3_pos 完成后会得到门控回执 GATE-77。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- act(gate) — 执行一个门控步骤（前置门必须都已完成、且不能重复）。
- observe() — 返回已完成门、当前可执行门与剩余门。
- summary() — 返回已完成门、回执与轨迹长度。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
