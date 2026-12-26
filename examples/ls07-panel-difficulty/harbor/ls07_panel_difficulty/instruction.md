# 基因面板难度校准（通过率入带）

## 目标

把基因位点面板的难度校准到模型的可学习带：通过率需落在 [0.3, 0.7]。用 try_difficulty(d) 依次试 d=3、d=7、d=5，然后 commit(5) 锁定；最多只能试 4 次。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- commit(d) — 锁定通过率在可学习带内的难度（必须是最后一次尝试的 d）。
- summary() — 返回已测轮次、已提交难度与剩余预算。
- try_difficulty(d) — 尝试一个 panel 难度（1..10，位点数由难度决定），记录确定性通过率。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
