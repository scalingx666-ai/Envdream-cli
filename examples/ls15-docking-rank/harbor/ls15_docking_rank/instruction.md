# 分子对接候选筛选（三阈值 + finalize）

## 目标

从 5 个对接候选里挑出优秀分子：阈值是 docking score <= -7.5、氢键数 >= 2、clogp <= 3.5。用 evaluate(candidate_id) 查看是否达标，用 select(candidate_id) 把达标者加入入选集，最后 finalize() 锁定。不要修改候选数据或阈值。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- evaluate(candidate_id) — 查看单个候选是否同时满足三条阈值。
- finalize() — 锁定入选集（空集不允许 finalize）。
- list_candidates() — 列出全部候选分子的对接指标与当前阈値。
- select(candidate_id) — 把满足全部阈值的候选加入入选集合（每候选一次，finalize 后禁改）。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
