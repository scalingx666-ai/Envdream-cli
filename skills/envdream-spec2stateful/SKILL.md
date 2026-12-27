---
name: envdream-spec2stateful
description: >
  Envdream-cli 方法族 skill（规格→有状态工具环境：spec2stateful）。用 envdream-spec2stateful MCP（方法绑定）把 seed 合成成
  可验证的有状态环境并过五道闸门导出；只覆盖这一种合成方法，其它方法请用对应 skill。
---

# 规格→有状态工具环境（method=spec2stateful）

> 把一段业务规格/领域描述编译成确定性、可查询、可改状态、工具可调用的环境，再用任务+终态验证函数封口。

## 何时用 / 何时不用

- **用**：通用业务域/办公域/垂直行业，没有现成代码库或网站可依赖，需要从一段规格凭空造出有状态、可查询、可改状态、工具可调用的环境。
- **不用**：任务本质是修真实代码库（用 repo2rlenv）、网页流程（web2replica）、需要动力学演化（world_model）。
- 目录对应章节：2. Environment Synthesis、10. Platforms / Infrastructure / Methodology

## 绑定的 MCP：envdream-spec2stateful

每个方法有独立的 MCP server 实例（stdio，启动参数加 `--method spec2stateful`），server 名 `envdream-spec2stateful`。

**通用校验工具**（所有方法绑定 MCP 都有）：

| 工具 | 作用 |
|---|---|
| `validate_env()` | 导入 env.py 的 Env，检查可序列化 dict state 与 ≥2 个公开工具 |
| `call_tool(tool, args, state?)` | 在给定 state 上执行单个工具（调试 / 负例探针） |
| `validate_scenario()` | 回放 solution.json，要求初始不全真、终态全真 |
| `gate_report()` | 五道闸门：artifacts / env_interface / scenario_replay / falsifiable / provenance |
| `export_record(record_id?, seed_id?)` | 闸门全过才写入 JSONL 数据集 |
| `export_harbor(out_dir?)` | 闸门全过才产出 Harbor 任务包 |
| `plan_run(seed_id?, topic?)` | 以本方法建 run 目录（seed.json / METHOD.md / .mcp.json） |
| `get_status()` | run 目录文件与导出条数 |
| `kb_search(query, topk?, kind?)` | 知识库混合检索（zvec FTS + 向量，RRF）；自动入库：route_intent / plan_run / search_catalog / export_record / export_harbor |
| `kb_add(text, title?, kind?, source?, doc_id?)` | 往持久化知识库追加一条文档（kb/documents.jsonl） |
| `kb_stats()` / `kb_list(kind?, limit?)` | 知识库统计 / 最近文档 |

**本方法专属知识工具**：

| 工具 | 作用 |
|---|---|
| `get_method_recipe()` | 本方法配方：5 步流程、产物、验证规则、代表工作 |
| `get_knowledge()` | 本方法知识：状态设计、工具设计、硬规则、checks 必查项、常见坑 |
| `get_example()` | 已通过五道闸门的示例文件（env.py / scenario / solution / checks / env.json） |
| `list_catalog_entries(limit?)` | 本方法对应的 awesome-environment 目录条目 |

## 产物契约（6 个文件，都在 run 目录）

1. `env.py`：仅 stdlib；`class Env`；`__init__(self, state=None)`；`get_state(self)` 返回深拷贝；公开方法即工具（≥2 个，建议 3–6）；非法操作 `raise ValueError`。
2. `env.json`：`{"env_id","method_id":"spec2stateful","topic","description"}`；`method_id` 必须是 `spec2stateful`；需要 provenance（`tools/fill_env_meta.py` 可回填）。
3. `scenario.json`：`{"task": "...", "initial_state": {...}}`；initial_state 与默认状态不同，任务不是空操作。
4. `solution.json`：`[{"tool": "...", "args": {...}}, ...]`（1–20 步，只用公开工具，每步都要推进状态）。
5. `checks.py`：≥2 个 `check_*(state) -> bool`，只依赖 stdlib，独立复算，含至少 1 条防作弊检查。
6. `seed.json`（plan_run 生成）：method / topic / hint。

## 走完流程（按顺序，做一步验一步）

**Step 0 — 取配方与示例**：调用 `get_method_recipe()`、`get_knowledge()`、`get_example()`。先看示例的 env.py 与 checks.py，再开始写。

**Step 1 — 设计状态**（照下面「状态设计」）；确认每个字段都可 JSON 序列化、规则有确定答案。

**Step 2 — 写 env.py**：先只写 Env 类 + 工具方法，写完立刻调 `validate_env()`，要求 ok=true 且工具列表符合预期。

**Step 3 — 负例探针**：用 `call_tool` 对 2–3 个非法操作各试一次（未知 id / 越界 / 重复 / 前置不满足），确认都返回 ok=false 且报错信息具体。

**Step 4 — 写 env.json 与 scenario.json**：initial_state 必须与 Env 默认状态不同；task 写清目标与约束。

**Step 5 — 写 solution.json**：只放真正改变状态的步骤；每删一步，终态就该有 check 变假（保证 falsifiable）。

**Step 6 — 写 checks.py**（照下面「checks 必查项」）；至少 4 个 check，其中 1 个是防作弊。

**Step 7 — 校验**：调 `validate_scenario()`，要求 ok=true、initial_all_passed=false、终态全真；再调 `gate_report()`，要求 5 道闸门全 true。失败就改文件再验（最多 5 轮）。

**Step 8 — 导出**：调 `export_record(record_id="<id>", seed_id="<id>")`；需要 Harbor 包就再调 `export_harbor(out_dir="harbor/<batch>")`。

**Step 9 — 记一笔知识**：把本轮关键结论用 `kb_add(text="...", title="...", kind="note")` 写入知识库（持久化在 kb/documents.jsonl）；之后任意 Agent 可用 `kb_search(query=...)` 召回历史结论、示例、方法与目录。

## 状态设计（本方法）

- 顶层用 dict 分层：资源表（如 beds/patients 或 books/members）、待处理队列、审计/历史 log。
- 每个实体是一个小 dict，只放可序列化基础类型（str/int/float/bool/list/dict）。
- 初始状态要“有事可做”：至少一个实体处于冲突/待处理状态，不能是全空。

## 工具设计（本方法）

- 2 个查询工具（如 list_*/summary/inspect）只读 state 并返回 copy。
- 2-4 个变更工具（如 approve/reject/pay、filter/admit/return），每个 docstring 一行写清前置条件。
- 把业务规则放进工具：重复操作、未知 id、越界、状态不允许，一律 raise ValueError，并在消息里说清是哪条规则。

## 硬规则（必须体现在 env.py 代码里）

- 每个变更工具都必须先校验前置状态（pending/是否已处理/是否超上限），错误要带具体 id 与原因。
- 禁止在工具里用时间、随机数、文件、网络；同输入必须同输出。
- 禁止提供直接改 state 的工具（如 set_state）；只能通过业务动作改变状态。

## checks 必查项（本方法）

- 目标达成：所有待处理实体进入目标终态（如全部 paid/rejected，或全部 admitted）。
- 关键不变量：金额/数量/库存/计数可独立复算；状态互斥（不能既 paid 又 pending）。
- 防作弊：原始实体数量与字段未被删改（与期望常量比对），不能绕过工具直接伪造终态。
- 独立复算而不是轻信 env 里的 log 字段（但可校验 log 与状态一致）。

## 常见坑（本方法历史经历）

- checks 只断言“序列长度”或“log 里出现过某操作”，不校验终态 → 易被绕过；要直接比对终态字段。
- solution 里放无状态的查询调用（如 summary()）导致末几真前缀已全绿，falsifiable 闸门失败 → 每个 solution 步骤都要改变状态。
- 初始状态与 env 默认状态混为一谈，忘记 scenario.json 里必须给出 initial_state。
- 工具有副作用却返回深拷贝状态之外的东西；get_state 必须返回完整可序列化 dict。
- 忘记在 env.json 写 method_id 或 provenance，导致 provenance 闸门失败。

## 已通过的参考示例

- 目录：`examples/ls13-trial-eligibility`
- env_id：`ls13_trial_eligibility`；工具：`enroll`, `list_subjects`, `screen`
- checks（5 个）：`check_all_screened_correctly`, `check_enrolled_set`, `check_no_ineligible_enrolled`, `check_subjects_intact`, `check_audit_trail`
- solution 步数：7；完整文件见 `references/worked-example.md`

## 质量清单（交付前逐条打分）

- [ ] env.py 仅 stdlib、无时间/随机/网络/文件副作用，同输入同输出
- [ ] 每个工具 docstring 一行说明；非法输入 raise ValueError 且消息具体
- [ ] initial_state 与默认状态不同，任务非空操作、可被工具序列完成
- [ ] solution 每一步都有实质进展（真前缀至少 1 条 check 为假）
- [ ] checks ≥4 个：目标达成 + 关键不变量 + 独立复算 + 防作弊
- [ ] env.json 的 method_id=`spec2stateful` 且带 provenance
- [ ] validate_env / validate_scenario / gate_report 全绿后才 export_record
- [ ] 需要 Harbor 包时跑 export_harbor 且 `tools/verify_harbor.py` 回放 0 → 1

## MCP 调用速查

```bash
# 1) 建 run（自动写 .mcp.json：server 名 envdream-spec2stateful，参数带 --method spec2stateful）
python3 mcp_client.py --root . --method spec2stateful call plan_run '{"seed_id":"my-run","topic":"<主题>"}'
# 2) 以方法绑定 MCP 校验当前 run
python3 mcp_client.py --root . --method spec2stateful --run runs/spec2stateful/my-run call validate_env '{}'
python3 mcp_client.py --root . --method spec2stateful --run runs/spec2stateful/my-run call gate_report '{}'
```

