# 显微图像筛选（面积/圆度/强度三阈值）

## 目标

从 5 张显微图像里挑出可分析图像：阈值是面积 50–500 px、圆度 >= 0.6、平均强度 >= 100。用 evaluate(image_id) 查看是否达标，用 accept(image_id) 纳入达标者，最后 finalize() 锁定。不要改图像指标或阈值。

## 可用工具

环境由 `/app/env.py` 的 `Env` 类定义，状态持久化在 `/app/state.json`（初始等于 `/app/initial_state.json`）。
只能通过下面的命令行调用工具，**不要直接编辑 state.json**：

```bash
python3 /app/envctl.py list-tools                 # 工具清单与参数
python3 /app/envctl.py show-state                 # 当前状态
python3 /app/envctl.py call <tool> '<json-args>'  # 调用工具，成功后状态写回 /app/state.json
```

工具清单（参数为关键字参数）：

- accept(image_id) — 纳入一张满足全部阈值的图像（每张一次，finalize 后禁改）。
- evaluate(image_id) — 查看单张图像是否满足面积/圆度/强度三项阈值。
- finalize() — 锁定入选图像集（空集不允许 finalize）。
- list_images() — 列出全部图像的形态学指标与阈值。

## 交付物

- 通过工具调用达成上述目标；完成后 `/app/state.json` 应处于目标终态。

## 注意

- 非法操作会被工具拒绝（返回 ok=false 且非零退出码），请据此修正下一步。
- 不要修改 `/app/env.py`、`/app/envctl.py`、`/app/initial_state.json`。
