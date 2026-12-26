# 垂直行业/企业办公环境（domain_vertical）

> 在高保真行业系统（办公套件、报销审批、科学计算、医疗、安全运维）里搭任务，规则来自真实 SOP。

**何时用**：需要行业保真度与 SOP 约束；可接受用简化状态机代替真实系统。

**调研对应章节**：9. Enterprise / Office / Scientific & Professional Environments

**目录库条目数**：35 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 写 SOP 规则表（阈值、审批层级、禁则）与业务对象 → 产物 'seed.json'
- **S2** — Env 实现业务对象查询+变更工具，越权/违规操作抛错 → 产物 'env.py'
- **S3** — 任务 = 按规定处理一批业务单据直到全部结案 → 产物 'scenario.json'
- **S4** — checks 校验每张单据终态、总额、审计日志完整 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出 → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

终态与 SOP 一致；金额/数量可复算；审计日志含每步操作。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/domain_vertical
- 环境 id：expense_sop；工具：approve, list_expenses, pay, reject
- checks：check_statuses, check_reimbursed_total, check_reject_reasons, check_manager_approval, check_audit_complete, check_no_tampering

## 代表工作（来自 awesome-environment）

- **OfficeBench** — Office automation benchmark across multiple applications, requiring integration of many information sources and multi-step decisions / 2024-07 / [arXiv:2407.19056](https://arxiv.org/abs/2407.19056) /  [arXiv:2407.19056](https://arxiv.org/abs/2407.19056)
- **AppWorld** — A controllable world of apps and people: 457 APIs / 750 tasks with database-state checks; **ACL 2024** / 2024-07 / [arXiv:2407.18901](https://arxiv.org/abs/2407.18901) / ✅ New, confirmed [arXiv:2407.18901](https://arxiv.org/abs/2407.18901)
- **TheAgentCompany** — 175 consequential real-world tasks (messaging, code hosting, cloud storage, project management) with checkpoint-based evaluation / 2024-12 / [arXiv:2412.14161](https://arxiv.org/abs/2412.14161) / ✅ Ne [arXiv:2412.14161](https://arxiv.org/abs/2412.14161)
- **ScienceBoard** — Evaluating multimodal autonomous agents in realistic scientific workflows; **ICLR 2026** / 2025-05 / [arXiv:2505.19897](https://arxiv.org/abs/2505.19897) / ✅ New, confirmed [arXiv:2505.19897](https://arxiv.org/abs/2505.19897)
- **SciAgentGym** — Scalable interactive environment with 1,780 domain tools across four natural-science disciplines for multi-step scientific tool orchestration. / 2026-02 / [arXiv:2602.12984](https://arxiv.org/abs/2602 [arXiv:2602.12984](https://arxiv.org/abs/2602.12984)
- **Spreadsheet-RL** — Trains spreadsheet agents with RL on realistic Excel/Sheets tasks instead of specialized prompting. / 2026-05 / [arXiv:2605.22642](https://arxiv.org/abs/2605.22642) / ✅ New, confirmed [arXiv:2605.22642](https://arxiv.org/abs/2605.22642)
- **EnterpriseSynth** — Zero-execution framework turning OpenAPI specs into SFT and evaluation data, avoiding access, compliance and production-data risk. / 2026-10 / [arXiv:2610.22412](https://arxiv.org/abs/2610.22412) / ✅  [arXiv:2610.22412](https://arxiv.org/abs/2610.22412)
- **BixBench: a Comprehensive Benchmark for LLM-based Agents in Computational Biology** — Computational biology agent benchmark: 53 expert-built analysis capsules (hypothesis, data, notebook) expanded by LLM draft questions with multi-round expert review and deduplication into 296 items; e [arXiv:2503.00096](https://arxiv.org/abs/2503.00096)
- **MedAgentGym** — Scalable agentic training environment for code-centric biomedical data-science reasoning. / 2025-06 / [arXiv:2506.04405](https://arxiv.org/abs/2506.04405) / ✅ New, confirmed [arXiv:2506.04405](https://arxiv.org/abs/2506.04405)
- **CyberGym** — 1,507 real-world vulnerabilities across 188 software projects / 2025-06 / [arXiv:2506.02548](https://arxiv.org/abs/2506.02548) / ✅ New, confirmed [arXiv:2506.02548](https://arxiv.org/abs/2506.02548)

## 调用提示

```
get_method(method_id="domain_vertical")
plan_run(method_id="domain_vertical", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
