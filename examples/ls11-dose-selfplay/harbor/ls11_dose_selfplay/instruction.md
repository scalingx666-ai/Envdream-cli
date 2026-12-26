# 剂量反应建模自博弈（设计师↔PK 模型）

## 目标

让设计师与 PK 模型共演化 3 轮：用 design(dose_index) 出题、用 attempt(model) 作答（model 用 pk_model）。依次跑剂量档 2（应成功）、4（应失败）、3（应成功），用来定位模型当前的可解边界。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- attempt(model) — 模型作答：model 取 pk_model / emax_model，按规则判定是否成功。
- best_solvable() — 返回已成功解出的最高剂量档位（无则 None）。
- design(dose_index) — 设计师给出一个剂量档位（1..5），难度随档位上升。
- list_rounds() — 返回全部轮次记录。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
