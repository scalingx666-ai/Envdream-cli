# 桌面/OS 沙箱环境（cua_sandbox）

> 以虚拟机/容器/模拟桌面为环境本体，把真实软件操作（点击、输入、快捷键）变成可重置、可评分的环境。

**何时用**：computer-use agent；需要真实 OS 语义或可重置的桌面状态机。

**调研对应章节**：12. CUA / Computer Use、11. Sandbox Infra

**目录库条目数**：73 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 定义可观测元素集（窗口/控件/文件）与可用动作集 → 产物 'seed.json'
- **S2** — Env 维护桌面状态：open/click/type/hotkey 都改变 state 或抛错 → 产物 'env.py'
- **S3** — 任务 = 用 UI 完成一个可检查的目标（保存文件 / 打开设置） → 产物 'scenario.json'
- **S4** — 参考解 = 动作序列；checks 校验最终文件内容或系统设置 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

终态文件/设置与目标一致；动作合法性受状态约束（打开前不可点击）。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/cua_sandbox
- 环境 id：tiny_desktop；工具：click, open_app, snapshot, type_text
- checks：check_notes_saved, check_dark_mode_on, check_save_clicked, check_toggle_clicked, check_foreground_is_settings

## 代表工作（来自 awesome-environment）

- **OSWorld-MCP** — The first comprehensive and fair benchmark for computer-use agent tool invocation via MCP / 2025-10 / [arXiv:2510.24563](https://arxiv.org/abs/2510.24563) / ✅ New, confirmed [arXiv:2510.24563](https://arxiv.org/abs/2510.24563)
- **OSWorld-MCP** — The first comprehensive and fair benchmark for computer-use agent tool invocation via MCP / 2025-10 / [arXiv:2510.24563](https://arxiv.org/abs/2510.24563) / ✅ New, confirmed [arXiv:2510.24563](https://arxiv.org/abs/2510.24563)
- **Gym-Anything: Turn any Software into an Agent Environment** — [arXiv:2604.06126](https://arxiv.org/abs/2604.06126) / Multi-agent pipeline turns any software into an interactive CUA environment, building CUA-World (200 applications, 10K+ long-horizon tasks) and C [arXiv:2604.06126](https://arxiv.org/abs/2604.06126)
- **Windows Agent Arena** — Evaluating multi-modal OS agents at scale on Windows / 2024-09 / [arXiv:2409.08264](https://arxiv.org/abs/2409.08264) / ✅ New, confirmed [arXiv:2409.08264](https://arxiv.org/abs/2409.08264)
- **macOSWorld** — A multilingual interactive benchmark for GUI agents on macOS / 2025-06 / [arXiv:2506.04135](https://arxiv.org/abs/2506.04135) / ✅ New, confirmed [arXiv:2506.04135](https://arxiv.org/abs/2506.04135)
- **CUA-GYM** — [arXiv:2605.25624](https://arxiv.org/abs/2605.25624) / Generator/Discriminator dual-agent collaboration produces verifiable RLVR training tuples: 32,112 examples across 110 environments; CUA-GYM-A17B  [arXiv:2605.25624](https://arxiv.org/abs/2605.25624)
- **OSUniverse** — Benchmark for multimodal GUI-navigation agents emphasizing usability, extensibility, test coverage and automatic validation / 2025-05 / [arXiv:2505.03570](https://arxiv.org/abs/2505.03570) / ✅ New, co [arXiv:2505.03570](https://arxiv.org/abs/2505.03570)
- **MobileWorld** — Agent-user interactive and MCP-augmented mobile agent benchmark, motivated by AndroidWorld saturation / 2025-12 / [arXiv:2512.19432](https://arxiv.org/abs/2512.19432) / ✅ New, confirmed [arXiv:2512.19432](https://arxiv.org/abs/2512.19432)
- **LLM-in-Sandbox** — Virtualizes the computer as a code sandbox with only basic functionalities, showing a minimal setting already elicits general agentic intelligence / 2026-01 / [arXiv:2601.16206](https://arxiv.org/abs/ [arXiv:2601.16206](https://arxiv.org/abs/2601.16206)

## 调用提示

```
get_method(method_id="cua_sandbox")
plan_run(method_id="cua_sandbox", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
