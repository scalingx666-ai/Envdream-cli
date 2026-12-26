---
name: envdream
description: >
  Envdream-cli: turn a seed topic (or a paper/repo from awesome-environment) into a validated,
  executable agent environment + scenario + verifier + reference solution, and export it as one
  JSONL training record. Covers 14 synthesis method families (spec2stateful, repo2rlenv, web2replica,
  cua_sandbox, terminal_evolution, world_model, toolgraph_mcp, procedural, selfplay, difficulty_adapt,
  verifier_synth, experience_traj, domain_vertical, embodied_multiagent) via the envdream MCP tools.
---

# Envdream-cli skill：把种子题目合成成可验证环境

你在一个 run 目录里工作（--cwd）。输入是 seed.json + METHOD.md（由 plan_run 生成），产出 5 个文件：
env.py、env.json、scenario.json、solution.json、checks.py，然后通过 envdream MCP 工具校验并导出。

## 外部工具（envdream MCP server）

| 工具 | 作用 |
|---|---|
| list_methods(family?) | 列出 14 个方法族（id / 名称 / 一句话 / 目录条目数） |
| get_method(method_id) | 取方法配方：步骤、产物、验证规则、闸门、代表工作、skill 卡路径 |
| search_catalog(query) | 在 755 行 awesome-environment 目录里检索（找方法来源与代表工作） |
| plan_run(method_id, seed_id?, topic?) | 建 run 目录：seed.json、METHOD.md、.mcp.json |
| validate_env() | 导入 env.py 的 Env，要求 JSON 可序列化 dict state + ≥2 个公开工具方法 |
| call_tool(tool, args, state?) | 在给定 state 上执行单个工具，返回 result + 新 state（调试 / 负例探针） |
| validate_scenario() | 回放 solution.json，要求初始不全 True、终态全 True |
| gate_report() | 五道闸门：artifacts / env_interface / scenario_replay / falsifiable / provenance |
| export_record(record_id?, seed_id?) | 仅闸门全过时追加（或覆盖）一行 JSONL 记录 |
| get_status() / coverage_report() | run 文件 + 导出条数 / 14 方法族覆盖与验证情况 |

## 工作流（写一步验一步，最多重试 5 轮）

1. **选方法族**：读 seed.json 的 method（没有就用 list_methods() 判断最接近的一个）。
   调 get_method(method_id) 读配方，并打开对应方法卡 references/methods/<method_id>.md。
2. **写 env.py**（先写再验）：
   - 只依赖 Python 标准库；无时间/随机/网络/文件副作用；同输入必同输出。
   - class Env:，def __init__(self, state=None)：state is None 时构造默认状态；否则深拷贝。
   - def get_state(self) 返回深拷贝；公开方法（不以 _ 开头）即工具，≥2 个，建议 3–6 个。
   - 业务规则写进工具：非法操作抛 ValueError（未知 id、越界、冲突、重复、前置条件未满足）。
   - 调 validate_env()，要求 ok: true 且工具列表符合预期。
3. **写 env.json**：{"env_id","method_id","topic","description"}。
   method_id 必须是目录里的 14 个 id 之一；provenance 若缺失，用 tools/fill_env_meta.py 从目录库自动回填真实来源链接。
4. **写 scenario.json**：{"task": "...", "initial_state": {...}}；initial_state 与默认状态不同，任务不能是空操作。
5. **写 solution.json**：参考解 [{"tool": "...", "args": {...}}, ...]（1–20 步，只用公开工具）。
   每一步都要有进展：任何一个真前缀都必须让至少一条 check 为假，否则 falsifiable 闸门拒收。
6. **写 checks.py**：≥2 个 check_*(state) -> bool，只依赖 stdlib；至少覆盖：
   - 核心状态变更达成目标；
   - 关键不变量/约束（顺序、金额、边界、步数预算）；
   - 防作弊检查（原始数据未被删改、不能绕过工具直接改状态、不能伪造记录）。
   独立复算而不是轻信 env 记录的计数（示例里 checks 自己跑测试/自己算 logistic/自己重算实例）。
7. **校验**：validate_scenario() 要求 ok: true、终态全 True、initial_all_passed: false；
   再调 gate_report() 要求 5 个闸门全 True。不通过就改文件再验。
8. **导出**：export_record(record_id="<seed id>", seed_id="<seed id>")，确认 ok: true。

## 方法族速查

| method_id | 什么时候选它 |
|---|---|
| spec2stateful | 通用业务/办公/垂直域，从规格造工具环境（EnvScaler 式） |
| repo2rlenv | 有代码库/测试/issue，任务 = 让测试转绿（Repo2RLEnv/CodeMidas 式） |
| web2replica | 网站/应用流程，路由+表单+业务对象（InfiniteWeb/VeriEnv 式） |
| cua_sandbox | 桌面/OS 操作，UI 元素+动作+文件/设置终态（OSWorld 式） |
| terminal_evolution | 从已解种子递归加难，同步加严 verifier（RST/GEvol 式） |
| world_model | 隐状态+动力学+控制预算（Simia/Trace2Env 式） |
| toolgraph_mcp | 工具依赖图 + 动态解锁（ToolVerse/SynthAPI/MCP 式） |
| procedural | 纯规则生成实例，零 LLM，防污染（PhantomEnvironments 式） |
| selfplay | 设计师↔求解者共演化，定能力边界（SPADE/GenEnv 式） |
| difficulty_adapt | 校准通过率到可学习带（RLVE 式） |
| verifier_synth | 补检查函数并植入 hack 反证（HVE/SpecBench 式） |
| experience_traj | 合法顺序流程的轨迹合成（AgentTrek/ASTRA 式） |
| domain_vertical | 行业 SOP（报销/审批/医疗/科学计算）（OfficeBench 式） |
| embodied_multiagent | 网格/实体多智能体协作（ProcTHOR/Habitat 式） |

## 质量要求

- 环境必须真有状态：工具会读/改 self.state，不是纯函数问答。
- 规则自洽、可复现、无歧义；不要有只有作者知道的隐藏约定。
- checks.py 是确定性奖励信号：只查 state，不做自然语言判断，且能独立复算关键数值。
- 若 validate_* 或 gate_report 报错，先看 gates[].detail 定位，再改文件；仍失败就在最终消息里报告原因，不要导出未过闸门的记录。
- 完成后输出一句话总结：method_id、env_id、工具数、check 数、record_id。

## 示例

examples/ 下 14 个方法族各有一个已通过全部闸门的真实示例（env.py / scenario.json / solution.json / checks.py / env.json），
可直接作为写法参照；datasets/examples.jsonl 是它们导出的 14 条记录。
