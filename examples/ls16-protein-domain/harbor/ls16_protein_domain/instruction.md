# 蛋白结构域注释（打分 argmax）

## 目标

对 4 个蛋白（Pr1–Pr4）做结构域注释：用 domain_scores(protein_id) 看每个家族打分，按“打分最高的家族”用 annotate(protein_id, family) 注释，直到 unannotated() 为空。不要改打分或 allowed_families。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- annotate(protein_id, family) — 为蛋白指定一个结构域家族（每个蛋白只能注释一次）。
- domain_scores(protein_id) — 查看单个蛋白在每个结构域家族上的打分。
- list_proteins() — 列出待注释蛋白与允许的家族列表。
- unannotated() — 列出尚未注释的蛋白。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
