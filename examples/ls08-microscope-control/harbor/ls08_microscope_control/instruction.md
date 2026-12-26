# 显微成像平台对焦与温控（确定性动力学）

## 目标

显微成像平台当前焦点 128.0um、温度 25.0°C、6 步预算。请用 control(device, value) 调对焦电机 focus_motor（0-100）和制冷器 cooler（0/1），把焦点调到 99.5–100.5um 之间并把温度降到 24.0°C 以下。每次 control 消耗 1 步。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- control(device, value) — 设置一个执行器（focus_motor 0..100 或 cooler 0/1）并推进平台一步。
- observe() — 读取当前焦点、温度、是否合焦与剩余步数预算。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
