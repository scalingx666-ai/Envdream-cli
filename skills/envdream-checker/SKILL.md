---
name: envdream-checker
description: >
  Envdream-cli 检查者 skill（与 generator 分离的审查角色）：对已合成的 run 做五维质量评分
  （数据真实性 / 交互深度 / 验证器强度 / 防作弊鲁棒性 / 可证伪与最小性），跑 adversary 探针
  （空状态、删步冗余、终态篡改灵敏度、checks 硬编码 id），给出 pass / needs_revision / reject 与可执行的修改清单。
---

# envdream-checker：生成者之外的独立检查者

**角色分离**：生成者（`envdream-<method>`）只负责写环境；检查者（本 skill）只负责挑刺。
检查者**不改 env.py/checks.py**，只输出 `quality_review` 报告与修改项；生成者按清单修完再送审，直到 `verdict=pass` 才允许 `export_record` / `export_harbor`。

## 工具（MCP）

| 工具 | 作用 |
|---|---|
| `quality_review(run?, save?)` | 五维评分 + 判定 + flags + metrics；`save` 时写 `<run>/review.json` |
| `gate_report()` | 五道机械闸门（产物/接口/回放/可证伪/来源）——检查者必须同时看它 |
| `call_tool(tool, args, state?)` | 手工构造非法/篡改状态，验证工具拒绝与 checks 反应 |

`quality_review` 背后做的**对抗探针**（`mcp_server/runner.py --mode review` 在子进程执行）：
1. **空状态**：把 `{}` 传给全部 `check_*`，若任何一条为 True 或抛异常 → `vacuous_check_on_empty_state`；
2. **删步冗余**：逐个删掉 solution 的某一步，看终态是否仍全绿 → `redundant_solution_steps`；
3. **终态篡改灵敏度**：把 changed 的 state 键逐个还原成 initial，统计有多少键被还原后能打挂至少一条 check → `checks_insensitive_to_state`；
4. **静态硬编码**：AST 扫描 checks.py 中出现的实体 id 字面量（来自 initial_state 的嵌套 key）→ `hardcoded_entity_ids_in_checks`；
5. **结构指标**：实体数、数值字段数/去重数、工具数与"写工具"数、solution 步数、helper 函数复算调用次数、防作弊关键词、`data_source` 声明。

## 五维评分（100 分）

| 维度 | 满分 | 怎么给分 |
|---|---:|---|
| 数据真实性 realism | 25 | env.json 有 `data_source{dataset,accession}` (10) + 实体数≥15 (7) + 数值字段≥25 且去重值≥10 (8) |
| 交互深度 interaction | 20 | 工具≥3 (7) + 至少 1 个写工具 (5) + solution≥3 步 (8) |
| 验证器强度 verifier | 25 | check≥4 (5) + 初始全 False (5) + 篡改灵敏度 ≥0.5 (7) + checks 无实体 id 字面量 (8) |
| 防作弊鲁棒 anticheat | 15 | 防作弊关键词 (5) + 空状态全 False 且不抛异常 (10) |
| 可证伪与最小性 falsifiable | 15 | falsifiable 闸门通过 (8) + 无冗余步 (7) |

**判定**：`pass` = 分数 ≥70 且无 critical；`reject` = 分数 <50 或有 critical；其余 `needs_revision`。
critical flags：`vacuous_check_on_empty_state`、`initial_state_not_failing`、`final_state_not_passing`、`solution_changes_nothing`、`checks_insensitive_to_state`。

## 审查流程

1. 对 run 调 `quality_review(run=..., save=true)`，读 `score / verdict / flags / dimensions / metrics`。
2. 同时调 `gate_report()`；任一不通过先修机械问题。
3. 若 `verdict != pass`，按 flags 输出**可执行修改清单**（每条写清文件、行级建议、验收标准）：
   - `no_data_source` → 在 env.json 补 `data_source{dataset, accession, metric}`，并确认数据是真实实测（不是手造数字）；
   - `hardcoded_entity_ids_in_checks` → checks 改为从 state 重算（写 `_helper` 函数），不要逐字比对 `C1..C6`；
   - `checks_insensitive_to_state` / `redundant_solution_steps` → 收紧 checks 或删除/替换无进展步；
   - 分数低（realism=0）→ 换真实数据集切片（规模≥15 实体、真实数值），重写初始状态与 checks。
4. 生成者修完后**再送审**，直到 `pass`，再 `export_record` / `export_harbor`。
5. 审查结论写一句话：`task / 分数 / 判定 / 未过项`。

## 底线（不可妥协）

- 检查者不替生成者写环境；不动 `env.py/checks.py/scenario.json/solution.json`；只读 + 输出报告。
- 不接受 `verdict != pass` 的导出。`export_record` 的 `min_review_score` 参数可强制兜底（建议 70）。
- 不接受「给 checks 加一个常量比对就宣称通过」——必须判分、必须留 review.json。
