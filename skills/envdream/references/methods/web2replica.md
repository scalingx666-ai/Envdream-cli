# 网站/应用→可验证副本环境（web2replica）

> 把真实网站或应用规格重建/克隆成可离线执行、内部状态可控且可验证的 web/GUI 环境。

**何时用**：web agent、GUI agent 训练；可以拿到站点结构或用规格生成站点。

**调研对应章节**：4. Web / GUI Environment Synthesis、2. Environment Synthesis

**目录库条目数**：84 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 把站点/应用写成路由、字段、业务规则三张表（统一规格） → 产物 'seed.json'
- **S2** — Env 实现页面路由、表单提交、会话状态；非法提交返回错误 → 产物 'env.py'
- **S3** — 任务 = 一段跨页面流程（搜→加购→用券→下单） → 产物 'scenario.json'
- **S4** — 参考解 = 工具调用轨迹；checks 校验终态业务对象（订单金额/购物车） → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

终态数据库/业务对象正确且页面状态一致；非法路径被拒绝；关键页面文本不变量保持。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/web2replica
- 环境 id：bookharbor_web；工具：browse, submit, view_cart
- checks：check_order_created, check_money_correct, check_stock_decremented, check_cart_cleared, check_order_paid

## 代表工作（来自 awesome-environment）

- **InfiniteWeb** — Scalable automatic synthesis of Web environments; unified specification + test-driven development, aimed at GUI Agent training / 2026-01, PKU/NJU/MSR Asia / [arXiv:2601.04126](https://arxiv.org/abs/26 [arXiv:2601.04126](https://arxiv.org/abs/2601.04126)
- **VeriEnv (Safe and Scalable Web Agent Learning via Recreated Websites)** — Automatically clones real websites into fully executable, verifiable synthetic environments with controlled internal access via a Python SDK / 2026-03 / [arXiv:2603.10505](https://arxiv.org/abs/2603.1 [arXiv:2603.10505](https://arxiv.org/abs/2603.10505)
- **WebUniverse** — Constructs verifiable tasks with verified development trajectories for agentic web development from open-source repositories and real web pages / 2026-10 / [arXiv:2610.33149](https://arxiv.org/abs/261 [arXiv:2610.33149](https://arxiv.org/abs/2610.33149)
- **WebHarbor** — 153 executable, dockerized website environments faithfully reconstructing visual interfaces, content and functional workflows of real sites / 2026-11 / [arXiv:2611.03634](https://arxiv.org/abs/2611.03 [arXiv:2611.03634](https://arxiv.org/abs/2611.03634)
- **RecreationWorld** — Five-platform recreation benchmark: given a running reference, the hybrid CUA must discover behaviour, implement it, and visually verify, interleaving GUI exploration and CLI coding with verifiable le [arXiv:2609.22000](https://arxiv.org/abs/2609.22000)
- **WebArena-Infinity** — Multi-agent pipeline (coding + browser-use agents) generates verifiable Web environments from static artifacts; 10 environments / 1,260 tasks / 2,070 trajectories / 2026 / [GitHub](https://github.com/ [GitHub](https://github.com/web-arena-x/webarena-infinity)
- **Weblica** — A reproducible, extensible interactive Web environment framework; aimed at visual Web Agent training / 2026-05 / [arXiv:2605.06761](https://arxiv.org/abs/2605.06761) / ✅ Confirmed [arXiv:2605.06761](https://arxiv.org/abs/2605.06761)
- **GUI-Genesis** — Reconstructs lightweight Web environments from real applications; verifiable rewards, GUI Agent post-training / 2026 / [arXiv:2602.14093](https://arxiv.org/abs/2602.14093) / ✅ Confirmed [arXiv:2602.14093](https://arxiv.org/abs/2602.14093)
- **WebFactory** — Fully automated closed-loop RL pipeline that compresses LLM latent knowledge into grounded web agents using reproducible synthetic sites instead of live-web or hand-crafted environments. / 2026-03 / [ [arXiv:2603.05044](https://arxiv.org/abs/2603.05044)
- **OS-Genesis** — Reverse task synthesis: explore first, then construct tasks, producing GUI Agent trajectories / 2024-12, **ACL 2025** / [arXiv:2412.19723](https://arxiv.org/abs/2412.19723) / ✅ Confirmed [arXiv:2412.19723](https://arxiv.org/abs/2412.19723)

## 调用提示

```
get_method(method_id="web2replica")
plan_run(method_id="web2replica", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
