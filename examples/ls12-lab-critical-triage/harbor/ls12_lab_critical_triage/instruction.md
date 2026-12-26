# 检验科危急值分诊（分级 + 上报 + 审计）

## 目标

按检验科危急值 SOP 分诊 4 条化验（L1 K+ 6.2、L2 Na+ 128、L3 Glucose 22.0、L4 Hb 6.5）：先用 triage(lab_id, level) 给出正确级别（normal/abnormal/critical，必须与参考区间和危急阈值算出的结果一致），再对 critical 的化验调用 notify(lab_id) 上报危急值。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- list_labs() — 列出全部待分诊化验（含参考区间与危急阈值）。
- notify(lab_id) — 上报危急值（只有 critical 才能 notify，且每条一次）。
- triage(lab_id, level) — 给一条化验定级（normal/abnormal/critical），必须与按阈值计算的结果一致。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
