# 临床队列表格清洗（校验 + 修复 + 锁定）

## 目标

清洗一份临床队列表格：age 必须是 18–90 的整数、sex 只能是 F/M、weight_kg 必须在 30–300 之间。先用 validate(row_id) 逐行校验 5 行（R1–R5），再用 fix(row_id, field, value) 修复脏值（每修完自动重新校验），最后 finalize() 锁定。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- finalize() — 全表校验无问题后锁定。
- fix(row_id, field, value) — 修复一行的某个字段（字段名与取值都必须合法），并重新校验该行。
- list_rows() — 列出全部受试者行与规则。
- validate(row_id) — 校验一行并记录问题字段列表。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
