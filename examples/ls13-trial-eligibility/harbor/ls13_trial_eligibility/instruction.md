# 临床试验入排筛选（screen + enroll）

## 目标

按入排标准筛选试验受试者：年龄>=18、EGFR>=45、既往治疗线数<=1、且未怀孕。先用 screen(subject_id, verdict) 对 S1–S5 给出 eligible/ineligible（必须与标准一致），再用 enroll(subject_id) 入组合格者。不要修改受试者原始字段。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- enroll(subject_id) — 入组一个已筛选且合格的受试者。
- list_subjects() — 列出全部受试者的入排字段与当前状态。
- screen(subject_id, verdict) — 按入排标准给受试者一个合格判定（必须与标准计算结果一致）。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
