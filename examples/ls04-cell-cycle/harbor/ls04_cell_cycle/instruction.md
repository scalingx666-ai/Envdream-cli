# 细胞周期分期：按 S/G2M 评分分期并统计比例

## 目标

有 5 个细胞 C1–C5，各有 S 期与 G2M 期打分（s_score / g2m_score），阈值 0.5。判定规则：g2m_score >= 0.5 且 g2m_score > s_score 判 G2M；否则若 s_score >= 0.5 判 S；否则判 G1。请用 score_phase(cell) 查看结果，再用 assign_phase 给所有细胞分期（不得改分数），最后调用 proportions() 输出各期细胞数与占比。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- assign_phase(cell, phase) — 为细胞指定相位（G1/S/G2M），每个细胞只能分期一次。
- list_cells() — 列出所有细胞 id 与判定阈值。
- proportions() — 统计各相位细胞数与占比（要求至少已有一个细胞被分期）。
- score_phase(cell) — 查看单个细胞的 S/G2M 分数，以及按规则应判定的相位。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
