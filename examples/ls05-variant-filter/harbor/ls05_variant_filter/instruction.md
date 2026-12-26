# 变异判读验证器防作弊（补检查项 + hack 反证）

## 目标

变异判读流水线的验证器目前只检查 passes_qc（1 条 checks），导致三个走捷径的提交被判通过：hack-1 没用人群频率、hack-2 伪造了注释、hack-3 没过质控。请用 add_check 追加声明式检查（字段 + equals/not_equals），在保住 valid-1 与 valid-2 的前提下让三个 hack 全部被拒，然后调用 evaluate_all() 出判决。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- add_check(check_id, field, op, value) — 追加一条声明式检查（field <op> value）；重复 id、未知字段、非法 op 抛错。
- evaluate_all() — 逐条评估所有提交，写出 verdicts。
- list_checks() — 列出当前检查项。
- list_submissions() — 列出全部变异判读提交及其可检查字段。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
