# 自动路由 + Harbor 批量产出记录（2026-12-27）

输入（一句话需求）：

> 我想合成生命科学领域的细胞层面的，四个环境题目，harbor 格式的

## 路由结果（route_intent，无人工指定方法）

| 项 | 值 |
|---|---|
| 识别领域 | `life_science_cell`（生命科学·细胞层面），命中关键词：生命科学、细胞 |
| 主方法族 | `domain_vertical`（垂直行业/企业办公环境） |
| 备选方法族 | `spec2stateful`、`verifier_synth`、`experience_traj` |
| 打分 | domain_vertical 8.1 · spec2stateful 1.6 · verifier_synth 1.0 · experience_traj 0.3 · repo2rlenv 0.3 · selfplay 0.3 |
| 目录证据 | 9 条 awesome-environment 条目（HeurekaBench、BixBench、MedAgentGym… 见 `catalog/domain_seeds.json` + `catalog/entries.jsonl`） |
| 输出格式 / 任务数 | 从原话解析出 `harbor` 与 `4` |
| 路由后的任务报价单 | `cell-qc-filtering`、`cell-type-annotation`、`perturbation-de`、`cell-cycle-phase` |

`plan_batch` 在 `runs/cell-envs-4/` 下生成 4 个 run 目录（`seed.json` + `METHOD.md` + `.mcp.json`）与 `batch.json`，导出目标 `datasets/cell-envs-4.jsonl`。

## 4 个细胞环境（全部过 5 道闸门）

| task_id | env_id | 工具 | check | 参考解步数 | 状态 |
|---|---|---|---|---|---|
| cell-qc-filtering | `cell_qc_filtering` | filter_cells / filter_genes / inspect_matrix / summary | 5 | 2 | PASS |
| cell-type-annotation | `cell_type_annotation` | annotate / list_clusters / marker_scores / unannotated | 4 | 5 | PASS |
| perturbation-de | `perturbation_de` | add_candidate / compute_de / finalize / list_genes | 5 | 7 | PASS |
| cell-cycle-phase | `cell_cycle_phase` | assign_phase / list_cells / proportions / score_phase | 4 | 6 | PASS |

每个环境都满足：初始状态 check 不全真、终态全真、所有真前缀至少一条 check 为假（falsifiable）、
env.json 带真实 provenance（awesome-environment 目录 + EnvScaler/Agent-World 等代表工作链接）。

## Harbor 包与本地验证（无 Docker 回放）

`export_harbor` 产出 `harbor/cell-envs-4/<env_id>/`（每个 9 个文件）：

- `instruction.md`（目标 + envctl 用法 + 工具清单；**不含** checks 细节）
- `task.toml`（`schema_version = "1.4"`，含 `[metadata]` / `[verifier]` / `[agent]` / `[environment]`）
- `environment/{Dockerfile, env.py, envctl.py, initial_state.json}`
- `tests/{test.sh, verify/run.py, checks.py}`（test.sh 与 FVCB 的 Harbor verifier 入口同构：`TESTS_DIR/APP_DIR/LOGS_DIR`）

`tools/verify_harbor.py` 本地回放结果（`reports/harbor_verification.json`）：

| task | 初始状态 reward | 通过 envctl 回放 solution 后 reward | checks |
|---|---|---|---|
| cell_qc_filtering | 0.0000 | 1.0000 | 5/5 |
| cell_type_annotation | 0.0000 | 1.0000 | 4/4 |
| perturbation_de | 0.0000 | 1.0000 | 5/5 |
| cell_cycle_phase | 0.0000 | 1.0000 | 4/4 |
| datacenter_plant（既有示例导出对照） | 0.0000 | 1.0000 | 5/5 |

> 说明：4 个细胞环境的 `env.py`/`checks.py` 是围绕路由给出的 seed 手写的真实实现（非 LLM 生成）；
> LLM（火山方舟 DeepSeek 1214）驱动合成的那条链路已在 `live/library-loan` 上实测通过（见 `reports/ark_live_run.md`），
> 本轮的增量验证点是「一句话 → 自动路由 → 批量 run → Harbor 产物 → 回放打 0/1」这条管线。
