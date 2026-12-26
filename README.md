# Envdream-cli

把 [awesome-environment](https://github.com/scalingx666-ai/awesome-environment) 里的环境合成方法抽象成 **14 个方法族 × 14 个方法 skill × 14 个方法绑定 MCP（+ 1 个路由 skill + 1 个 router MCP）+ 14 个已实测通过的可运行示例** 的最小 CLI 数据合成栈。

- **目录来源**：awesome-environment（MIT，commit `f36e845`）共解析 **755 行**、**690 个唯一作品**、**594 篇 arXiv**、**131 个 GitHub 仓库**，逐行映射到 14 个方法族（覆盖 100% 的行）。
- **MCP server**：0 外部依赖的 stdlib stdio JSON-RPC 2.0 服务，14 个工具（目录检索 / 方法配方 / 建 run / **自动路由** / **批量计划** / 校验 / 闸门 / 导出 / **Harbor 导出** / 覆盖率）。
- **skill（15 个）**：`skills/envdream/SKILL.md` 只做路由；`skills/envdream-<method>/SKILL.md`（×14）各讲一种方法（约 120–135 行：何时用、绑定 MCP、6 个产物契约、0–8 步流程、状态/工具设计、硬规则、checks 必查项、常见坑、参考示例、质量清单），并各自带 `references/worked-example.md`；已同步到工作区 `.skills/envdream*`。
- **真实示例**：`examples/` 下 14 个方法族各 1 个真环境（`env.py` 由 `runner.py` 子进程真实导入执行），合 **73 个 check、71 步参考解、71 个“真前缀必然失败”反证**，全部通过 5 道闸门并导出到 `datasets/examples.jsonl`（14 条）。

## 方法族（14 个）× 真实示例

| method_id | 方法 | 目录条目 | 工具 | check | 参考解步数 | 反证前缀 | 示例环境 |
|---|---|---:|---:|---:|---:|---:|---|
| `spec2stateful` | 规格→有状态工具环境 | 97 | 6 | 7 | 6 | 6 | 病房床位调度（出院/消毒/收治） |
| `repo2rlenv` | 代码库→可执行 RL 环境 | 119 | 4 | 4 | 2 | 2 | 小型仓库修 bug 让 3 个测试转绿 |
| `web2replica` | 网站/应用→可验证副本 | 84 | 3 | 5 | 5 | 5 | 迷你书店：搜→加购→优惠券→结账 |
| `cua_sandbox` | 桌面/OS 沙箱环境 | 73 | 4 | 5 | 5 | 5 | 编辑器保存文件 + 设置暗色开关 |
| `terminal_evolution` | 任务递归演化/加难 | 33 | 4 | 5 | 3 | 3 | CSV 解析任务 v1→v2，新 verifier 拒旧解 |
| `world_model` | 世界模型/模拟环境 | 57 | 2 | 5 | 3 | 3 | 机房制冷站确定性动力学控制 |
| `toolgraph_mcp` | 工具依赖图 / MCP 生态 | 25 | 3 | 6 | 7 | 7 | 依赖解锁 auth→query→aggregate→render |
| `procedural` | 程序化/规则生成环境 | 11 | 3 | 4 | 6 | 6 | LCG 种子生成 5 个子集和实例并验证 |
| `selfplay` | 设计师↔求解者自博弈 | 36 | 4 | 5 | 6 | 6 | 3 轮出题/作答定位能力边界 k=3 |
| `difficulty_adapt` | 难度自适应/能力边界 | 35 | 3 | 5 | 4 | 4 | logistic 通过率校准进 [0.3,0.7] |
| `verifier_synth` | 验证器合成与防作弊 | 57 | 4 | 6 | 4 | 4 | 3 个植入 hack 全拒、2 个合法全过 |
| `experience_traj` | 经验/交互轨迹合成 | 80 | 3 | 5 | 5 | 5 | 护照换发 4 步合法顺序流程 |
| `domain_vertical` | 垂直行业/企业办公 | 35 | 4 | 6 | 6 | 6 | 报销 SOP：审批/支付/拒绝 + 审计 |
| `embodied_multiagent` | 具身与多智能体模拟 | 37 | 4 | 5 | 9 | 9 | 双机器人搬箱 + 回充电位（步数预算） |

验证报告见 [`reports/verification.md`](reports/verification.md)（`reports/verification.json` 是机器可读版）。

## 架构

```
mcode exec --cwd <run_dir>              ← 循环层（MiniMax Code CLI）
   ├─ skill  .skills/envdream-<method>/SKILL.md   ← 该方法专属流程：设计状态 → 写 6 文件 → 校验 → 导出
   └─ MCP    <run_dir>/.mcp.json         ← server 名 envdream-<method>（方法绑定，12 工具）
        list_methods / get_method / search_catalog      ← 14 方法族 + 755 行目录
        plan_run(method_id, seed_id, topic)             ← 建 run：seed.json / METHOD.md / .mcp.json
        validate_env                                    ← 导入 Env：dict state + ≥2 公开工具
        call_tool(tool, args, state?)                   ← 逐步调试 / 负例探针
        validate_scenario                               ← solution 回放：初始不全真、终态全真
        gate_report                                     ← 五道闸门（见下）
        export_record / get_status / coverage_report    ← 过闸才写 datasets/*.jsonl
        └─ runner.py（子进程隔离）真实执行 env.py / checks.py，只回一行 JSON
```

### 五道闸门（`gate_report`）

| 闸门 | 要求 |
|---|---|
| `artifacts` | `env.py` `env.json` `scenario.json` `solution.json` `checks.py` 均存在且非空 |
| `env_interface` | `validate_env` 通过：导入 `Env`、state 可 JSON 序列化、≥2 个公开工具方法 |
| `scenario_replay` | `solution.json` 能回放执行完；初始状态 check 不全为 True；终态全为 True |
| `falsifiable` | 对所有**真前缀**（0 步…n-1 步）至少有一条 check 为 False —— 每一步都必须有进展 |
| `provenance` | `env.json.method_id` 命中 14 方法族；`provenance` 至少一条真实 URL（由 `tools/fill_env_meta.py` 从目录库回填） |

任一闸门失败，`export_record` 直接拒绝写盘（已实测：截断 `solution.json` 后 `scenario_replay` / `falsifiable` 变红，导出目录保持空）。

## 15 个 skill = 1 个路由 + 14 个方法（各自绑定一个 MCP）

**一个 skill 只讲一种方法**，不再由单个 skill 承载 14 种方法：

| skill | 配套 MCP | 工具数 | 说明 |
|---|---|---|---|
| `envdream` | `envdream`（router） | 14 | 只做路由：`route_intent` / `plan_batch` / `list_methods` / `get_method` / `search_catalog` + 校验流水线 7 个 |
| `envdream-<method>` ×14 | `envdream-<method>` | 12 | 知识 4 个（`get_method_recipe` / `get_knowledge` / `get_example` / `list_catalog_entries`）+ 绑定的 `plan_run` + 校验 7 个 |

```bash
# router MCP（14 个工具）
python3 mcp_client.py --root . list-tools
# 方法绑定 MCP（12 个工具，server 名 envdream-verifier_synth）
python3 mcp_client.py --root . --method verifier_synth list-tools
python3 mcp_client.py --root . --method verifier_synth --run examples/verifier_synth call get_knowledge '{}'
python3 mcp_client.py --root . --method verifier_synth --run examples/verifier_synth call get_example '{}'
```

- `plan_run`（方法绑定）默认建到 `runs/<method>/<seed_id>/`，并写 server 名 `envdream-<method>`、带 `--method` 的 `.mcp.json`；
- `mcp_configs/envdream-<method>.mcp.json` 是 14 份模板；`tools/bootstrap_mcp.py` 会按 `seed.json.method` 自动写绑定配置；
- 每个方法 skill 都带 `references/worked-example.md`（该族已通过五道闸门的示例全文），详见 `reports/per-method-skills.md`。

## 一句话需求 → 自动路由 → 批量环境 → Harbor 任务包

不需要手工挑方法族。把需求原话交给 `route_intent` / `plan_batch`，它会识别领域、给方法族打分、从原话解析数量和输出格式，并生成 run 目录；每个 run 过完五道闸门后，`export_harbor` 直接产出 Harbor 任务包。

```bash
python3 mcp_client.py --root . call route_intent '{"intent":"我想合成生命科学领域的细胞层面的，四个环境题目，harbor 格式的"}'
python3 mcp_client.py --root . call plan_batch '{"intent":"我想合成生命科学领域的细胞层面的，四个环境题目，harbor 格式的","run_dir":"runs/cell-envs-4","batch_id":"cell-envs-4","export":"datasets/cell-envs-4.jsonl"}'
# 对 runs/cell-envs-4/<task> 写 5 个文件 → gate_report → export_record → export_harbor
python3 mcp_client.py --root . --run runs/cell-envs-4/cell-qc-filtering call export_harbor '{"out_dir":"harbor/cell-envs-4"}'
python3 tools/verify_harbor.py harbor/cell-envs-4/manifest.json
```

实测（见 [`reports/cell-harbor-run.md`](reports/cell-harbor-run.md)）：该需求被路由到 `domain_vertical`（生命科学领域先验 + 关键词命中 + 9 条目录证据），`harbor`/4 个任务从原话解析，产出 4 个细胞层面环境：

| task | 工具 | check | 参考解步数 | Harbor 回放（初始→回放后） |
|---|---|---:|---:|---|
| cell-qc-filtering（单细胞 RNA-seq 质控） | 4 | 5 | 2 | 0.0000 → 1.0000 |
| cell-type-annotation（marker 注释细胞类型） | 4 | 4 | 5 | 0.0000 → 1.0000 |
| perturbation-de（药物扰动差异表达筛选） | 4 | 5 | 7 | 0.0000 → 1.0000 |
| cell-cycle-phase（细胞周期分期与比例） | 4 | 4 | 6 | 0.0000 → 1.0000 |

**Harbor 包结构**（与 FVCB 的 Harbor 布局一致，`schema_version = "1.4"`）：

```
harbor/cell-envs-4/cell_qc_filtering/
├── instruction.md              # 目标 + envctl 用法 + 工具清单（不含 checks 细节）
├── task.toml                   # [task]/[metadata]/[verifier]/[agent]/[environment]
├── environment/{Dockerfile, env.py, envctl.py, initial_state.json}
└── tests/{test.sh, verify/run.py, checks.py}
```

容器内 agent 用 `python3 /app/envctl.py call <tool> '<json>'` 操作环境（状态写 `/app/state.json`）；`tests/test.sh` 在 agent 之后对终态跑 `check_*`，全过才 `reward=1.0`。参考解不放进 Harbor 包，只留在 run 目录供 `tools/verify_harbor.py` 本地回放（无 Docker）。

## 快速开始（本地有登录态时）

```bash
# 0) 依赖：只需要 python3（stdlib）与 mcode CLI
cd envdream-cli
python3 mcp_client.py --root . call list_methods '{}'          # 看 14 个方法族
python3 mcp_client.py --root . call get_method '{"method_id":"world_model"}'
python3 mcp_client.py --root . call search_catalog '{"query":"EnvScaler"}'

# 1) 建一个自己的 run（会写 seed.json / METHOD.md / 本地绝对路径 .mcp.json）
python3 mcp_client.py --root . call plan_run \
  '{"method_id":"world_model","run":"runs/cooling-plant","seed_id":"cooling-plant","topic":"机房制冷控制"}'

# 2) 让 CLI 认这个 MCP server（或全局: python3 tools/bootstrap_mcp.py --all）
mcode mcp list    --project runs/cooling-plant
mcode mcp approve envdream --project runs/cooling-plant --yes

# 3) 用 CLI 跑合成循环
mcode exec --cwd runs/cooling-plant --output-format json --prompt-mode coding --permission smart \
  "使用 envdream skill 按 METHOD.md 合成 seed.json：写 env.py / env.json / scenario.json / solution.json / checks.py，
   用 envdream MCP 工具 validate_env → validate_scenario → gate_report 全过后 export_record，最后一句话总结。"

# 4) 复跑全部示例的验证（不需要模型，纯协议层）
python3 tools/verify_all.py
```

> `mcode` 是 `@minimax-ai/code`（npm，0.9.2 实测）。`--permission` 取值以你本机 `mcode exec --help` 为准。

### 在 MiniMax Code CLI 上的验证结果（沙箱实测，`reports/cli_check.md`）

- 已通过：`mcode mcp list --project examples/world_model` → `envdream: pending_approval · stdio · target: python3`；
  `mcode mcp approve envdream --project ... --yes` → `configured`。说明 `.mcp.json` schema 与服务名被真实 CLI 接受。
- 未通过：`mcode exec` 报 `Sign in to MiniMax to use Agent features. Run mcode login`。沙箱内无账号凭据 / API key，
  因此**模型驱动的那一圈（读 skill → 生成文件 → 调 MCP）没能在沙箱内实跑**；协议层由 `tools/verify_all.py` 的 stdlib 客户端跑通 14/14。

### 真实模型端到端运行（Volcengine Ark + DeepSeek 1214，`reports/ark_live_run.md`）

用 `custom_provider` 接入 Ark 后，`mcode exec` 已真实跑通完整循环（`status: succeeded`，7.75 分钟，input 11,550 / output 13,688 tokens）：

- 模型 `deepseek-v4-1-flash-1214-261214` 按 skill 写出 `env.py`(68 行)/`env.json`/`scenario.json`/`solution.json`/`checks.py`(62 行)；
- CLI 真实调用 `mcp__envdream__validate_env` → `validate_scenario` → `gate_report` → `export_record`；
- 环境 `library_loan_reservation`，4 个工具（borrow_book / list_books / reserve_book / return_book），4 个 check（含防作弊 `check_no_tampering`），5 步参考解、5 个反证前缀，五道闸门全 True；
- 记录见 `live/library-loan/` 与 `datasets/ark_live.jsonl`；独立复跑 `runner.py gates` 同样全 True。
- 注意：`--permission smart` 会拒绝读 run 目录外的源码（`PERMISSION_CONFIRMATION_UNAVAILABLE`），需用 `--permission full`；`--effort` 不被自定义 provider 支持；单步长生成可能耗时数分钟（CLI↔reasoning 模型的流式开销，直连 API 本身 2–6 秒）。

## 目录结构

```
envdream-cli/
├── catalog/
│   ├── entries.jsonl        755 行目录（section / title / summary / links / arxiv / github / families）
│   ├── repos.jsonl          131 个 GitHub 仓库及其出处条目
│   ├── methods.json         14 个方法族配方（stages / artifacts / gates / representative_works）
│   ├── domain_seeds.json    领域任务种子库（含 life_science_cell 四个细胞层面任务）
│   ├── method_knowledge.json 14 方法知识库（供 envdream-<method> MCP 的 get_knowledge 读取）
│   └── coverage.json        统计：行数、唯一作品、链接数、每族条目数
├── mcp_server/{server.py,core.py,runner.py,routing.py,harbor.py}
├── mcp_client.py            stdlib MCP 客户端（库 + CLI）
├── skills/envdream/            路由 skill（只做分流，不含方法细节）
├── skills/envdream-<method>/   14 个方法 skill：SKILL.md + references/worked-example.md
├── mcp_configs/envdream-<method>.mcp.json   14 份方法绑定 MCP 模板配置
├── examples/<method_id>/    seed.json env.py env.json scenario.json solution.json checks.py METHOD.md
├── runs/cell-envs-4/        自动路由批量：4 个细胞 run（+ batch.json）
├── live/library-loan/       真实 LLM（DeepSeek 1214）合成产物与 trace
├── harbor/cell-envs-4/      Harbor 任务包 ×4（+ manifest.json）；harbor/examples/ 为既有示例导出对照
├── datasets/{examples,cell-envs-4,ark_live}.jsonl
├── reports/{verification.md,verification.json,harbor_verification.json,cli_check.md,ark_live_run.md,cell-harbor-run.md}
├── tools/{build_catalog.py,fill_env_meta.py,gen_skill_cards.py,verify_all.py,verify_harbor.py,bootstrap_mcp.py}
├── seeds/example-world-model.json + batch.sh   多 seed 批量驱动模板
└── README.md / LICENSE / .mcp.json.example
```

## 导出记录 schema

每条记录（`datasets/examples.jsonl` 一行）：

```json
{"record_id":"world_model","seed_id":"world_model","method_id":"world_model","method_name":"世界模型/LLM 模拟环境",
 "created_at":"<UTC ISO>","source":"envdream-cli",
 "env_meta":{"env_id":"datacenter_plant","class_name":"Env","tools":["control","observe"],"state_keys":["..."],"provenance":["..."]},
 "provenance":[{"name":"awesome-environment (世界模型/LLM 模拟环境)","url":"https://github.com/scalingx666-ai/awesome-environment"},
               {"name":"Simia (Simulating Environments with Reasoning Models)","url":"https://arxiv.org/abs/..."}],
 "scenario":{"task":"...","initial_state":{"...":"..."}},
 "solution":[{"tool":"control","args":{"device":"valve","value":100}}],
 "env_code":"<env.py 全文>","checks_code":"<checks.py 全文>",
 "validation":{"ok":true,"checklist":[{"name":"check_temp_target","initial":false,"final":true}],
               "solution_steps":3,"initial_all_passed":false,"errors":[]},
 "gates":[{"name":"artifacts","ok":true},"..."],
 "falsifiability":{"ok":true,"prefixes":[{"prefix":0,"all_passed":false},"..."]}}
```

同 `record_id` 重复导出为覆盖（upsert），不会产生重复行。

## 方法抽象是怎么做的

1. **解析**（`tools/build_catalog.py`）：把 readme 的 19 个章节里所有表行解析成 `entries.jsonl`（标题、要点、链接、arXiv、GitHub、分类）。
2. **归族**（启发式，可复核）：每行按“关键词正则 × 命中数 + 章节加权 + 代表工作精确命中”打分，取最高分为 primary family，
   若次要族与最高分差 ≤1 且 ≥3 则并列（755 行里 21 行是多族）。每行的 `families` 都留在 `entries.jsonl`，可改规则后重跑。
3. **配方化**：每个族给出 5 步流程（S1…S5）、产物清单、验证规则、闸门、代表工作（自动回连到目录条目与 arXiv 链接）。
4. **可执行化**：所有族共用一个产物契约（`Env` 类 + state dict + 公开工具方法 + scenario/solution/checks），
   差异体现在工具语义、验证规则与闸门见证上 —— 这样 14 族都能被同一套 MCP 校验器与 `runner.py` 真跑。

### 局限

- **抽象是“族级”而非“逐篇”**：755 行不会各配一套代码；每族用 1 个真环境代表，代表工作列在 `methods.json` 与 14 张方法卡里。
- **分类是关键词启发式**，不是人工逐条标注；边界条目可能被归到相邻族（原始 `families` 字段可审计）。
- **示例规模小**：环境都是单文件、stdlib、几十行级别的“最小可信实例”，用于证明契约与闸门可跑，不等于论文里的完整环境（如 191 个 env / 约 7K scenario）。
- **只做单轮合成**：没有多轮反思重试循环（由 skill 的“最多重试 5 轮”在会话内完成）；`validate_scenario` 只回放一条参考解，不证明解的唯一性/最短性。
- **生成的 env.py / checks.py 以当前用户权限在子进程执行**：不要对来源不可信的 run 目录直接 validate。
- `examples/` 里的 `seed.json`、`METHOD.md` 由 `plan_run` 生成；`.mcp.json`（含本地绝对路径）不入库，用 `tools/bootstrap_mcp.py` 生成。

## 数据来源与许可

- 方法目录来自 [scalingx666-ai/awesome-environment](https://github.com/scalingx666-ai/awesome-environment)（MIT，commit `f36e845`，2026-12-23 更新）。
- 本项目代码与文档同样以 MIT 发布（见 `LICENSE`）；目录条目中的论文/仓库链接归各自作者所有。

## 相关

- [awesome-environment](https://github.com/scalingx666-ai/awesome-environment) — 方法来源目录（639 篇论文条目 + 121 个仓库，本次解析到 755 行 / 690 唯一作品 / 131 仓库）。
- [frontier-virtual-cell-posttraining](https://github.com/scalingx666-ai/frontier-virtual-cell-posttraining) — 同门 FVCB 基准走的是 **Harbor 任务**格式；Envdream-cli 走的是 **MCP + skill** 的合成路径。
