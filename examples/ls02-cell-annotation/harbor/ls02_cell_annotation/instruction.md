# 细胞类型注释：用 marker 分数标注 cluster

## 目标

对 CL1–CL5 这 5 个 cluster 做细胞类型注释。用 marker_scores(cluster) 看每个 cluster 在各 marker 基因上的分数，按“得分最高的 marker 所属标签”来定类型（T_cell=CD3D/CD4/CD8A，B_cell=MS4A1，Monocyte=CD14，Epithelial=EPCAM），用 annotate(cluster, label) 逐个注释，直到 unannotated() 为空。不要修改 marker 分数或 allowed_labels。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- annotate(cluster, label) — 为 cluster 指定一个细胞类型标签（每个 cluster 只能注释一次）。
- list_clusters() — 列出所有待注释 cluster 的 id。
- marker_scores(cluster) — 查看某个 cluster 在每个 marker 基因上的分数。
- unannotated() — 列出还没有注释的 cluster。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
