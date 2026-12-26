# 机房制冷站确定性动力学模拟

## 目标

机房制冷站当前温度 34.5°C、告警已触发，步数预算 6 步。请用 control(device, value) 依次调节阀门 valve（0-100）、风机 fan（0-100）和冷水机 chiller（0/1），在预算内把温度降到 24.0°C 以下、湿度不超过 45% 并解除告警。每次 control 调用都会消耗 1 步。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- control(device, value) — Set one actuator (valve/fan/chiller) and advance the plant one step.
- observe() — Read the current sensors (temp_c, humidity, alarm) and remaining step budget.

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
