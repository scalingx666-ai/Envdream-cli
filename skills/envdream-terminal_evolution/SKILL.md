---
name: envdream-terminal_evolution
description: >
  Envdream-cli 方法族 skill（任务递归演化/加难：terminal_evolution）。用 envdream-terminal_evolution MCP（方法绑定）把 seed 合成成
  可验证的有状态环境并过五道闸门导出；只覆盖这一种合成方法，其它方法请用对应 skill。
---

# 任务递归演化/加难（method=terminal_evolution）

> 从已验证的可解种子任务出发，递归扩展参考解并同步加严 verifier 与指令，生成更难但可复核的任务。

## 何时用 / 何时不用

- **用**：已有可解种子任务，要递归加难并保持可验证：加需求、加测试、让旧解被拒、新解通过、版本号递增。
- **不用**：从零造新环境（用 spec2stateful / repo2rlenv）。
- 目录对应章节：5. Terminal / Coding Environment Synthesis、7. Task / Scenario Synthesis

## 绑定的 MCP：envdream-terminal_evolution

每个方法有独立的 MCP server 实例（stdio，启动参数加 `--method terminal_evolution`），server 名 `envdream-terminal_evolution`。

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
2. `env.json`：`{"env_id","method_id":"terminal_evolution","topic","description"}`；`method_id` 必须是 `terminal_evolution`；需要 provenance（`tools/fill_env_meta.py` 可回填）。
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

- state = {task:{version, requirements[], tests[]}, verifier:{test_ids[]}, submissions{name:{code,result}}, history[]}。
- 初始状态含 version=1、一个旧解 v1（只在旧测试上通过）。
- tests 每项形如 {id, input, expected}，可直接执行（如 CSV 解析）。

## 工具设计（本方法）

- get_task()：返回版本、需求、测试 id、verifier。
- add_requirement(req_id, text, test)：重复 req/test id 抛错；同时登记到 task 与 verifier。
- submit_solution(name, code)：对当前 verifier 全部测试跑代码并记录 passed/failed；同名再提交抛错。
- evolve()：要求 verifier ≥2 测试、至少一个提交通过当前 verifier、且至少一个旧提交被当前 verifier 拒；否则 raise ValueError；通过后 version += 1。

## 硬规则（必须体现在 env.py 代码里）

- evolve 的三个前置条件都要在代码里硬校验（不是只写在文档里）。
- add_requirement 后测试必须同步进 verifier，否则 evolve 无法感知。
- 提交代码要用 exec 在独立命名空间执行，异常记为 fail。

## checks 必查项（本方法）

- version == 2 且 requirements 含新需求 id、verifier 含新旧两个测试 id。
- 在 checks 里独立执行旧解验证它在新测试上确实失败。
- 在 checks 里独立执行新解验证它通过全部测试（不信 submissions 里记录的 result）。
- history 里有 add_requirement 与 evolve 事件。

## 常见坑（本方法历史经历）

- 只信 submissions[name].result 的字符串记录 → 必须 checks 独立 exec 复算。
- evolve 不校验“旧解确实被拒”，导致随便加一个测试就能升级。
- solution 里多写一个 evolve 后的查询步骤 → 末前缀已全真，falsifiable 失败。

## 已通过的参考示例

- 目录：`skills/envdream-terminal_evolution/references/worked-example.md`
- env_id：`(历史快照)`；工具：
- checks（0 个）：
- solution 步数：0；完整文件见 `references/worked-example.md`

## 质量清单（交付前逐条打分）

- [ ] env.py 仅 stdlib、无时间/随机/网络/文件副作用，同输入同输出
- [ ] 每个工具 docstring 一行说明；非法输入 raise ValueError 且消息具体
- [ ] initial_state 与默认状态不同，任务非空操作、可被工具序列完成
- [ ] solution 每一步都有实质进展（真前缀至少 1 条 check 为假）
- [ ] checks ≥4 个：目标达成 + 关键不变量 + 独立复算 + 防作弊
- [ ] env.json 的 method_id=`terminal_evolution` 且带 provenance
- [ ] validate_env / validate_scenario / gate_report 全绿后才 export_record
- [ ] 需要 Harbor 包时跑 export_harbor 且 `tools/verify_harbor.py` 回放 0 → 1

## MCP 调用速查

```bash
# 1) 建 run（自动写 .mcp.json：server 名 envdream-terminal_evolution，参数带 --method terminal_evolution）
python3 mcp_client.py --root . --method terminal_evolution call plan_run '{"seed_id":"my-run","topic":"<主题>"}'
# 2) 以方法绑定 MCP 校验当前 run
python3 mcp_client.py --root . --method terminal_evolution --run runs/terminal_evolution/my-run call validate_env '{}'
python3 mcp_client.py --root . --method terminal_evolution --run runs/terminal_evolution/my-run call gate_report '{}'
```

