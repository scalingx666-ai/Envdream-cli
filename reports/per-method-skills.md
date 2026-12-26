# 方法拆分：14 个方法 skill + 14 个方法绑定 MCP（2026-12-27）

把原来的「一个 envdream skill 承载 14 种方法」拆成 **1 个路由 skill + 14 个方法 skill** 与 **router MCP + 14 个方法绑定 MCP**。

## Skill 列表（15 个，已同步到工作区 .skills/）

| skill | 角色 | 配套 MCP | 工具 |
|---|---|---|---|
| envdream | 只做路由：一句话需求 → 方法族 + skill + MCP | envdream（router） | 14：list_methods / get_method / search_catalog / plan_run / route_intent / plan_batch / coverage_report + 校验流水线 7 个 |
| envdream-spec2stateful | 规格→有状态工具环境 | envdream-spec2stateful | 12：知识 4 + plan_run + 校验 7 |
| envdream-repo2rlenv | 代码库→可执行 RL 环境 | envdream-repo2rlenv | 12 |
| envdream-web2replica | 网站/应用→可验证副本 | envdream-web2replica | 12 |
| envdream-cua_sandbox | 桌面/OS 沙箱环境 | envdream-cua_sandbox | 12 |
| envdream-terminal_evolution | 任务递归演化/加难 | envdream-terminal_evolution | 12 |
| envdream-world_model | 世界模型/模拟环境 | envdream-world_model | 12 |
| envdream-toolgraph_mcp | 工具依赖图 / MCP 生态 | envdream-toolgraph_mcp | 12 |
| envdream-procedural | 程序化/规则生成 | envdream-procedural | 12 |
| envdream-selfplay | 设计师↔求解者自博弈 | envdream-selfplay | 12 |
| envdream-difficulty_adapt | 难度自适应/能力边界 | envdream-difficulty_adapt | 12 |
| envdream-verifier_synth | 验证器合成与防作弊 | envdream-verifier_synth | 12 |
| envdream-experience_traj | 经验/交互轨迹合成 | envdream-experience_traj | 12 |
| envdream-domain_vertical | 垂直行业/企业办公 | envdream-domain_vertical | 12 |
| envdream-embodied_multiagent | 具身与多智能体模拟 | envdream-embodied_multiagent | 12 |

## 每个方法 skill 的内容（约 120–135 行）

- 何时用 / 何时不用（与相邻方法划清边界）
- 绑定的 MCP：server 名、通用工具表、本方法专属知识工具（get_method_recipe / get_knowledge / get_example / list_catalog_entries）
- 6 个产物契约（env.py/env.json/scenario/solution/checks/seed）
- 0–8 步走完流程（取配方与示例 → 设计状态 → 写 env.py → validate_env → 用 call_tool 做负例探针 → scenario → solution → checks → validate_scenario → gate_report → export_record / export_harbor）
- 本方法的状态设计、工具设计、硬规则、checks 必查项、常见坑（来自 `tools/skill_knowledge.py`，同时写入 `catalog/method_knowledge.json` 供 MCP 读取）
- 已通过的参考示例（env_id、工具、checks 列表、参考解步数）+ `references/worked-example.md` 全文
- 质量清单（勾选项）+ MCP 调用速查命令

## MCP 的方法绑定

`mcp_server/server.py` 新增 `--method <id>`：

- serverInfo.name = `envdream-<id>`（router 模式为 `envdream`）
- 方法模式工具 = 知识 4 个（get_method_recipe / get_knowledge / get_example / list_catalog_entries）+ 绑定的 plan_run + 校验流水线 7 个（validate_env / call_tool / validate_scenario / gate_report / export_record / export_harbor / get_status）
- `plan_run` 默认落到 `runs/<method>/<seed_id>/`，并写出 server 名 `envdream-<method>`、参数带 `--method` 的 `.mcp.json`（默认导出 `datasets/<method>.jsonl`）
- `route_intent` / `plan_batch` / `list_methods` 只在 router MCP 提供；方法 skill 通过读取 `batch.json` 里每个 task 的 method_id 后切换 skill 与 MCP
- `mcp_configs/envdream-<method>.mcp.json` 是 14 份模板配置；`tools/bootstrap_mcp.py` 会按 `seed.json.method` 自动写方法绑定的 `.mcp.json`

## 验证

- `python3 mcp_client.py --root . list-tools` → `envdream` 14 个工具
- `python3 mcp_client.py --root . --method verifier_synth list-tools` → `envdream-verifier_synth` 12 个工具
- 方法绑定下：`get_method_recipe / get_knowledge / get_example / list_catalog_entries / gate_report` 全部返回 ok=true；`list_catalog_entries` 对 verifier_synth 命中 57 条目录
- `plan_run`（方法绑定）生成 `envdream-<method>` 的 `.mcp.json` 与 seed（method/topic）
- `python3 tools/verify_all.py` → 14/14 方法示例全部通过（router 模式回归）
- `tools/verify_harbor.py` 之前记录的 5/5 Harbor 回放仍成立（未改动 Harbor 逻辑）
