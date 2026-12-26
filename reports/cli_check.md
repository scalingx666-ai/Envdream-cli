# MiniMax Code CLI 接线验证（2026-12-26，沙箱内实测）

环境：Debian 12 沙箱，`@minimax-ai/code` 0.9.2 装在 `/workspace/.mcode-cli`（`npm install --prefix /workspace/.mcode-cli @minimax-ai/code`）。

## 已验证

```bash
$ export PATH="/workspace/.mcode-cli/node_modules/.bin:$PATH"
$ mcode --version
0.9.2

$ mcode mcp list --project /workspace/envdream-cli/examples/world_model
Project MCP servers · .../examples/world_model/.mcp.json
- envdream: pending_approval · stdio · target: python3 · env: none

$ mcode mcp approve envdream --project /workspace/envdream-cli/examples/world_model --yes
Approved project MCP server "envdream" for .../examples/world_model.

$ mcode mcp list --project /workspace/envdream-cli/examples/world_model
- envdream: configured · stdio · target: python3 · env: none
```

也就是说：`.mcp.json` 的 schema（`type: stdio` / `command` / `args` / `enabled`）、服务名、项目级批准流程都被真实 CLI 接受；
`mcode mcp approve` 之后状态变为 `configured`。

## 未验证

```bash
$ mcode exec --cwd /workspace/envdream-cli/examples/world_model --output-format json "run gate_report"
mcode exec failed: Sign in to MiniMax to use Agent features. Run `mcode login`, then retry.
```

沙箱里没有任何 MiniMax 账号凭据（`~/.minimax/auth` 为空，`mcode-tools auth status` 报 not configured），
所以 **CLI 的模型循环（读 skill → 调 MCP 工具 → 改文件 → 再验）没有在沙箱内实跑**。
协议层（initialize / tools/list / tools/call 的 stdio JSON-RPC 2.0）由 `tools/verify_all.py` 用 stdlib 客户端逐条跑通：
14 个方法族各一次 plan_run → validate_env → gate_report → export_record，全部 PASS。

## 你本地怎么跑（有登录态时）

```bash
cd envdream-cli
python3 tools/bootstrap_mcp.py --all     # 给每个 run 目录写正确的本地绝对路径 .mcp.json
mcode mcp list --project examples/world_model
mcode mcp approve envdream --project examples/world_model --yes
mcode exec --cwd examples/world_model --output-format json --prompt-mode coding --permission smart \
  "使用 envdream skill 按 METHOD.md 完成 seed.json 的合成：写 env.py / env.json / scenario.json / solution.json / checks.py，
   用 envdream MCP 工具 validate_env → validate_scenario → gate_report 全过后 export_record，最后一句话总结。"
```
