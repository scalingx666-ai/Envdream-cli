# 知识库：zvec 向量 + BM25 混合检索（经 MCP 调用）

Envdream-cli 内置一个**持久化知识库**：每次拉取到的目录数据、路由结果、seed、过闸记录、Harbor 包、报告与手工笔记都会入库；任何 Agent 通过 MCP 的 `kb_search` 检索，无需重新翻文件。

## 后端：alibaba/zvec

- [alibaba/zvec](https://github.com/alibaba/zvec)（Apache-2.0，`pip install zvec`）：进程内向量数据库，支持 **FTS（jieba 中文分词 BM25）** 与 **HNSW 向量索引**。
- 每条文档 = 1 条 zvec doc：字段 `title / text / kind / source / ts / meta`，向量 `embedding`（256 维，余弦）。
- **向量怎么来的**：`kb.embed()` 用确定性哈希特征（汉字 2-gram + 字符 3-gram + 英文词，带符号哈希、L2 归一化）生成 256 维向量，**不依赖任何外部模型/网络**；检索时 FTS 与向量两路各取 top-k，用 **RRF（Reciprocal Rank Fusion）** 融合，返回 `matched_by = "fts" | "vec" | "fts+vec"`。
- **持久化与索引分离**：
  - 源真相：`kb/documents.jsonl`（只追加、flock 锁，随仓库/工作区持久化）；
  - 工作索引：zvec collection，位于 `ENVDREAM_KB_INDEX_DIR`（默认 `/tmp/envdream_kb_index`），**当 JSONL 变化时按签名（size+mtime）自动重建**；
  - 为什么索引不放工作区：zvec 的向量索引在部分网络挂载上会报 `Create file error`（本沙箱的 NAS 挂载实测如此），而 FTS 可以；把索引放本地临时目录、随时从 JSONL 重建，既持久化又稳定。
  - 若环境里没有 zvec：自动降级为「哈希向量余弦 + 词法重叠」的纯 stdlib 检索，接口不变。

## MCP 工具（router 与每个 envdream-<method> 都提供）

| 工具 | 说明 |
|---|---|
| `kb_add(text, title?, kind?, source?, doc_id?)` | 追加一条文档；`doc_id` 已存在时跳过（幂等） |
| `kb_search(query, topk=5, kind?)` | 混合检索，返回 `{id, score, matched_by, kind, title, snippet, source, meta}` |
| `kb_stats()` | `n_docs / by_kind / backend / vector_dim / store / index_dir / zvec_error` |
| `kb_list(kind?, limit=20)` | 最近文档清单 |

```bash
python3 mcp_client.py --root . call kb_stats '{}'
python3 mcp_client.py --root . call kb_search '{"query":"单细胞 线粒体 过滤","topk":3}'
python3 mcp_client.py --root . call kb_add '{"text":"...","title":"笔记","kind":"note","source":"agent"}'
# 方法绑定 MCP 也有同样的 4 个工具
python3 mcp_client.py --root . --method domain_vertical --run examples/ls01-cell-qc call kb_search '{"query":"Harbor 任务包结构"}'
```

## 自动入库点（不用手动 add 也会持久化）

| 触发 | kind | 内容 |
|---|---|---|
| `route_intent` | `route` | 意图、领域、主方法、任务清单、格式 |
| `plan_run` / `plan_batch` | `seed` | 每个 seed 的 id / method / topic / hint |
| `search_catalog` | `catalog` | 命中的 awesome-environment 目录条目（title+summary+links） |
| `export_record` | `record` | 记录摘要：方法、任务、工具、checks、参考解步数 |
| `export_harbor` | `harbor` | Harbor 任务 id、工具清单、instruction 摘要 |
| `kb_bootstrap.py` | `catalog/method/method_knowledge/example/harbor/record/report/doc` | 仓库内既有语料一次性入库 |

## 仓库里的分片

连接器单文件载荷有限，仓库里把知识库分成 \`kb/shards/docs-01..04.jsonl\`（每片 ≤140KB）提交；\`kb.py\` 自动合并读取 \`kb/documents.jsonl\` 与全部分片（按 id 去重）。本地仍可只用单文件 \`kb/documents.jsonl\`；用 \`python3 tools/kb_shard.py\` 重新切分。

## 初始化 / 重建

```bash
pip install zvec                       # 可选；不装则用 stdlib 降级检索
python3 tools/kb_bootstrap.py --reset  # 从仓库语料重建 kb/documents.jsonl 与索引
python3 tools/kb_bootstrap.py          # 增量补齐（doc_id 幂等）
```

初始语料（实测）：**846 条** = catalog 755 + method 14 + method_knowledge 14 + example 20 + harbor 20 + record 20 + report 2 + doc 1；backend = `zvec(fts+vector)`。

## 实测检索（zvec 索引目录 /tmp/envdream_kb_index）

| 查询 | Top-1 |
|---|---|
| 单细胞 线粒体 过滤 低质量 | record: ls01-cell-qc（fts+vec） |
| 危急值 分诊 上报 critical | record: ls12-lab-critical-triage（fts+vec） |
| 变异判读 hack 验证器 | record: ls05-variant-filter（fts+vec） |
| 临床试验 入排 年龄 EGFR | example: 临床试验入排筛选（fts+vec） |
| EnvScaler SkelBuilder | catalog: EnvScaler（fts+vec） |
| 细胞周期 S G2M 分期 | example: 细胞周期分期（fts+vec） |

## 局限

- 向量是**本地哈希特征**，不是语义 embedding 模型；语义同义改写召回有限，主要靠 FTS 命中。可替换 `kb.embed` 为真实 embedding（OpenAI 兼容/本地模型），接口不变。
- 索引在临时目录，进程/机器重启后首次检索会重建（846 条约 1–2 秒）。
- JSONL 只追加不压缩；去重靠 `doc_id`（自动入库点都用稳定 id），手动 `kb_add` 不传 doc_id 则每次新增。
