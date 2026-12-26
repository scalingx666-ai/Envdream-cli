# 与任何 Agent 兼容：MCP + skill，不绑定单一 CLI

Envdream-cli 的接口只有两样：

1. **一个 stdio MCP server**（`mcp_server/server.py`，JSON-RPC 2.0，零依赖）——任何能接 MCP server 的 Agent 都能用；
2. **markdown 技能（skills/*/SKILL.md）**——任何能读 skill / 规则文件的 Agent 都能照着做。

不依赖 MiniMax Code CLI 的私有能力：`mcode` 只是我们验证过的第一个 harness。

## 谁可以直接接

| Agent / Harness | 接入方式 | 配置文件 |
|---|---|---|
| MiniMax Code CLI（mcode） | MCP + skills | `<run>/.mcp.json`（`tools/bootstrap_mcp.py` 生成） |
| Claude Code | MCP + CLAUDE.md 里引用 SKILL.md | `.mcp.json` |
| Codex CLI | MCP（TOML） | `~/.codex/config.toml` 的 `[mcp_servers.*]` |
| Gemini CLI | MCP（JSON） | `settings.json` 的 `mcpServers` |
| Cursor / Windsurf | MCP（JSON） | `.cursor/mcp.json` / `.windsurf/mcp.json` |
| 任一 ACP Agent（Zed、其他 ACP 客户端） | ACP 客户端把交互交给 ACP Agent；Agent 内部接同一份 MCP server + skill | 见下「ACP」 |
| 自写循环 | 直接 import `mcp_client.MCPClient` 或 `mcp_server.core` | — |

`tools/agent_setup.py --target <agent> --run <run_dir>` 会按目标生成对应格式的 MCP 配置（`--print` 只打印）。

## ACP（Agent Client Protocol）

- ACP 是「编辑器/客户端 ↔ Agent」之间的协议；`mcode acp` 会把 MiniMax Code 作为 ACP server 暴露在 stdio 上（`mcode acp --help`）。
- Envdream-cli 与 ACP 的关系：ACP 会话里跑的那个 Agent，只要能调用 MCP server 并读取 skill，就能用本仓库的全部能力。
  例如在 Zed 里把 `mcode acp` 配成 ACP Agent，并把本仓库的 `mcp_server/server.py` 配进它的 MCP 列表即可；
  换成别的 ACP Agent 也是同样两步（MCP 配置 + 读 SKILL.md）。
- 我们不实现 ACP 协议本身（那是 Harness 的职责），只保证 **MCP 侧协议标准（stdio JSON-RPC 2.0）+ skill 是纯文本**，因此 ACP / 非 ACP 的 Agent 都能复用。

## 方法绑定 MCP（每个方法一个）

- router 模式：`python3 mcp_server/server.py --root <repo>` → server 名 `envdream`，14 个工具（路由 + 校验流水线）。
- 方法绑定模式：`python3 mcp_server/server.py --root <repo> --method <method_id>` → server 名 `envdream-<method>`，12 个工具（magic knowledge 4 + 绑定 plan_run + 校验 7）。
- 14 份模板在 `mcp_configs/envdream-<method>.mcp.json`；每个 run 目录里 `.mcp.json` 由 `plan_run` / `plan_batch` / `bootstrap_mcp.py` 按 `seed.json.method` 自动写出。

## Skills 在哪

- 仓库内：`skills/envdream/SKILL.md`（路由）+ `skills/envdream-<method>/SKILL.md`（14 个方法，各带 `references/worked-example.md`）。
- 当前工作区：`/workspace/.skills/envdream` 与 `/workspace/.skills/envdream-<method>`。
- 给其他 Agent 用：把这个目录（或单个 skill 目录）复制到该 Agent 的 skills 目录，或在系统提示 / 规则文件里引用 `<repo>/skills/envdream-<method>/SKILL.md` 的路径即可（技能是纯 markdown，无私有格式）。

## 校验与数据产物（与 Agent 无关）

- 五个闸门（`gate_report`）：artifacts / env_interface / scenario_replay / falsifiable / provenance。
- 导出：`datasets/life-science-20.jsonl`（20 条记录）；Harbor 任务包在 `examples/ls*/harbor/<env_id>/`。
- `python3 tools/verify_examples.py` 不需要任何 Agent：直接走 MCP 协议跑闸门 + Harbor 回放（初始 0.0000 → 参考解 1.0000）。
