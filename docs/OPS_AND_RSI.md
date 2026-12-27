# 算子库 + RSI：在 skill/MCP 之外补的两层

> 借鉴对象：[datajuicer/data-juicer](https://github.com/datajuicer/data-juicer)（Apache-2.0，已 clone 到 /workspace/data-juicer 研究）。
> 其算子抽象：`OPMetaClass/OP` 基类 → `Mapper / Filter / Deduplicator / Selector / Pipeline` 子类 + 名字注册表 + 配置化 pipeline + 每算子 `total/kept/removed/time` 统计（`data_juicer/ops/base_op.py`、`_discovery.py`）。

## 为什么需要这两层

- **skill + MCP** 只解决“怎么写/怎么验”，不保证质量下限：审计 20 个旧环境 **均分 58.8，0 条通过质量线**（realism=0.4/25，20/20 无 data_source，19/20 的 checks 硬编码实体 id）。
- **算子层**（ops）把“质量”变成可配置、可复用的数据操作（过滤/映射/去重/选择），像 DataJuicer 处理语料那样处理环境记录。
- **RSI 层**把“这次为什么不过”沉淀成“下一轮生成约束 + pipeline 新算子”，让质量线递归上升，而不是每轮重新拍脑袋。

## 算子库（mcp_server/ops.py，stdlib，18 个算子）

| 类型 | 算子 | 作用 |
|---|---|---|
| filter (10) | `filter_verdict` / `filter_min_score` / `filter_flags_absent` / `filter_has_data_source` / `filter_min_entities` / `filter_min_checks` / `filter_min_sensitivity` / `filter_max_literal_ids` / `filter_task_text_len` / `filter_cjk_ratio` | 按 verdict/分数/flag/数据来源/实体数/check 数/灵敏度/硬编码量/文本长度/中文比例过滤 |
| mapper (4) | `mapper_default_fields` / `mapper_add_domain_tag` / `mapper_truncate_task_text` / `mapper_add_curation_stamp` | 补字段、打领域标签、截断、盖 curation 章 |
| deduplicator (2) | `dedup_by_task_signature` / `dedup_jaccard` | 任务签名去重 / 字符 3-gram Jaccard 近重去重 |
| selector (2) | `select_topk` / `select_topk_per_method` | 按分数取 top-k / 按方法分层 top-k |

- pipeline 配置：`pipelines/env-quality.json`（normalise → dedup → 质量过滤 → 盖章 → top-k）。
- 运行：`python3 tools/data_pipeline.py`（或 MCP `pipeline_run`），逐算子统计写入 `reports/data_pipeline.md`。
- 当前结果：20 条输入 → 在 `filter_has_data_source` 后 **0 条保留**（旧环境没有真实数据来源声明）。

## RSI 闭环（mcp_server/rsi.py）

每轮 `rsi_step()`：
1. 审计全部 `examples/ls*`（`review.review_run`）→ 均分、判定分布、flag 频次；
2. 从 flags 归纳**生成约束**（`no_data_source`、`hardcoded_entity_ids_in_checks`、`vacuous_check_on_empty_state`、`redundant_solution_steps`、`checks_insensitive_to_state`、`initial_state_all_passing`、`final_state_not_passing` 各一条）；
3. 给每个 flag 找覆盖它的 filter 算子；没有就自动追加进 `pipelines/env-quality.json`（record in `rsi/state.json`）；
4. 写 `rsi/state.json`、`catalog/rsi_constraints.json`（`plan_run`/`plan_batch` 会把约束塞进 seed 的 `rsi_constraints`）、`reports/rsi_round-NN.md`。

第 1 轮实测（20 个旧环境）：均分 58.8，verdicts pass=1 / needs_revision=17 / reject=2；
flags: no_data_source=20, hardcoded_entity_ids_in_checks=19, redundant_solution_steps=6, vacuous_check_on_empty_state=5；
新学约束 4 条；自动追加算子 2 个（`filter_flags_absent[redundant_solution_steps]`、`filter_flags_absent[vacuous_check_on_empty_state]`）。

## 三层架构

```
skill + MCP（generator：14 方法 skill + envdream-<method> MCP；checker：envdream-checker + quality_review）
      ↓ 产出 run（env.py/checks.py/...）+ review.json
算子层 ops（filter / mapper / deduplicator / selector，配置化 pipeline）
      ↓ kept / dropped + 逐算子统计
RSI 层 rsi（约束归纳 + 算子演化 + 轮次持久化）
      ↓ catalog/rsi_constraints.json 注入下一轮 seed
下一轮 generation → checker → …
```

## 诚实边界

- RSI 是 **harness 级**（约束、算子、pipeline 进化），不是模型权重进化；把均分从 58.8 抬到 70+ 需要下一轮 generator 按约束重写（或 LLM rollout），本轮只完成闭环机制与第 1 轮约束产出。
- 算子作用在「环境记录（review 摘要）」层（几十条记录），不是 DataJuicer 那种千亿 token 的分布式算子；接口与 DataJuicer 对齐（OP/Filter/Mapper/Deduplicator/Selector/Pipeline + 注册表 + 配置 + 逐算子统计），未来可换 Ray 执行器。
- checker 的评分里有启发式（硬编码 id 计数、灵敏度比例、空状态鲁棒），不是完美的质量真值；但已能区分「手造 5 行小数据」与「真数据 + 可复算 checks」。
