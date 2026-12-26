# 实验流水线工具解锁（登记→提取→建库→QC）

## 目标

完成一次实验流水线并出 QC 报告：先用 register_sample 依次登记 S1、S2、S3（样本表在 world.samples 里），再 unlock 并 invoke extract_dna、sequence_lib、qc_report。要求 artifacts.report 精确等于 ASSAY QC | samples=3 libs=3 status=PASS，且不要修改 world 里的样本表。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- invoke(tool_name, args) — 调用一个已解锁的工具，写出确定性 artifact。
- list_tools() — 列出工具、依赖与解锁状态。
- unlock(tool_name) — 解锁一个工具：所有依赖必须既已解锁、又至少被调用过一次。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
