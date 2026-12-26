# 真实 LLM 端到端运行记录：Volcengine Ark + DeepSeek 1214（2026-12-26）

首次用**真实模型**在 MiniMax Code CLI 里把 envdream 的完整合成循环跑通（此前 `reports/cli_check.md` 里 `mcode exec` 因无登录态未能跑）。

## 环境

| 项 | 值 |
|---|---|
| CLI | `mcode` 0.9.2（`@minimax-ai/code`，npm 装到 `/workspace/.mcode-cli`） |
| Provider | `custom_provider:volc-ark`，`openai-completions`，base URL `https://ark.cn-beijing.volces.com/api/v3`，API key 走 `ARK_API_KEY` 环境变量 |
| 模型 | `deepseek-v4-1-flash-1214-261214`（1M ctx / 393K max output / 支持 function calling + thinking） |
| run | `runs/library-loan`（seed: method=`spec2stateful`，topic=图书馆借阅与预约管理） |
| 导出 | `datasets/ark_live.jsonl`（独立文件，不污染可复现的 `examples.jsonl`） |
| 命令 | `mcode exec --cwd runs/library-loan --output-format json --prompt-mode coding --permission full --max-steps 80 --timeout 20m --file skills/envdream/SKILL.md <prompt>` |

## 结果：succeeded

- `status: succeeded`，`durationMs: 465151`（7.75 分钟），`exitCode 0`
- usage：input 11,550 / output 13,688 / cacheRead 210,944 tokens
- CLI 真的调用了 4 个 envdream MCP 工具：`validate_env` → `validate_scenario` → `gate_report` → `export_record`
- 模型写出 5 个文件并全部过闸门；**独立复跑 `runner.py gates` 同样全 True**

| 检查项 | 值 |
|---|---|
| env_id | `library_loan_reservation` |
| 工具方法（4 个） | `borrow_book` `list_books` `reserve_book` `return_book` |
| state 键 | `books` `members` `reservations` `log` |
| env.py / checks.py 行数 | 68 / 62 |
| checks（4 个） | `check_inventory_consistency` `check_m2_holds_three` `check_m3_got_b4` `check_no_tampering`（初始全 False → 终态全 True） |
| solution | 5 步（return B1 → return B3 → borrow B5(M2) → reserve B4(M3) → return B4(M4)） |
| 反证前缀 | 5 个真前缀全部至少 1 个 check 为 False |
| 五道闸门 | artifacts / env_interface / scenario_replay / falsifiable / provenance 全 True |
| 记录 | `live/library-loan/`（5 文件 + seed + METHOD + execution.json + progress.jsonl + run_meta.json）与 `datasets/ark_live.jsonl` |

## 过程中遇到的坑（都已定位）

1. **`--permission smart` 下读 run 目录之外的仓库源码被拒**：报 `PERMISSION_CONFIRMATION_UNAVAILABLE: bash requires the user's confirmation`，agent 于是反复试探权限、浪费大量步骤。改 `--permission full` 后正常。
2. **`--effort` 对自定义 provider 无效**：`mcode exec --effort low` 直接报 `custom_provider:volc-ark/... does not support reasoning effort selection`。
3. **单步生成很长时会卡几分钟**：实测写 100 行文件的那一步 180 秒超时（`usageIncomplete`）；17 行文件约 81 秒；最终这次合成某一步最长约 5 分钟。CLI 会在每轮出错时输出 `[pi-turn-runner] history delivery failed ... messageDelta` 与 `The database connection is not open`（超时退出清理阶段），不是 envdream 侧问题；隔离对比（不接 MCP、只写文件）同样慢，说明是 CLI↔该 reasoning 模型的流式处理开销，而非 MCP。
4. **直连 Ark API 本身很快**：同模型非流式 `max_tokens=1200` 5.9 秒（开启 thinking）；`thinking: {"type":"disabled"}` 1.9 秒；流式 302 chunks / 5.5 秒。工具调用（含 function calling）一次 0.7 秒。模型目录共 56 个模型，其中 `deepseek-v4-1-flash-1214-261214`、`deepseek-v4-1-flash-261214`、`deepseek-v4-1-flash-economy-261214` 均存在并支持 tool calling。
5. **配置副作用**：为接入 Ark，在 `~/.minimax/config.yaml` 添加了 `custom_provider.volc-ark` 并设为默认模型；这属于本机环境改动，不在仓库里。

## 复现命令（本机）

```bash
export PATH="<mcode 安装目录>/node_modules/.bin:$PATH"
export ARK_API_KEY="<你的 key>"
mcode provider add --name volc-ark --base-url https://ark.cn-beijing.volces.com/api/v3 \
  --api-format openai-completions --model deepseek-v4-1-flash-1214-261214 \
  --api-key-env ARK_API_KEY --context-limit 262144 --output-limit 32768 --use
mcode provider test volc-ark --json

cd /workspace/envdream-cli
python3 tools/bootstrap_mcp.py runs/library-loan
mcode mcp approve envdream --project runs/library-loan --yes
mcode exec --cwd runs/library-loan --output-format json --prompt-mode coding \
  --permission full --max-steps 80 --timeout 20m \
  --file skills/envdream/SKILL.md "<prompt，见下>"
```

prompt 要点：读 `seed.json`/`METHOD.md`/`skills/envdream/SKILL.md` → 用 `write` 逐文件写 `env.py`（≤70 行 3-4 工具）、`scenario.json`、`solution.json`、`checks.py`（4 个 check 含 1 个防作弊）、`env.json`（`method_id=spec2stateful`）→ 调 `validate_env → validate_scenario → gate_report → export_record`，最后一句总结。
