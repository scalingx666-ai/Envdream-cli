# 药物扰动差异表达：筛选显著基因

## 目标

药物扰动 vs 对照的差异表达结果已算好（genes 里每个基因有 log2fc 与 padj），阈值是 |log2fc| >= 0.5 且 padj <= 0.05。请用 compute_de 查看各基因，再用 add_candidate 把满足阈值的基因加入候选集，最后 finalize() 锁定。不要修改 genes 或 thresholds。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- add_candidate(gene) — 把满足显著阈值的基因加入候选集（每个基因一次）。
- compute_de(gene) — 查看单个基因的效应量与校正 p 值，并给出是否达到显著阈值。
- finalize() — 锁定候选集（候选集为空时不允许 finalize）。
- list_genes() — 列出所有基因的 log2fc 与 padj，以及当前阈值。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
