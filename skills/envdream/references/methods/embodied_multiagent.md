# 具身与多智能体/社会模拟环境（embodied_multiagent）

> 在网格/连续空间或多智能体社会里定义实体、动作、物理与社会规则，任务要求多主体协同达成目标。

**何时用**：机器人、具身、多智能体协作与社会行为模拟。

**调研对应章节**：14. Embodied / Robotic Environment Synthesis、15. Multi-Agent / Social Simulation Environments

**目录库条目数**：37 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 定义网格/坐标、实体、动作集与协同规则 → 产物 'seed.json'
- **S2** — Env 实现移动/交互工具，越界与撞墙抛错，维护多智能体状态 → 产物 'env.py'
- **S3** — 任务 = 两主体协作把物品搬到目标点并各回到站点 → 产物 'scenario.json'
- **S4** — checks 校验物品位置、主体位置、碰撞与步数预算 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

所有主体终态满足目标；无碰撞/越界；步数预算内；物品守恒（防作弊）。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/embodied_multiagent
- 环境 id：warehouse_two_robots；工具：drop, look, move, pick
- checks：check_box_delivered, check_robots_at_chargers, check_pick_then_drop, check_step_budget, check_world_intact

## 代表工作（来自 awesome-environment）

- **ProcTHOR** — Procedurally generates 10,000+ interactive 3D rooms, showing scaling and generalization benefits over hand-authored scenes. / 2022-06 / [arXiv:2206.06994](https://arxiv.org/abs/2206.06994) / ✅ New, co [arXiv:2206.06994](https://arxiv.org/abs/2206.06994)
- **Habitat 3.0** — Co-habitat simulator for humans, avatars and robots enabling heterogeneous multi-agent collaboration and social navigation. / 2023-10 / [arXiv:2310.13724](https://arxiv.org/abs/2310.13724) / ✅ New, co [arXiv:2310.13724](https://arxiv.org/abs/2310.13724)
- **BEHAVIOR-1K** — Human-centered embodied benchmark with 1,000 everyday activities across 50 scenes. / 2024-03 / [arXiv:2403.09227](https://arxiv.org/abs/2403.09227) / ✅ New, confirmed [arXiv:2403.09227](https://arxiv.org/abs/2403.09227)
- **MineDojo** — Open-ended embodied suite built on internet-scale knowledge: 3,000+ tasks, 7,000+ videos and wiki pages, with MineCLIP rewards. / 2022-06 / [arXiv:2206.08853](https://arxiv.org/abs/2206.08853) / ✅ New [arXiv:2206.08853](https://arxiv.org/abs/2206.08853)
- **Generative Agents** — Smallville social simulation where 25 memory-stream agents live, socialize and coordinate, founding generative social simulation. / 2023-04 / [arXiv:2304.03442](https://arxiv.org/abs/2304.03442) / ✅ N [arXiv:2304.03442](https://arxiv.org/abs/2304.03442)
- **CAMEL** — Role-playing multi-agent collaboration generating cooperative dialogues, used for agent-society study and synthetic conversation data. / 2023-03 / [arXiv:2303.17760](https://arxiv.org/abs/2303.17760)  [arXiv:2303.17760](https://arxiv.org/abs/2303.17760)
- **AgentVerse** — Multi-agent collaboration framework with dynamic recruitment, joint decision-making and emergent behaviour analysis. / 2023-08 / [arXiv:2308.10848](https://arxiv.org/abs/2308.10848) / ✅ New, confirmed [arXiv:2308.10848](https://arxiv.org/abs/2308.10848)
- **MetaGPT** — Encodes standard operating procedures into a multi-agent software company, testing SOPs as multi-agent environment constraints. / 2023-08 / [arXiv:2308.00352](https://arxiv.org/abs/2308.00352) / ✅ New [arXiv:2308.00352](https://arxiv.org/abs/2308.00352)
- **CityPlanner / UrbanSandbox** — A sandbox agent for executable urban planning with a unified file-based environment / 2026-09 / [arXiv:2609.09578](https://arxiv.org/abs/2609.09578) / ✅ New, confirmed [arXiv:2609.09578](https://arxiv.org/abs/2609.09578)
- **Social World Model** — Unifies social interaction trajectories into structured, iterable signals so social intelligence accumulates rather than being statically evaluated. / 2026-06 / [arXiv:2606.21315](https://arxiv.org/ab [arXiv:2606.21315](https://arxiv.org/abs/2606.21315)

## 调用提示

```
get_method(method_id="embodied_multiagent")
plan_run(method_id="embodied_multiagent", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
