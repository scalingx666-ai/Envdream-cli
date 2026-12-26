# 代码库→可执行 RL 环境（repo2rlenv）

> 以真实仓库/PR/commit/科学代码为唯一任务信号，抽环境镜像+任务+参考解+verifier，产出可执行 RL 环境或 Harbor 任务包。

**何时用**：有现成代码库、issue、测试、commit 历史；希望任务来自真实工程语义。

**调研对应章节**：2. Environment Synthesis、5. Terminal / Coding Environment Synthesis、10. Platforms / Infrastructure / Methodology

**目录库条目数**：119 条（catalog/entries.jsonl 中 primary family 为该方法的行）

## 合成步骤

- **S1** — 选定仓库/提交，抽出可复现的初始状态（文件树 + 依赖 + 测试命令） → 产物 'seed.json'
- **S2** — 把文件树建模为 state（读/写/测试工具），测试执行器保持确定性 → 产物 'env.py'
- **S3** — 任务 = 让既有测试转绿且不得改测试文件 → 产物 'scenario.json'
- **S4** — 参考解 = 最小修复补丁；checks 校验测试通过与测试文件未被篡改 → 产物 'solution.json, checks.py'
- **S5** — 过闸门导出（可选再打成 Harbor task 包） → 产物 'datasets/examples.jsonl'

## 必须落盘的产物

seed.json、env.py、env.json、scenario.json、solution.json、checks.py（METHOD.md 由 plan_run 生成）

## 验证规则

测试从红转绿；测试文件哈希不变（防作弊）；解决方案不依赖硬编码常量。

## 质量闸门（gate_report 全过才能 export_record）

artifacts → env_interface → scenario_replay → falsifiable → provenance

## 本仓已通过校验的示例

- 目录：examples/repo2rlenv
- 环境 id：repo_calcmini；工具：list_files, read_file, run_tests, write_file
- checks：check_tests_green, check_tests_untouched, check_verified_by_runner, check_run_recorded_in_history

## 代表工作（来自 awesome-environment）

- **Repo2RLEnv** — Converts GitHub repositories / PRs / commit history into executable RL environments; emits Harbor-format task packages (instruction + environment + reference solution + verifier); ships 6 native pipel [GitHub](https://github.com/huggingface/Repo2RLEnv) [Docs](https://huggingface.github.io/Repo2RLEnv/)
- **CodeMidas** — Agentic pipeline turning implemented functionality in existing codebases into executable RL environments, using source code as the only task-specific signal / 2026-09 / [arXiv:2609.22068](https://arxi [arXiv:2609.22068](https://arxiv.org/abs/2609.22068)
- **POSEIDON** — Automated pipeline extracting diverse, verifiable training environments from scientific code repositories; nearly 10× more environments than a prior approach at the same repository budget / 2026-10 /  [arXiv:2610.32448](https://arxiv.org/abs/2610.32448)
- **SWE-smith** — Generates SWE-gym from arbitrary Python repositories; 128 repos / 50K task instances; SWE-agent-LM-32B reaches 40.2% Pass@1 on SWE-bench Verified / **NeurIPS 2025 Spotlight** / [arXiv:2504.21798](http [arXiv:2504.21798](https://arxiv.org/abs/2504.21798)
- **R2E-Gym / AgentGym** — Procedural environment generation + hybrid verifiers; 8.7K+ executable SWE tasks; open-sources SWE-Agent weights / **COLM 2025** / [arXiv:2504.07164](https://arxiv.org/abs/2504.07164) / ✅ ID completed [arXiv:2504.07164](https://arxiv.org/abs/2504.07164)
- **Repo2Run** — Automated building of executable environments for code repositories at scale / 2025-02 / [arXiv:2502.13681](https://arxiv.org/abs/2502.13681) / ✅ New, confirmed [arXiv:2502.13681](https://arxiv.org/abs/2502.13681)
- **SWE-Factory** — Automated factory for issue-resolution training data and evaluation benchmarks; SWE-Builder + exit-code scoring + fail2pass / 2025-06, **FSE 2026** / [arXiv:2506.10954](https://arxiv.org/abs/2506.1095 [arXiv:2506.10954](https://arxiv.org/abs/2506.10954)
- **Graph-Guided Repository Environment Construction** — Derives execution requirements fragmented across repository artifacts through graph-guided construction / 2026-09 / [arXiv:2609.33429](https://arxiv.org/abs/2609.33429) / ✅ New, confirmed [arXiv:2609.33429](https://arxiv.org/abs/2609.33429)
- **ProgramGym** — Scalable training environments for long-horizon program reproduction agents that must discover requirements and decide the system design / 2026-10 / [arXiv:2610.13395](https://arxiv.org/abs/2610.13395 [arXiv:2610.13395](https://arxiv.org/abs/2610.13395)
- **FrogNano** — A 4B coding agent post-trained purely by RL on ~1,500 SWE environments with synthetic tasks calibrated to the learnability frontier of the current checkpoint / 2026-09 / [arXiv:2609.07925](https://arx [arXiv:2609.07925](https://arxiv.org/abs/2609.07925)

## 调用提示

```
get_method(method_id="repo2rlenv")
plan_run(method_id="repo2rlenv", seed_id="<id>", topic="<主题>")
validate_env() -> validate_scenario() -> gate_report() -> export_record(record_id='<seed_id>')
```
