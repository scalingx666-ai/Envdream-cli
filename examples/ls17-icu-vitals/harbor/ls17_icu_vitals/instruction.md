# ICU 生命体征控制（升压药/补液动力学）

## 目标

ICU 患者当前 HR=128、MAP=58、SpO2=93、告警开启，时间预算 4 步。用 control(device, value) 调升压药 vasopressor（0-10）和补液 fluid（0-100），把 HR 降到 100 以下、MAP 升到 65 以上、SpO2 升到 95 以上并解除告警。每次 control 消耗 1 步。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- control(device, value) — 设置升压药 vasopressor（0..10）或补液 fluid（0..100）并推进一个时间步。
- observe() — 读取当前生命体征、设备设定与剩余步数。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
