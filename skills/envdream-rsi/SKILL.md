---
name: envdream-rsi
description: >
  Envdream-cli RSI skill（Recursive Self-Improvement 闭环）：把 checker 的审计结果变成下一轮生成约束，
  同时自动往 DataJuicer 风格算子 pipeline 追加新算子；每轮持久化到 rsi/state.json 与 reports/rsi_round-NN.md，
  约束通过 catalog/rsi_constraints.json 注入下一轮 seed。
---

# envdream-rsi：让环境质量递归进化

**分工**：generator（`envdream-<method>`）写环境 → checker（`envdream-checker`）用 `quality_review` 挑刺 → **RSI** 把"这次为什么不过"变成"下一轮必须满足什么" + "pipeline 要加什么算子"。

## 工具（MCP）

| 工具 | 作用 |
|---|---|
| `rsi_step()` | 跑一轮：审计全部 examples → 归纳 flags 约束 → 自动追加算子的 pipeline → 写 `rsi/state.json` / `catalog/rsi_constraints.json` / `reports/rsi_round-NN.md` |
| `rsi_status()` | 看当前轮次、已学约束数、已学算子、最近 5 轮历史 |
| `ops_list(kind?)` | 列出算子（filter / mapper / deduplicator / selector） |
| `pipeline_run(config?, write?)` | 用算子 pipeline 过滤/选择环境记录，返回逐算子统计（total/kept/removed/time） |

## 每轮做什么（rsi_step）

1. 对 `examples/ls*` 每个 run 调 `review.review_run` → 平均分、判定分布、flag 频次；
2. **约束归纳**：每个出现的 flag 映射成一条生成约束（例如 `no_data_source` → 「env.json 必须声明 data_source{dataset,accession,metric}，初始数值须来自真实实测数据…」）；
3. **算子演化**：pipeline 里没有覆盖该 flag 的 filter 时，自动在 `pipelines/env-quality.json` 追加（`filter_has_data_source` / `filter_max_literal_ids` / `filter_flags_absent` / `filter_min_sensitivity` / `filter_verdict`）；
4. 持久化：`rsi/state.json`（轮次历史）、`catalog/rsi_constraints.json`（`plan_run`/`plan_batch` 会把它写进 seed 的 `rsi_constraints`）、`reports/rsi_round-NN.md`。

## 闭环用法

```bash
python3 tools/review_examples.py        # 检查者：审计全部环境 → reports/quality_audit.md
python3 tools/rsi_loop.py --rounds 1    # RSI：归纳约束 + 追加算子 + 写 round 报告
python3 tools/data_pipeline.py          # 算子流水线：用当前 pipeline 过滤环境记录
```

下一轮生成时：生成者读 seed 里的 `rsi_constraints`（或看 `reports/rsi_round-NN.md`），按约束重写；检查者复核到 `verdict=pass` 再导出；再次 `review_examples` + `rsi_step` 观察均分与 flags 是否下降、是否出现需要新算子的新 flag。

## 现状与诚实边界

- 当前 RSI 是**harness 级**递归：约束 + 算子 + pipeline 会进化，**不等于模型权重进化**；真正降分要靠下一轮 generator（LLM 或人工）按约束重写环境。
- 算子目前作用在「环境记录（review 摘要）」层（过滤/映射/去重/选择），还不是 DataJuicer 那种作用于千亿 token 语料的分布式算子；接口与 DataJuicer 的 OP/Filter/Mapper/Deduplicator/Selector/Pipeline 对齐，后续可接 Ray 分布式。
- 第 1 轮实测：20 个旧环境均分 58.8（pass 1 / needs_revision 17 / reject 2），学到的 4 条约束与 2 个新算子已写入仓库。
