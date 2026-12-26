# 工具依赖图 / MCP 生态环境（toolgraph_mcp）

> 以工具集合与依赖图为骨架，按依赖逐步解锁并组合工具，构造多轮长程可执行任务。

**何时用**：工具链/MCP 服务器生态；任务需要多工具顺序依赖或动态解锁。

**调研对应章节**：8. MCP Tool Environments & Ecosystem、2. Environment Synthesis

**目录库条目数**：25 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 列工具清单+依赖边+每个工具的输入输出契约 → 产物 'seed.json'
- **S2** — Env 维护已解锁工具集合与调用日志；未解锁调用抛错 → 产物 'env.py'
- **S3** — 任务 = 依次解锁并调用三条依赖工具链产出目标工件 → 产物 'scenario.json'
- **S4** — checks 校验解锁集合、调用顺序合法性与目标工件 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

每个已调用工具的前置依赖都已解锁；目标工件与调用日志一致。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/toolgraph_mcp
- 环境 id：orders_toolgraph；工具：invoke, list_tools, unlock
- checks：check_all_tools_unlocked, check_invocation_sequence, check_unlock_order_valid, check_report_exact, check_summary_correct, check_world_intact

## 代表工作（来自 awesome-environment）

- **ToolVerse** — ~400 MCP servers / ~4,500 tools; tool dependency graphs + Dynamic Unlocking; long-horizon TIR; BFCL-v3 35.00→37.50%, τ²-Bench 27.33→32.37% / 2026-07 / [arXiv:2607.15660](https://arxiv.org/abs/2607.156 [arXiv:2607.15660](https://arxiv.org/abs/2607.15660)
- **MCP-Universe RL** — RL framework for MCP tool-use agents: environment isolation for hundreds of concurrent trajectories plus rollout scheduling that keeps the GPU busy / 2026-08 / [arXiv:2608.22167](https://arxiv.org/abs [arXiv:2608.22167](https://arxiv.org/abs/2608.22167)
- **MCP-Universe RL** — RL framework for MCP tool-use agents: environment isolation for hundreds of concurrent trajectories plus rollout scheduling that keeps the GPU busy / 2026-08 / [arXiv:2608.22167](https://arxiv.org/abs [arXiv:2608.22167](https://arxiv.org/abs/2608.22167)
- **SynthAPI (Scaling Laws for Tool-Use Agents)** — Explicitly controls environment diversity along the tools, tasks and database axes; 458,752 tasks across 84 environments yield a reproducible scaling law / 2026-10 / [arXiv:2610.37648](https://arxiv.o [arXiv:2610.37648](https://arxiv.org/abs/2610.37648)
- **EE-MCP** — Self-evolving MCP-GUI agents via automated environment generation and experience learning / 2026-04 / [arXiv:2604.09815](https://arxiv.org/abs/2604.09815) / ✅ New, confirmed [arXiv:2604.09815](https://arxiv.org/abs/2604.09815)
- **MCP-Flow** — Automated web-agent-driven pipeline for large-scale MCP server discovery, data synthesis and training; **ACL 2026 Main** / 2025-10 / [arXiv:2510.24284](https://arxiv.org/abs/2510.24284) / ✅ New, confi [arXiv:2510.24284](https://arxiv.org/abs/2510.24284)
- **ToolSandbox (Apple)** — Stateful multi-tool sandbox with assertion-based verification / — / [GitHub](https://github.com/apple/ToolSandbox) / ✅ New, confirmed [GitHub](https://github.com/apple/ToolSandbox)
- **ToolSpace** — Tool-centric MCP environment synthesis that mines data/state/retry dependencies from real MCP call traces before deriving interfaces and workflows. / 2026-11 / [arXiv:2611.05036](https://arxiv.org/abs [arXiv:2611.05036](https://arxiv.org/abs/2611.05036)
- **MCP-Atlas** — Large-scale tool-use benchmark against production MCP servers; cross-server orchestration plus structured claim-level scoring / 2026-01 / [arXiv:2602.00933](https://arxiv.org/abs/2602.00933) / ✅ New,  [arXiv:2602.00933](https://arxiv.org/abs/2602.00933)
- **MCPEvol-Bench** — Benchmarks agent performance across dynamic evolutions of MCP servers / 2026-07 / [arXiv:2607.14642](https://arxiv.org/abs/2607.14642) / ✅ New, confirmed [arXiv:2607.14642](https://arxiv.org/abs/2607.14642)

## 调用提示

```
get_method(method_id="toolgraph_mcp")
plan_run(method_id="toolgraph_mcp", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
