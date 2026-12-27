# Envdream-cli

把 [awesome-environment](https://github.com/scalingx666-ai/awesome-environment) 里的环境合成方法抽象成 **14 个方法族 × 14 个方法 skill × 14 个方法绑定 MCP（+ 1 个路由 skill + 1 个 router MCP）+ 20 个生命科学/医学 RL Env（Harbor 格式，全部实测通过）** 的最小 CLI 数据合成栈。

- **目录**：awesome-environment（MIT，commit `f36e845`）解析出 755 行、690 个唯一作品、594 篇 arXiv、131 个 GitHub 仓库，逐行映射到 14 个方法族。
- **15 个 skill**：`envdream` 只做路由；`envdream-<method>` ×14 每个只讲一种方法（约 120–135 行：何时用、绑定 MCP、产物契约、0–8 步流程、状态/工具设计、硬规则、checks 必查项、常见坑、参考示例、质量清单）+ `references/worked-example.md`。
- **MCP**：router 模式 23 个工具；方法绑定模式 21 个工具 = 知识 4 + 绑定 plan_run + 校验 7（含 export_harbor）+ **检查者 1（quality_review）** + **知识库 4** + **算子/RSI 4（ops_list / pipeline_run / rsi_status / rsi_step）**。
- **20 个生命科学/医学 RL Env**：全部放在 `examples/ls01…ls20/`，每个都有 env.py / env.json / scenario.json / solution.json / checks.py / seed.json / METHOD.md 和 **Harbor 任务包** `examples/<task>/harbor/<env_id>/`；20/20 通过五道闸门 + Harbor 回放（初始 0.0000 → 参考解 1.0000）。
- **不绑定单一 Agent**：纯 stdio MCP（JSON-RPC 2.0）+ 纯文本 skill，任何 MCP-capable / ACP Agent 都能用（见 `docs/AGENT_COMPAT.md`）。

## 20 个生命科学 RL Env（Harbor 格式）

| task | 方法族 | 场景 | 工具 | checks | Harbor 回放 |
|---|---|---|---:|---:|---|
| ls01-cell-qc | domain_vertical | 单细胞 RNA-seq 质控（过滤细胞/基因） | 4 | 5 | 0.0000 → 1.0000 |
| ls02-cell-annotation | domain_vertical | marker 打分注释细胞类型 | 4 | 4 | 0.0000 → 1.0000 |
| ls03-perturbation-de | domain_vertical | 药物扰动差异表达筛选 | 4 | 5 | 0.0000 → 1.0000 |
| ls04-cell-cycle | domain_vertical | 细胞周期 S/G2M 分期与比例 | 4 | 4 | 0.0000 → 1.0000 |
| ls05-variant-filter | verifier_synth | 变异判读验证器补检查项 + hack 反证 | 4 | 5 | 0.0000 → 1.0000 |
| ls06-fastq-qc | experience_traj | 测序质控流水线（fastqc→…→multiqc） | 3 | 5 | 0.0000 → 1.0000 |
| ls07-panel-difficulty | difficulty_adapt | 基因面板难度校准（通过率入带） | 3 | 5 | 0.0000 → 1.0000 |
| ls08-microscope-control | world_model | 显微成像对焦与温控动力学 | 2 | 4 | 0.0000 → 1.0000 |
| ls09-assay-toolchain | toolgraph_mcp | 实验工具解锁（登记→提取→建库→QC） | 3 | 5 | 0.0000 → 1.0000 |
| ls10-trial-randomization | procedural | 临床队列随机化（LCG + 均衡分臂） | 3 | 4 | 0.0000 → 1.0000 |
| ls11-dose-selfplay | selfplay | 剂量反应建模自博弈（能力边界） | 4 | 5 | 0.0000 → 1.0000 |
| ls12-lab-critical-triage | domain_vertical | 检验科危急值分诊 + 上报 + 审计 | 3 | 5 | 0.0000 → 1.0000 |
| ls13-trial-eligibility | spec2stateful | 临床试验入排筛选（screen + enroll） | 3 | 5 | 0.0000 → 1.0000 |
| ls14-med-interaction | spec2stateful | 处方药物相互作用审核 | 3 | 5 | 0.0000 → 1.0000 |
| ls15-docking-rank | domain_vertical | 分子对接候选筛选（三阈值 + finalize） | 4 | 5 | 0.0000 → 1.0000 |
| ls16-protein-domain | domain_vertical | 蛋白结构域注释（打分 argmax） | 4 | 4 | 0.0000 → 1.0000 |
| ls17-icu-vitals | world_model | ICU 生命体征控制（升压药/补液） | 2 | 5 | 0.0000 → 1.0000 |
| ls18-flow-gating | experience_traj | 流式细胞术门控序列 + 门控回执 | 3 | 5 | 0.0000 → 1.0000 |
| ls19-bioimage-seg | domain_vertical | 显微图像筛选（面积/圆度/强度） | 4 | 5 | 0.0000 → 1.0000 |
| ls20-cohort-qc | domain_vertical | 临床队列表格清洗（校验+修复+锁定） | 4 | 5 | 0.0000 → 1.0000 |

验证报告：[reports/life-science-20.md](reports/life-science-20.md)；机器可读：[reports/harbor_verification.json](reports/harbor_verification.json)；数据集：`datasets/life-science-20.jsonl`（20 条）。

## 方法族 × skill × MCP

| method_id | 方法 | 目录条目 | skill | MCP（21 工具） |
|---|---|---:|---|---|
| spec2stateful | 规格→有状态工具环境 | 97 | envdream-spec2stateful | envdream-spec2stateful |
| repo2rlenv | 代码库→可执行 RL 环境 | 119 | envdream-repo2rlenv | envdream-repo2rlenv |
| web2replica | 网站/应用→可验证副本 | 84 | envdream-web2replica | envdream-web2replica |
| cua_sandbox | 桌面/OS 沙箱环境 | 73 | envdream-cua_sandbox | envdream-cua_sandbox |
| terminal_evolution | 任务递归演化/加难 | 33 | envdream-terminal_evolution | envdream-terminal_evolution |
| world_model | 世界模型/模拟环境 | 57 | envdream-world_model | envdream-world_model |
| toolgraph_mcp | 工具依赖图 / MCP 生态 | 25 | envdream-toolgraph_mcp | envdream-toolgraph_mcp |
| procedural | 程序化/规则生成环境 | 11 | envdream-procedural | envdream-procedural |
| selfplay | 设计师↔求解者自博弈 | 36 | envdream-selfplay | envdream-selfplay |
| difficulty_adapt | 难度自适应/能力边界 | 35 | envdream-difficulty_adapt | envdream-difficulty_adapt |
| verifier_synth | 验证器合成与防作弊 | 57 | envdream-verifier_synth | envdream-verifier_synth |
| experience_traj | 经验/交互轨迹合成 | 80 | envdream-experience_traj | envdream-experience_traj |
| domain_vertical | 垂直行业/企业办公 | 35 | envdream-domain_vertical | envdream-domain_vertical |
| embodied_multiagent | 具身与多智能体模拟 | 37 | envdream-embodied_multiagent | envdream-embodied_multiagent |

router skill（`envdream`）只做分流，不含方法细节：
```bash
python3 mcp_client.py --root . call route_intent '{"intent":"用我们这套 CLI 合成 20 个生命科学领域的 RL Env，harbor 格式"}'
# -> domain=life_science, primary=domain_vertical, n_tasks=20, output_format=harbor；按 task 的 method_id 切到对应 skill
python3 mcp_client.py --root . call plan_batch '{"intent":"...","run_dir":"runs/life-science-20","batch_id":"life-science-20"}'
```

## 架构

```
任一 Agent（mcode / Claude Code / Codex / Gemini / Cursor / ACP Agent …）
   ├─ skill：skills/envdream/SKILL.md（路由）→ skills/envdream-<method>/SKILL.md（方法流程）
   └─ MCP：.mcp.json（server 名 envdream-<method>，--method 绑定）
        get_method_recipe / get_knowledge / get_example / list_catalog_entries   ← 方法知识
        plan_run                                                                  ← 建 run
        validate_env / call_tool / validate_scenario / gate_report                ← 五道闸门
        export_record / export_harbor / get_status                                ← 导出 JSONL 或 Harbor 包
        └─ runner.py（子进程隔离）真实执行 env.py / checks.py
```

### 五道闸门（gate_report）

`artifacts`（6 文件齐全）→ `env_interface`（Env 接口可导入、≥2 工具）→ `scenario_replay`（solution 回放、初始不全真、终态全真）→ `falsifiable`（每个真前缀至少 1 条 check 为假）→ `provenance`（method_id 命中目录 + 真实来源 URL）。任一失败则 `export_record` / `export_harbor` 拒绝落盘。

### Harbor 任务包（每个示例一份）

```
examples/ls20-cohort-qc/harbor/ls20_cohort_qc/
├── instruction.md              # 目标 + envctl 用法 + 工具清单（不含 checks 细节）
├── task.toml                   # schema_version = "1.4"（与 FVCB 同构）
├── environment/{Dockerfile, env.py, envctl.py, initial_state.json}
└── tests/{test.sh, verify/run.py, checks.py}
```

容器内 Agent 用 `python3 /app/envctl.py call <tool> '<json>'` 操作环境（状态写 `/app/state.json`）；`tests/test.sh` 在 Agent 之后跑 `check_*`，全过才 `reward=1.0`。参考解不放进 Harbor 包，只留 run 目录，供 `tools/verify_examples.py` 本地无 Docker 回放。

## 快速开始

```bash
python3 tools/verify_examples.py                 # 20 个生命科学示例：闸门 → JSONL → Harbor → 回放（不需要模型）
python3 tools/review_examples.py                 # 检查者：五维质量评分 + flags → reports/quality_audit.md
python3 tools/data_pipeline.py                   # 算子 pipeline：过滤/映射/去重/选择 → reports/data_pipeline.md
python3 tools/rsi_loop.py --rounds 1             # RSI：归纳约束 + 自动追加算子 + round 报告
python3 mcp_client.py --root . --method domain_vertical --run examples/ls01-cell-qc call get_knowledge '{}'
python3 tools/agent_setup.py --target mcode --run examples/ls01-cell-qc    # 写 .mcp.json（其他 target: claude/codex/gemini/cursor/generic）
```

接 MiniMax Code CLI（登录后）：
```bash
mcode mcp approve envdream-domain_vertical --project examples/ls01-cell-qc --yes
mcode exec --cwd examples/ls01-cell-qc --output-format json --prompt-mode coding --permission full \
  "按 envdream-domain_vertical skill 复核/演进这个环境：validate_env → validate_scenario → gate_report → export_record → export_harbor，最后一句话总结。"
```
其他 Agent（Claude Code / Codex / Gemini / Cursor / ACP Agent）接入见 [docs/AGENT_COMPAT.md](docs/AGENT_COMPAT.md)。

## 三层：检查者 · 算子库 · RSI 闭环（skill/MCP 之外的两层）

只靠 agent 写 + 五道闸门不够：审计 20 个手写环境 **均分 58.8，0 条过质量线**（realism 0.4/25、20/20 无 data_source、19/20 checks 硬编码实体 id）。所以加了：

**① 检查者（envdream-checker，与生成者分离）**：MCP `quality_review` 做五维评分（数据真实性 25 / 交互深度 20 / 验证器强度 25 / 防作弊鲁棒 15 / 可证伪与最小性 15）+ 对抗探针（空 state 全 False、删步冗余、终态篡改灵敏度、AST 查 checks 硬编码实体 id）+ 判定 pass / needs_revision / reject，写 `<run>/review.json`。审计报告 `reports/quality_audit.md`。

**② 算子层（DataJuicer 风格，mcp_server/ops.py，18 个算子）**：OP / Filter / Mapper / Deduplicator / Selector / Pipeline 抽象 + 注册表 + 配置化 pipeline（`pipelines/env-quality.json`）+ 逐算子统计（total/kept/removed/time）。当前 20 条记录过 `filter_has_data_source` 后 **0 条保留**。MCP：ops_list / pipeline_run；CLI：python3 tools/data_pipeline.py。

**③ RSI 闭环（mcp_server/rsi.py）**：`rsi_step` 一轮 = 审计 → 从 flags 归纳**生成约束** → 自动给 pipeline 追加覆盖该 flag 的**新算子** → 写 `rsi/state.json` / `catalog/rsi_constraints.json`（下一轮 plan_run/plan_batch 注入 seed 的 rsi_constraints）/ `reports/rsi_round-NN.md`。第 1 轮：均分 58.8，学到 4 条约束、自动追加 2 个算子。MCP：rsi_step / rsi_status；CLI：python3 tools/rsi_loop.py。

详见 [docs/OPS_AND_RSI.md](docs/OPS_AND_RSI.md)（含 DataJuicer 借鉴点对照与诚实边界：RSI 是 harness 级，不是权重进化）。

## 知识库（zvec 向量 + BM25 混合检索，经 MCP 调用）

内置一个**持久化知识库**：目录条目、路由结果、seed、过闸记录、Harbor 包、报告与手工笔记都会自动入库（`kb/documents.jsonl`）；任何 Agent 通过 MCP 的 `kb_search` 召回。

- 后端：[alibaba/zvec](https://github.com/alibaba/zvec)（`pip install zvec`，可选；装不上自动降级 stdlib 词法+哈希向量检索）
- 检索：**FTS（jieba 中文分词 BM25）+ 向量（256 维哈希 embedding，HNSW 余弦）双路，RRF 融合**；返回 `matched_by = fts | vec | fts+vec`
- 持久化与索引分离：源真相是 `kb/documents.jsonl`；zvec collection 在本地临时目录（`ENVDREAM_KB_INDEX_DIR`，默认 `/tmp/envdream_kb_index`），JSONL 变化时自动按签名重建（本沙箱 NAS 挂载上 zvec 向量索引会 Create file error，本地临时目录则正常）
- 自动入库：route_intent → route；plan_run/plan_batch → seed；search_catalog → catalog；export_record → record；export_harbor → harbor；`tools/kb_bootstrap.py` 一次性灌入仓库语料（实测 **846 条**）

```bash
python3 tools/kb_bootstrap.py --reset   # 从仓库语料重建知识库（catalog 755 + method 14 + knowledge 14 + example 20 + harbor 20 + record 20 + report/doc 3）
python3 mcp_client.py --root . call kb_stats '{}'
python3 mcp_client.py --root . call kb_search '{"query":"单细胞 线粒体 过滤","topk":3}'
python3 mcp_client.py --root . --method domain_vertical --run examples/ls01-cell-qc call kb_search '{"query":"Harbor 任务包结构"}'
```

详见 [docs/KNOWLEDGE_BASE.md](docs/KNOWLEDGE_BASE.md)（含自动入库点、降级策略、局限：向量是本地哈希特征非语义模型）。

## 目录结构

```
envdream-cli/
├── catalog/{entries.jsonl, repos.jsonl, methods.json, method_knowledge.json, domain_seeds.json, coverage.json}
├── mcp_server/{server.py, core.py, runner.py, routing.py, harbor.py, kb.py, review.py, ops.py, rsi.py}
├── kb/documents.jsonl + kb/shards/*.jsonl  持久化知识库（846 条：catalog/method/example/harbor/record/report…；仓库以 4 个分片提交）
├── mcp_client.py                         stdlib MCP 客户端（--root / --method / --run）
├── skills/envdream/SKILL.md              路由 skill
├── skills/envdream-checker/SKILL.md      检查者 skill（quality_review 五维评分）
├── skills/envdream-rsi/SKILL.md          RSI skill（约束归纳 + 算子演化）
├── pipelines/env-quality.json            算子 pipeline 配置
├── rsi/state.json                        RSI 轮次历史（约束 / 学到的算子）
├── skills/envdream-<method>/SKILL.md     14 个方法 skill（每个带 references/worked-example.md）
├── mcp_configs/envdream-<method>.mcp.json  14 份方法绑定配置模板
├── examples/ls01…ls20/                   20 个生命科学 RL Env（含 seed/METHOD/harbor 包）
├── datasets/life-science-20.jsonl        20 条已过闸门记录
├── reports/{life-science-20.md, harbor_verification.json, quality_audit.md, data_pipeline.md, rsi_round-01.md, per-method-skills.md, cli_check.md}
├── tools/{build_catalog.py, gen_method_skills.py, skill_knowledge.py, fill_env_meta.py, verify_examples.py, agent_setup.py, bootstrap_mcp.py, kb_bootstrap.py, kb_shard.py, review_examples.py, data_pipeline.py, rsi_loop.py}
├── docs/{AGENT_COMPAT.md, KNOWLEDGE_BASE.md, XIAOHONGSHU_ENVDREAM_CLI.md, poster.html} + 海报 PNG/JPG
└── README.md / LICENSE / .mcp.json.example / batch.sh
```

## 记录 schema（datasets/life-science-20.jsonl）

```json
{"record_id":"ls01-cell-qc","seed_id":"ls01-cell-qc","method_id":"domain_vertical","method_name":"...",
 "created_at":"<UTC ISO>","source":"envdream-cli",
 "env_meta":{"env_id":"ls01_cell_qc","class_name":"Env","tools":[...],"state_keys":[...],"provenance":[...]},
 "provenance":[{"name":"awesome-environment (...)" ,"url":"..."},{"name":"EnvScaler","url":"https://arxiv.org/abs/2601.05808"}],
 "scenario":{"task":"...","initial_state":{...}}, "solution":[{"tool":"...","args":{...}}],
 "env_code":"<env.py>", "checks_code":"<checks.py>",
 "validation":{"ok":true,"checklist":[...],"solution_steps":N,"initial_all_passed":false,"errors":[]},
 "gates":[...], "falsifiability":{"ok":true,"prefixes":[...]}}
```

## 已知局限

- 抽象是“族级”：755 行目录不逐篇配代码；每个方法 1 个参考实现（`examples/ls*/` 覆盖 9 个方法族，其余 5 族的方法 skill 保留早期历史示例快照 `references/worked-example.md`）。
- 分类是关键词 + 章节投票的启发式（`catalog/entries.jsonl` 可审计）；20 个环境是针对 `domain_seeds.json` 任务种子手写的真实实现，非模型 rollout 生成（模型链路在 `reports/ark_live_run.md` 单独实测过）。
- 示例规模是最小可信实例（单文件 stdlib、2–4 工具、4–5 checks），不等于论文中的完整环境。
- Harbor 包用无 Docker 回放验证（初始 0、参考解 1），未在真集群构建镜像。
- 生成的 env.py / checks.py 以当前用户权限在子进程执行，勿对不可信 run 目录 validate。

## 数据来源与许可

- 方法目录来自 [scalingx666-ai/awesome-environment](https://github.com/scalingx666-ai/awesome-environment)（MIT，commit `f36e845`）；Envdream-cli 代码与文档同为 MIT。

