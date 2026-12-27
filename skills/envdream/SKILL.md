---
name: envdream
description: >
  Envdream-cli 路由 skill：把一句话需求路由到 14 个方法族之一，并为每个任务切换到对应的
  envdream-<method> skill 与 MCP 绑定。本身不展开任何方法的具体写法。
---

# Envdream-cli 路由入口

本 skill 只做**分流**：把自然语言需求变成「任务 → 方法族 → 对应 skill / MCP」。
每个方法的具体流程、状态设计、checks 要求、常见坑都在各自的 `envdream-<method>` skill 里，不要在这里找。

## 14 个方法 skill（各自绑定一个方法 MCP）

| method_id | 方法 | 适用 | skill | MCP |
|---|---|---|---|---|
| `spec2stateful` | 规格→有状态工具环境 | 通用业务域/办公域/垂直行业，没有现成代码库或网站可依赖，需要从一段规格凭空… | `envdream-spec2stateful` | `envdream-spec2stateful` |
| `repo2rlenv` | 代码库→可执行 RL 环境 | 任务来自真实代码库/测试/issue/commit：让测试从红转绿、或实现某… | `envdream-repo2rlenv` | `envdream-repo2rlenv` |
| `web2replica` | 网站/应用→可验证副本环境 | 网站/应用流程类任务：搜索、加购、用券、下单、表单提交、库存/优惠规则等。… | `envdream-web2replica` | `envdream-web2replica` |
| `cua_sandbox` | 桌面/OS 沙箱环境 | 桌面/OS 风格操作：打开应用、点击控件、输入文本、保存文件、切换设置开关。… | `envdream-cua_sandbox` | `envdream-cua_sandbox` |
| `terminal_evolution` | 任务递归演化/加难 | 已有可解种子任务，要递归加难并保持可验证：加需求、加测试、让旧解被拒、新解通… | `envdream-terminal_evolution` | `envdream-terminal_evolution` |
| `world_model` | 世界模型/LLM 模拟环境 | 环境有内在物理/动力学：温度、湿度、库存、能耗、队列长度，需要按步控制到达目… | `envdream-world_model` | `envdream-world_model` |
| `toolgraph_mcp` | 工具依赖图 / MCP 生态环境 | 任务需要按工具依赖顺序操作：先登录→再查→再聚合→再渲染，且工具要动态解锁。… | `envdream-toolgraph_mcp` | `envdream-toolgraph_mcp` |
| `procedural` | 程序化/规则生成环境 | 纯规则可参数化的任务族：网格、子集和、约束满足、排列题，可用确定性算法从 s… | `envdream-procedural` | `envdream-procedural` |
| `selfplay` | 设计师↔求解者自博弈 | 要模拟“设计师出题 ↔ 求解者作答”的共演化轮次，定位能力边界（哪些难度解得… | `envdream-selfplay` | `envdream-selfplay` |
| `difficulty_adapt` | 难度自适应/能力边界校准 | 要按策略通过率把难度在线调到可学习带（[0.3, 0.7] 之类），记录每轮… | `envdream-difficulty_adapt` | `envdream-difficulty_adapt` |
| `verifier_synth` | 验证器/奖励合成与防作弊 | 验证器需要补强以防 reward hacking：往 verifier 里加… | `envdream-verifier_synth` | `envdream-verifier_synth` |
| `experience_traj` | 经验/交互轨迹合成 | 有严格前置顺序的流程（填表→拍照→预约→付款），要产出合法轨迹并记录每步结果… | `envdream-experience_traj` | `envdream-experience_traj` |
| `domain_vertical` | 垂直行业/企业办公环境 | 高保真行业 SOP：报销审批、医疗/科学数据质控、科研流程；规则来自真实 S… | `envdream-domain_vertical` | `envdream-domain_vertical` |
| `embodied_multiagent` | 具身与多智能体/社会模拟环境 | 网格/坐标空间的多实体协作：机器人搬箱、多智能体分工、充电位/投放点等空间约… | `envdream-embodied_multiagent` | `envdream-embodied_multiagent` |

## 路由与批量（router MCP，不绑定方法）

```bash
python3 mcp_client.py --root . call route_intent '{"intent":"<用户原话>"}'
python3 mcp_client.py --root . call plan_batch '{"intent":"<用户原话>","run_dir":"runs/<batch>","batch_id":"<batch>"}'
```

1. `route_intent` 返回领域、方法打分、目录证据与任务报价单（plan）；数量和 harbor/jsonl 格式从原话解析。
2. `plan_batch` 为每个任务建 run 目录（seed.json / METHOD.md / .mcp.json），并在 `batch.json` 写明每个 task 的 method_id。
3. 对每个 task：加载 `envdream-<method_id>` skill，用它的方法绑定 MCP（`--method <method_id>`）走「校验 → 五道闸门 → export_record / export_harbor」。

## 只问方法、不做路由时

调 `get_method(method_id)` 看配方，或直接加载对应 `envdream-<method_id>` skill。


## 知识库（kb_search / kb_add / kb_stats / kb_list）

router MCP 与方法绑定 MCP 都提供知识库工具：目录条目、路由结果、seed、过闸记录、Harbor 包会自动入库；要查历史结论/示例/方法/目录，调 `kb_search(query, topk, kind?)`；本轮的关键结论用 `kb_add(text, title, kind='note')` 持久化到 `kb/documents.jsonl`。
后端是 zvec（FTS jieba BM25 + 256 维向量，RRF 融合），索引在本地临时目录按需重建；详见 `docs/KNOWLEDGE_BASE.md`。

## 算子库与 RSI 闭环

生成后先让 **envdream-checker** 跑 `quality_review`；不过则 `rsi_step` 把失败模式沉淀为下一轮约束并自动追加算子；质量数据用 `pipeline_run` / `ops_list` 处理（DataJuicer 风格 filter/mapper/dedup/selector）。详见 skills/envdream-rsi/SKILL.md 与 docs/OPS_AND_RSI.md。
