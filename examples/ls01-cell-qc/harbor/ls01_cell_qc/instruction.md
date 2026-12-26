# 单细胞 RNA-seq 质控：过滤低质量细胞与基因

## 目标

初始有 6 个细胞 C1–C6（n_genes、mito_frac）与 4 个基因 G1–G4（值为表达该基因的细胞数）。请先以 min_genes=1000、max_mito_pct=10 过滤细胞：n_genes<1000 或 线粒体比例>10% 的细胞被移除，并把原因写入 removed；再以 min_cells=2 过滤基因：表达细胞数<2 的基因被移除。完成后 summary() 应显示剩余 3 个细胞与 3 个基因，且原始计数不被改动。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- filter_cells(min_genes, max_mito_pct) — 按 n_genes >= min_genes 且 mito_frac*100 <= max_mito_pct 过滤细胞，被移除的细胞写入 removed。
- filter_genes(min_cells) — 移除表达细胞数低于 min_cells 的基因。
- inspect_matrix() — 查看当前细胞表（n_genes / mito_frac）与基因表达细胞数。
- summary() — 汇总当前细胞数、基因数与已应用过滤器。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
