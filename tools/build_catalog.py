#!/usr/bin/env python3
"""Build the Envdream-cli catalog from the awesome-environment survey.

Usage:
    python3 tools/build_catalog.py --readme ../awesome-environment/readme.en.md

Outputs (under <repo>/catalog/):
    entries.jsonl   one row per survey table row (sections 1-18 + appendix)
    repos.jsonl     every GitHub repository URL mentioned
    coverage.json   counts: unique works, per-family entries, link counts
    methods.json    the 14 synthesis method families (recipes + lineage)
"""
import argparse
import collections
import json
import os
import re

# --------------------------------------------------------------------------
# 14 method families. Each is an *abstraction*: a synthesis procedure that
# several survey entries implement. Order matters only for tie-breaks.
# --------------------------------------------------------------------------
FAMILIES = [
    {
        "id": "spec2stateful",
        "name": "规格→有状态工具环境",
        "name_en": "Spec to stateful tool environment",
        "one_liner": "把一段业务规格/领域描述编译成确定性、可查询、可改状态、工具可调用的环境，再用任务+终态验证函数封口。",
        "when_to_use": "通用业务域、办公域、垂直行业；无既有代码库/网站可依赖，需要凭空造工具环境。",
        "survey_sections": ["2. Environment Synthesis", "10. Platforms / Infrastructure / Methodology"],
        "stages": [
            {"stage": "S1", "goal": "从 seed 抽状态 schema 与工具清单（资源、字段、不变量）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "写 Env 类：JSON 可序列化 state + ≥2 个公开工具方法 + 业务规则抛 ValueError", "artifact": "env.py"},
            {"stage": "S3", "goal": "写初始状态与自然语言任务（初始状态必须与默认不同且任务非空操作）", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "写 1 条参考工具调用序列与 check_*(state) 终态奖励函数", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过六道闸门后导出 JSONL 记录", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "solution 回放后所有 check 为真；初始状态不全真；solution 每个真前缀至少一条 check 为假（可证伪）；env 规则对非法操作抛错。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"stateful", r"business scenario", r"sqlite", r"database-backed", r"tool interface",
                     r"\bskeleton\b", r"skelet", r"tool dependency", r"scenario", r"environment\b",
                     r"domain", r"workplace", r"enterprise", r"office", r"spreadsheet", r"tool-use"],
        "sections": ["2. Environment Synthesis"],
        "representative": ["EnvScaler", "Agent-World", "Agent-World Model (AWM)", "ScaleEnv", "AgentMercury",
                          "ClawEnvKit", "EnvCraft", "SynthTools", "AutoForge", "ToolVerse", "EnvFactory"],
    },
    {
        "id": "repo2rlenv",
        "name": "代码库→可执行 RL 环境",
        "name_en": "Repository to executable RL environment",
        "one_liner": "以真实仓库/PR/commit/科学代码为唯一任务信号，抽环境镜像+任务+参考解+verifier，产出可执行 RL 环境或 Harbor 任务包。",
        "when_to_use": "有现成代码库、issue、测试、commit 历史；希望任务来自真实工程语义。",
        "survey_sections": ["2. Environment Synthesis", "5. Terminal / Coding Environment Synthesis", "10. Platforms / Infrastructure / Methodology"],
        "stages": [
            {"stage": "S1", "goal": "选定仓库/提交，抽出可复现的初始状态（文件树 + 依赖 + 测试命令）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "把文件树建模为 state（读/写/测试工具），测试执行器保持确定性", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 让既有测试转绿且不得改测试文件", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "参考解 = 最小修复补丁；checks 校验测试通过与测试文件未被篡改", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出（可选再打成 Harbor task 包）", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "测试从红转绿；测试文件哈希不变（防作弊）；解决方案不依赖硬编码常量。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"repositor", r"github", r"\bPR\b", r"commit", r"issue2test", r"swe-", r"swe\b", r"patch",
                     r"codebase", r"dockerfile", r"build environment", r"repo2", r"dependency", r"test-driven", r"tdd"],
        "sections": ["5. Terminal / Coding Environment Synthesis"],
        "representative": ["Repo2RLEnv", "CodeMidas", "POSEIDON", "SWE-smith", "R2E-Gym / AgentGym", "Repo2Run",
                          "SWE-Factory", "Graph-Guided Repository Environment Construction", "ProgramGym", "FrogNano", "SWE-Universe"],
    },
    {
        "id": "web2replica",
        "name": "网站/应用→可验证副本环境",
        "name_en": "Website/app to verifiable replica",
        "one_liner": "把真实网站或应用规格重建/克隆成可离线执行、内部状态可控且可验证的 web/GUI 环境。",
        "when_to_use": "web agent、GUI agent 训练；可以拿到站点结构或用规格生成站点。",
        "survey_sections": ["4. Web / GUI Environment Synthesis", "2. Environment Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "把站点/应用写成路由、字段、业务规则三张表（统一规格）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 实现页面路由、表单提交、会话状态；非法提交返回错误", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 一段跨页面流程（搜→加购→用券→下单）", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "参考解 = 工具调用轨迹；checks 校验终态业务对象（订单金额/购物车）", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "终态数据库/业务对象正确且页面状态一致；非法路径被拒绝；关键页面文本不变量保持。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"\bweb\b", r"website", r"gui", r"浏览器", r"browser", r"webarena", r"\bpage\b", r"html",
                     r"\bdoc\b", r"form", r"click", r"ui\b", r"mobile", r"android"],
        "sections": ["4. Web / GUI Environment Synthesis"],
        "representative": ["InfiniteWeb", "VeriEnv (Safe and Scalable Web Agent Learning via Recreated Websites)", "WebUniverse",
                          "WebHarbor", "RecreationWorld", "WebArena-Infinity", "Weblica", "GUI-Genesis", "WebFactory", "OS-Genesis"],
    },
    {
        "id": "cua_sandbox",
        "name": "桌面/OS 沙箱环境",
        "name_en": "Computer-use sandbox environment",
        "one_liner": "以虚拟机/容器/模拟桌面为环境本体，把真实软件操作（点击、输入、快捷键）变成可重置、可评分的环境。",
        "when_to_use": "computer-use agent；需要真实 OS 语义或可重置的桌面状态机。",
        "survey_sections": ["12. CUA / Computer Use", "11. Sandbox Infra"],
        "stages": [
            {"stage": "S1", "goal": "定义可观测元素集（窗口/控件/文件）与可用动作集", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 维护桌面状态：open/click/type/hotkey 都改变 state 或抛错", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 用 UI 完成一个可检查的目标（保存文件 / 打开设置）", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "参考解 = 动作序列；checks 校验最终文件内容或系统设置", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "终态文件/设置与目标一致；动作合法性受状态约束（打开前不可点击）。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"osworld", r"windows", r"macos", r"computer.use", r"\bcua\b", r"desktop", r"screen",
                     r"gym-anything", r"sandbox", r"app", r"software"],
        "sections": ["12. CUA / Computer Use", "11. Sandbox Infra"],
        "representative": ["OSWorld", "OSWorld-MCP", "Gym-Anything: Turn any Software into an Agent Environment",
                          "Windows Agent Arena", "macOSWorld", "CUA-Gym-Hub", "OSUniverse", "MobileWorld", "LLM-in-Sandbox"],
    },
    {
        "id": "terminal_evolution",
        "name": "任务递归演化/加难",
        "name_en": "Recursive task evolution",
        "one_liner": "从已验证的可解种子任务出发，递归扩展参考解并同步加严 verifier 与指令，生成更难但可复核的任务。",
        "when_to_use": "已有可解任务池，想提升难度/长度并保持可验证性。",
        "survey_sections": ["5. Terminal / Coding Environment Synthesis", "7. Task / Scenario Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "选种子任务（含参考解与 verifier）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 add_requirement / submit / evolve 等演化工具并维护版本", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 增加一条更严约束并让参考解升级到 version 2", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验新约束已入 verifier、旧解会被拒、新解通过", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "演化后 verifier 拒绝旧解、接受新解；任务描述与 verifier 同步；版本号单调增。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"evolv", r"recursive", r"rotat", r"难度", r"curve", r"depth", r"curriculum", r"progressive",
                     r"任务生成", r"task.?gen", r"harder", r"extend"],
        "sections": ["5. Terminal / Coding Environment Synthesis", "7. Task / Scenario Synthesis"],
        "representative": ["RST (Recursive Synthetic Terminal Tasks)", "GEvol: Graph-Guided Benchmark Evolution for Terminal Agents",
                          "BenchEvolver: Frontier Task Synthesis via Solution-Centric Evolution",
                          "SkillSynth（Toward Scalable Terminal Task Synthesis via Skill Graphs）",
                          "Depth Measurement for Terminal Tasks", "TURTLE: Evolving Self-tuning Benchmarks for Long-Horizon Tool Use",
                          "TRACE: Towards Self-Evolving Benchmarks（Validate-by-Reproduce）"],
    },
    {
        "id": "world_model",
        "name": "世界模型/LLM 模拟环境",
        "name_en": "World-model simulated environment",
        "one_liner": "用学到的或代码化的世界模型替代真实后端，让环境按内部动力学演化并输出可校验的反馈。",
        "when_to_use": "真实后端不可得或不稳定；环境按规律演化（温度、库存、路线）且要可重现。",
        "survey_sections": ["6. Model-Based Simulation & Language World Models", "2. Environment Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "定义隐状态、可观测量、可执行动作与动力学规则", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 实现 observe/control 两类工具，每步确定性地推进动力学", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 在有限步内把隐状态/可观测指标调到目标区间", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验终态指标与动作预算；参考解为控制序列", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "动力学可复现（同输入同轨迹）；终态指标达标；步数预算满足。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"world model", r"world-model", r"simulat", r"qwen-agentworld", r"simia", r"dynamics",
                     r"physics", r"driving", r"robotic", r"风", r"traffic", r"digital twin", r"twin"],
        "sections": ["6. Model-Based Simulation & Language World Models"],
        "representative": ["Simia (Simulating Environments with Reasoning Models)", "Qwen-AgentWorld", "Trace2Env (From Traces to Agentic Worlds)",
                          "WildAWM (Agent World Model in the Wild)", "EnvGen", "WebWorld", "VirtualEnv", "SimWorld Studio"],
    },
    {
        "id": "toolgraph_mcp",
        "name": "工具依赖图 / MCP 生态环境",
        "name_en": "Tool-dependency-graph and MCP environment",
        "one_liner": "以工具集合与依赖图为骨架，按依赖逐步解锁并组合工具，构造多轮长程可执行任务。",
        "when_to_use": "工具链/MCP 服务器生态；任务需要多工具顺序依赖或动态解锁。",
        "survey_sections": ["8. MCP Tool Environments & Ecosystem", "2. Environment Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "列工具清单+依赖边+每个工具的输入输出契约", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 维护已解锁工具集合与调用日志；未解锁调用抛错", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 依次解锁并调用三条依赖工具链产出目标工件", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验解锁集合、调用顺序合法性与目标工件", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "每个已调用工具的前置依赖都已解锁；目标工件与调用日志一致。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"\bmcp\b", r"tool graph", r"toolgraph", r"tool dependency", r"toolverse", r"unlock",
                     r"tool.?use", r"tool set", r"toolkit", r"api"],
        "sections": ["8. MCP Tool Environments & Ecosystem"],
        "representative": ["ToolVerse", "MCP-Universe", "MCP-Universe RL", "SynthAPI (Scaling Laws for Tool-Use Agents)",
                          "EE-MCP", "MCP-Flow", "ToolSandbox (Apple)", "ToolSpace", "MCP-Atlas", "MCPEvol-Bench"],
    },
    {
        "id": "procedural",
        "name": "程序化/规则生成环境",
        "name_en": "Procedural rule-based environment generation",
        "one_liner": "完全不用 LLM，靠规则/生成器从种子展开大量实例化任务，零边际成本且可无限出新实例。",
        "when_to_use": "有明确可参数化的规则族（网格、约束满足、随机图、口诀题）；需要防污染或海量实例。",
        "survey_sections": ["7. Task / Scenario Synthesis", "2. Environment Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "写好实例生成规则与合法性约束（种子 → 参数化实例）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 generate(n) / verify(id) 两个规则工具，保证确定性", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 生成 N 个互异且可验证的实例", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验数量、互异性、每个实例通过规则验证、种子未被篡改", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "确定性（同 seed 同实例）；互异性；规则校验全过；生成器不可被绕过（防作弊）。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"procedural", r"rule-based", r"phantom", r"random", r"gymnasium", r"reasoning gym",
                     r"puzzle", r"generate instances", r"randomized", r"graph", r"程序化", r"生成器"],
        "sections": ["7. Task / Scenario Synthesis"],
        "representative": ["PhantomEnvironments", "RandomWorld (Procedural Environment Generation for Tool-Use Agents)",
                          "Reasoning Gym", "Gym-V", "AgentDrive", "gg-bench: Measuring General Intelligence with Generated Games",
                          "Agentick", "State2State", "Graph2Eval"],
    },
    {
        "id": "selfplay",
        "name": "设计师↔求解者自博弈",
        "name_en": "Designer-solver self-play",
        "one_liner": "一个角色造/调环境，另一个角色求解，用求解结果反过来调节环境难度，形成闭环共演化。",
        "when_to_use": "想在没有人工任务的情况下持续产出“刚好有挑战”的环境-任务对。",
        "survey_sections": ["2. Environment Synthesis", "3. Experience / Interaction Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "定义设计师可调参数与求解者策略集合", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 design/attempt/score 工具，记录每轮配置与结果", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 跑 2 轮共演化：设计师加难，求解者仍需可解", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验轮数、难度单调上升、每轮求解结果被记录", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "每轮都有 design→attempt→score 闭环；难度参数递进；不得跳过记录直接改状态。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"self-play", r"self play", r"designer", r"co-evolv", r"spade", r"genenv", r"solver",
                     r"opponent", r"arena", r"red \w+", r"adversar", r"play"],
        "sections": ["3. Experience / Interaction Synthesis"],
        "representative": ["SPADE", "GenEnv", "Self-Play SWE-RL (SSR)", "EAU (Environment-Agent-User Co-evolution)",
                          "Skill Self-Play", "Darwin-Claw", "Multi-Agent Evolve", "Digital Red Queen"],
    },
    {
        "id": "difficulty_adapt",
        "name": "难度自适应/能力边界校准",
        "name_en": "Difficulty adaptation and capability-boundary calibration",
        "one_liner": "依据策略模型当前通过率或预测难度，把任务难度在线调到能力边界（可学习区间），产出课程化环境。",
        "when_to_use": "已经有环境但难度不匹配当前策略（太易/太难）；或要做课程学习。",
        "survey_sections": ["1. Difficulty, Benchmark Measurement & Verification Reliability", "7. Task / Scenario Synthesis"],
        "stages": [
            {"stage": "S1", "goal": "定义难度参数 d、策略能力参数与确定性通过率函数", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 rollout()/adapt() 工具，记录每轮 (d, pass rate)", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 在 5 轮内把通过率校准到目标区间 [0.3, 0.7]", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验最终通过率在区间、难度单调收敛、轮次记录完整", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "通过率函数确定且可复算；终末通过率落在目标带；每次调整有依据（记录完整）。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"difficult", r"rlve", r"curriculum", r"learnability", r"pass rate", r"calibrat", r"irt",
                     r"ability", r"capability frontier", r"easy2hard", r"adapt"],
        "sections": ["1. Difficulty, Benchmark Measurement & Verification Reliability"],
        "representative": ["RLVE (Adaptive Verifiable Environments)", "GenEnv", "Easy2Hard-Bench: Standardized Difficulty Labels",
                          "Predicting Task Difficulty Without Rollouts", "Depth Before Breadth", "Curriculum RL from Easy to Hard",
                          "A Matter of TASTE: Improving Coverage and Difficulty of Agent Benchmarks"],
    },
    {
        "id": "verifier_synth",
        "name": "验证器/奖励合成与防作弊",
        "name_en": "Verifier and reward synthesis with anti-hacking gates",
        "one_liner": "和任务一起合成检查函数/奖励/评分准则，并主动注入 hack 来证明 verifier 能识破捷径。",
        "when_to_use": "任何可验证环境；特别是有 reward hacking 风险的编码、终端、GUI 任务。",
        "survey_sections": ["1. Difficulty, Benchmark Measurement & Verification Reliability"],
        "stages": [
            {"stage": "S1", "goal": "列出可观测提交字段 + 已知捷径（hack）清单", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 add_check/evaluate 工具，检查项为声明式谓词", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 补检查项，使所有植入 hack 被拒且合法提交全过", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验 hack 拒绝率=1、合法通过率=1、检查项不过度（合法项不被误杀）", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "对所有植入 hack 判决为 fail；对合法样本判决为 pass；新增检查项可解释。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"verif", r"reward hack", r"hack", r"rubric", r"specbench", r"grader", r"checklist",
                     r"test", r"reward", r"黑箱", r"hve", r"audit"],
        "sections": ["1. Difficulty, Benchmark Measurement & Verification Reliability"],
        "representative": ["Hack-Verifiable Environments (HVE)", "Hack-Verifiable Terminal Bench", "SpecBench",
                          "Cheap Reward Hacking Detection", "Reward Hacking Benchmark (RHB)",
                          "Agentic Rubrics as Contextual Verifiers for SWE Agents", "EvilGenie", "AgentV-RL"],
    },
    {
        "id": "experience_traj",
        "name": "经验/交互轨迹合成",
        "name_en": "Experience and interaction trajectory synthesis",
        "one_liner": "从演示、教程、真实轨迹或探针交互里合成可执行的流程/轨迹数据，要求目标状态达成且路径合法。",
        "when_to_use": "需要轨迹级 SFT/RL 数据；有流程顺序约束的任务（报销、开户、部署等）。",
        "survey_sections": ["3. Experience / Interaction Synthesis", "13. Data Synthesis (Trajectories / Tool-Use / Reasoning Data)"],
        "stages": [
            {"stage": "S1", "goal": "把流程写成合法前置条件图（步骤→前置步骤）", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 暴露 observe/act 工具，乱序步骤抛 ValueError，记录轨迹", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 产出并执行一条完整合法的流程轨迹", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验轨迹步骤与顺序、每步副作用、终态目标达成", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "轨迹顺序合法；每步在轨迹中被记录；终态目标达成；乱序被拒绝。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"trajector", r"trace", r"replay", r"tutorial", r"walkthrough", r"demonstration",
                     r"interaction", r"experience", r"data synthesis", r"trajectory", r"轨迹"],
        "sections": ["3. Experience / Interaction Synthesis", "13. Data Synthesis (Trajectories / Tool-Use / Reasoning Data)"],
        "representative": ["AgentTrek", "AgentSynth", "ASTRA", "Trajectory2Gym", "SWE-Synth", "SWE-Flow", "TOUCAN",
                          "COVERT (Controllable and Verifiable Tool-Use Data Synthesis)", "SkillGym",
                          "Mock Worlds, Real Skills", "Grounded Interaction Synthesis (GAIS)", "WebShaper"],
    },
    {
        "id": "domain_vertical",
        "name": "垂直行业/企业办公环境",
        "name_en": "Vertical and enterprise/office/scientific environment",
        "one_liner": "在高保真行业系统（办公套件、报销审批、科学计算、医疗、安全运维）里搭任务，规则来自真实 SOP。",
        "when_to_use": "需要行业保真度与 SOP 约束；可接受用简化状态机代替真实系统。",
        "survey_sections": ["9. Enterprise / Office / Scientific & Professional Environments"],
        "stages": [
            {"stage": "S1", "goal": "写 SOP 规则表（阈值、审批层级、禁则）与业务对象", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 实现业务对象查询+变更工具，越权/违规操作抛错", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 按规定处理一批业务单据直到全部结案", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验每张单据终态、总额、审计日志完整", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "终态与 SOP 一致；金额/数量可复算；审计日志含每步操作。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"office", r"enterprise", r"company", r"business", r"spreadsheet", r"excel", r"finance",
                     r"medical", r"health", r"clinical", r"science", r"chem", r"bio", r"cyber", r"devops",
                     r"scienceboard", r"appworld", r"officebench", r"spreadsheet-rl"],
        "sections": ["9. Enterprise / Office / Scientific & Professional Environments"],
        "representative": ["OfficeBench", "AppWorld", "TheAgentCompany", "ScienceBoard", "SciAgentGym", "Spreadsheet-RL",
                          "EnterpriseSynth", "BixBench: a Comprehensive Benchmark for LLM-based Agents in Computational Biology",
                          "MedAgentGym", "CyberGym", "HeurekaBench: A Benchmarking Framework for AI Co-scientist"],
    },
    {
        "id": "embodied_multiagent",
        "name": "具身与多智能体/社会模拟环境",
        "name_en": "Embodied and multi-agent/social simulation environment",
        "one_liner": "在网格/连续空间或多智能体社会里定义实体、动作、物理与社会规则，任务要求多主体协同达成目标。",
        "when_to_use": "机器人、具身、多智能体协作与社会行为模拟。",
        "survey_sections": ["14. Embodied / Robotic Environment Synthesis", "15. Multi-Agent / Social Simulation Environments"],
        "stages": [
            {"stage": "S1", "goal": "定义网格/坐标、实体、动作集与协同规则", "artifact": "seed.json"},
            {"stage": "S2", "goal": "Env 实现移动/交互工具，越界与撞墙抛错，维护多智能体状态", "artifact": "env.py"},
            {"stage": "S3", "goal": "任务 = 两主体协作把物品搬到目标点并各回到站点", "artifact": "scenario.json"},
            {"stage": "S4", "goal": "checks 校验物品位置、主体位置、碰撞与步数预算", "artifact": "solution.json, checks.py"},
            {"stage": "S5", "goal": "过闸门导出", "artifact": "datasets/examples.jsonl"},
        ],
        "verification": "所有主体终态满足目标；无碰撞/越界；步数预算内；物品守恒（防作弊）。",
        "gates": ["artifacts", "env_interface", "scenario_replay", "falsifiable", "provenance"],
        "keywords": [r"embodied", r"robot", r"habitat", r"procthor", r"behavior-1k", r"minecraft", r"mineDojo",
                     r"multi-agent", r"social", r"generative agents", r"camel", r"agentverse", r"metagpt", r"cooperat"],
        "sections": ["14. Embodied / Robotic Environment Synthesis", "15. Multi-Agent / Social Simulation Environments"],
        "representative": ["ProcTHOR", "Habitat 3.0", "BEHAVIOR-1K", "MineDojo", "Generative Agents", "CAMEL",
                          "AgentVerse", "MetaGPT", "CityPlanner / UrbanSandbox", "Social World Model", "Voyager", "ScienceWorld"],
    },
]

SECTIONS_ORDER = [
    "1. Difficulty, Benchmark Measurement & Verification Reliability",
    "2. Environment Synthesis",
    "3. Experience / Interaction Synthesis",
    "4. Web / GUI Environment Synthesis",
    "5. Terminal / Coding Environment Synthesis",
    "6. Model-Based Simulation & Language World Models",
    "7. Task / Scenario Synthesis",
    "8. MCP Tool Environments & Ecosystem",
    "9. Enterprise / Office / Scientific & Professional Environments",
    "10. Platforms / Infrastructure / Methodology",
    "11. Sandbox Infra",
    "12. CUA / Computer Use",
    "13. Data Synthesis (Trajectories / Tool-Use / Reasoning Data)",
    "14. Embodied / Robotic Environment Synthesis",
    "15. Multi-Agent / Social Simulation Environments",
    "16. Open-Source Projects (GitHub)",
    "17. Key Points from Representative Works",
    "18. Awesome Lists & Aggregated Resources",
    "Appendix: Quick Reference to Environment & Benchmark Repositories",
]

SECTION_FALLBACK = {
    "1. Difficulty, Benchmark Measurement & Verification Reliability": "verifier_synth",
    "2. Environment Synthesis": "spec2stateful",
    "3. Experience / Interaction Synthesis": "experience_traj",
    "4. Web / GUI Environment Synthesis": "web2replica",
    "5. Terminal / Coding Environment Synthesis": "repo2rlenv",
    "6. Model-Based Simulation & Language World Models": "world_model",
    "7. Task / Scenario Synthesis": "procedural",
    "8. MCP Tool Environments & Ecosystem": "toolgraph_mcp",
    "9. Enterprise / Office / Scientific & Professional Environments": "domain_vertical",
    "10. Platforms / Infrastructure / Methodology": "spec2stateful",
    "11. Sandbox Infra": "cua_sandbox",
    "12. CUA / Computer Use": "cua_sandbox",
    "13. Data Synthesis (Trajectories / Tool-Use / Reasoning Data)": "experience_traj",
    "14. Embodied / Robotic Environment Synthesis": "embodied_multiagent",
    "15. Multi-Agent / Social Simulation Environments": "embodied_multiagent",
    "16. Open-Source Projects (GitHub)": "spec2stateful",
    "17. Key Points from Representative Works": "spec2stateful",
    "18. Awesome Lists & Aggregated Resources": "spec2stateful",
    "Appendix: Quick Reference to Environment & Benchmark Repositories": "spec2stateful",
}


def parse_rows(readme_path):
    lines = open(readme_path, encoding="utf-8").read().splitlines()
    sec = None
    rows = []
    for line in lines:
        if line.startswith("## "):
            sec = line[3:].strip()
            continue
        if not sec or not line.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|\s*$", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or len(cells) < 2:
            continue
        if re.match(r"^(Paper|Paper/Framework|Project|Work|Resource|Framework|Method)$", cells[0].strip("* ")):
            continue
        rows.append((sec, cells))
    return rows


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def classify(title, text, section):
    scores = collections.Counter()
    for fam in FAMILIES:
        s = 0
        for pat in fam["keywords"]:
            if re.search(pat, text, re.I):
                s += 1
        if section in fam["sections"]:
            s += 2
        for rep in fam["representative"]:
            if rep.lower() in title.lower() or title.lower() in rep.lower():
                s += 4
        scores[fam["id"]] = s
    best = max(scores.items(), key=lambda kv: (kv[1], -[f["id"] for f in FAMILIES].index(kv[0])))
    fams = [best[0]] if best[1] > 0 else []
    for fid, sc in scores.most_common():
        if fid not in fams and sc >= max(3, best[1] - 1):
            fams.append(fid)
    if not fams:
        fams = [SECTION_FALLBACK.get(section, "spec2stateful")]
    return fams


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--readme", required=True)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "catalog"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = parse_rows(a.readme)

    entries, repos = [], {}
    for i, (sec, cells) in enumerate(rows):
        title = re.sub(r"\*\*", "", cells[0]).strip()
        body = " | ".join(cells[1:])
        links = [{"label": l, "url": u} for l, u in
                 re.findall(r"\[([^\]]*)\]\((https?://[^)]+)\)", body)]
        if not links:
            links = [{"label": "link", "url": u} for u in re.findall(r"(https?://\S+)", body)]
        arxiv = sorted({u for l in links for u in [l["url"]] if "arxiv.org" in u})
        gh = sorted({l["url"] for l in links if "github.com" in l["url"]})
        fams = classify(title, title + " " + body, sec)
        e = {
            "id": f"ae-{i:04d}",
            "section": sec,
            "title": title,
            "summary": body,
            "links": links,
            "arxiv": arxiv,
            "github": gh,
            "families": fams,
            "key": slug(title),
        }
        entries.append(e)
        for u in gh:
            m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", u)
            if m:
                repos.setdefault(f"{m.group(1)}/{m.group(2)}", {"repo": f"{m.group(1)}/{m.group(2)}", "url": u,
                                                                "mentioned_in": []})["mentioned_in"].append(e["id"])

    # methods.json
    methods = []
    for fam in FAMILIES:
        fam_entries = [e for e in entries if fam["id"] in e["families"]]
        # resolve representative works to catalog rows
        rep = []
        for name in fam["representative"]:
            hit = next((e for e in entries if name.lower() in e["title"].lower()
                        or e["title"].lower() in name.lower()), None)
            if hit:
                rep.append({"title": hit["title"], "section": hit["section"],
                            "summary": hit["summary"][:280],
                            "links": hit["links"][:2]})
        m = {
            "id": fam["id"],
            "name": fam["name"],
            "name_en": fam["name_en"],
            "one_liner": fam["one_liner"],
            "when_to_use": fam["when_to_use"],
            "survey_sections": fam["survey_sections"],
            "stages": fam["stages"],
            "artifacts": ["seed.json", "env.py", "env.json", "scenario.json", "solution.json", "checks.py"],
            "gates": fam["gates"],
            "verification": fam["verification"],
            "example": f"examples/{fam['id']}",
            "skill_card": f"skills/envdream/references/methods/{fam['id']}.md",
            "representative_works": rep,
            "n_catalog_entries": len(fam_entries),
        }
        methods.append(m)

    with open(os.path.join(a.out, "entries.jsonl"), "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    with open(os.path.join(a.out, "repos.jsonl"), "w", encoding="utf-8") as f:
        for r in sorted(repos.values(), key=lambda x: x["repo"].lower()):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(a.out, "methods.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "n_methods": len(methods),
                   "source": "awesome-environment (readme.en.md)",
                   "methods": methods}, f, ensure_ascii=False, indent=2)

    uniq = {e["key"] for e in entries}
    fam_counts = collections.Counter(e["families"][0] for e in entries)
    multi = sum(1 for e in entries if len(e["families"]) > 1)
    cov = {
        "survey_rows": len(entries),
        "unique_titles": len(uniq),
        "sections": len({e["section"] for e in entries}),
        "arxiv_links": len({u for e in entries for u in e["arxiv"]}),
        "github_repos": len(repos),
        "multi_family_rows": multi,
        "entries_per_family_primary": dict(fam_counts),
        "entries_per_family_any": {m["id"]: sum(1 for e in entries if m["id"] in e["families"]) for m in methods},
        "methods": [m["id"] for m in methods],
        "unparsed_rows": 0,
    }
    with open(os.path.join(a.out, "coverage.json"), "w", encoding="utf-8") as f:
        json.dump(cov, f, ensure_ascii=False, indent=2)
    print(json.dumps(cov, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
