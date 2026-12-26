# 小红书宣传文案 · Envdream-cli（v1）

> 说明：本机未配置红狐 API key，无法拉取实时热榜/对标笔记数据；以下按通用爆款结构（痛点钩子 → 反常识 → 清单干货 → 可复现证据 → 收藏/评论CTA）撰写，未编造参考笔记或数据。发布前请按当前账号数据再微调。

## 推荐标题（5 选 1）

1. **把 755 篇环境合成论文，压成 14 个能跑的 MCP 工具｜开源**
2. **一句话需求 → 4 个 Harbor 环境任务：我把"造环境"做成了流水线**
3. **Agent 没环境练？我开源了一个"环境合成 CLI"，14 种方法自动路由**
4. **从一句话到可验收环境：自动路由 + 五道闸门 + Harbor 打包，全开源**
5. **别再手搓环境了：EnvDream CLI 让 14 种合成方法变成工具调用**

## 正文（主推版，约 900 字）

做 agent 训练最贵的不是算力，是**环境**。
写一个能验收的任务环境，动辄半天；论文里的方法又散在 755 篇里，看完还是不知道从哪儿下手。

所以我把 awesome-environment 里所有**环境合成方法**做了一次抽象：
**14 个方法族 × 1 个 MCP server × 1 个 skill**，全开源 👇

📦 **EnvDream CLI / Envdream-cli**（Python stdlib，零依赖）

• 目录：755 行作品 → 690 个唯一作品 → 590+ arXiv、131 个 GitHub 仓库
• 方法族：规格→有状态环境 / 代码库→RL 环境 / 网站副本 / 桌面沙箱 / 任务递归演化 / 世界模型 / 工具依赖图 / 程序化生成 / 自博弈 / 难度自适应 / 验证器合成 / 轨迹合成 / 行业 SOP / 具身多智能体
• MCP 14 个工具：`route_intent`（自动路由）、`plan_batch`（批量计划）、`validate_env`、`validate_scenario`、`gate_report`、`export_record`、`export_harbor`…

✨ **它怎么工作（一句话版）**
你说需求 → 自动路由到方法族 + 拆任务 → 每个任务生成 5 个文件 → 过 **5 道闸门**（接口 / 回放 / 可证伪 / 来源）→ 导出 JSONL 或 **Harbor 任务包**。

🔥 **实测，不是 PPT**
1) 输入一句：「我想合成生命科学领域的细胞层面的，四个环境题目，harbor 格式的」
   → 路由到 `domain_vertical`，拆出 20 个生命科学任务：RNA-seq 质控 / marker 注释 / 扰动差异表达 / 细胞周期分期
   → 每个环境 4 个工具、4–5 个 check，全部过闸门
   → `export_harbor` 打包出 4 个 Harbor 任务（instruction.md + task.toml + environment/ + tests/）
   → 本地回放：初始状态 reward **0.0000**，按参考解走完 envctl 后 **1.0000**，5/5 全绿
2) 真模型链路也跑过：火山方舟 DeepSeek 1214 + MiniMax Code CLI，7.6 分钟自动写完一个图书馆借阅环境并调 MCP 校验导出

📌 **为什么值得收藏**
• 14 个方法族的配方、目录条目、Gates 全部可查，不是黑盒
• 「可证伪」闸门：参考解的每一个真前缀都必须让至少一条 check 为假——随便写 checks 过不了
• Harbor 包与 benchmark 规范对齐（`schema_version = "1.4"`），可接现有评测/训练管线
• 记录可复现：`datasets/examples.jsonl` 14 条 + `cell-envs-4.jsonl` 4 条 + 1 条真实模型记录

⚠️ 诚实提醒：分类是关键词+章节投票的启发式；20 个生命科学环境是围绕路由 seed 实现的真实环境；抽象是"族级"而非"逐篇 755 套代码"；Harbor 包本地用无 Docker 回放验证，镜像构建还没在真集群跑。

🔗 仓库：github.com/scalingx666-ai/Envdream-cli
同系列：FVCB · Frontier Life Science 1.0（"Can Frontier Agent Harnesses Post-Train Virtual Cell Models?"）

👇 想哪块专题展开？①自动路由怎么打分 ②Harbor 包长什么样 ③用 DeepSeek 1214 真跑一轮的踩坑

## 备选短文案（适合图文/清单流）

**标题：Agent 训练缺环境？755 篇论文压成 14 个工具**
正文：
- 755 行目录 → 14 方法族 → 1 个 MCP server（14 工具）→ 1 个 skill
- 一句话需求自动路由：领域识别 + 方法打分 + 拆 N 个任务
- 五道闸门：接口 / 回放 / 可证伪 / 来源 / 产物
- 导出：JSONL 或 Harbor 任务包（instruction + task.toml + environment + tests）
- 实测：20 个生命科学环境全绿；真模型（DeepSeek 1214）7.6 分钟跑通一条完整合成
仓库：github.com/scalingx666-ai/Envdream-cli

## 标签

#Agent #AI训练 #环境合成 #MCP #Skill #Harness #开源项目 #大模型 #Benchmark #生命科学 #计算生物学 #开源

## 爆款公式说明（通用结构，非平台数据）

- 标题：数字对比（755→14）+ 结果承诺（一句话→4 个任务）+ 身份（开源）
- 正文钩子：先讲"最贵的是环境"→ 再给可验证的事实链 → 最后给"诚实提醒"提升可信度
- 收藏点：清单化（14 方法族、5 道闸门、实测 0→1 数字）+ 可复现仓库路径
- CTA：给三个后续选题让评论区选，降低互动门槛

## 配图建议（4–6 张）

1. 封面大字：755 篇论文 → 14 个 MCP 工具，一句话造出 Harbor 环境
2. 14 方法族表格截图（README 方法族表）
3. 路由输出：`domain=life_science_cell · primary=domain_vertical · 4 tasks`
4. Harbor 目录树 + `reward 0.0000 → 1.0000` 验证表
5. 「可证伪」闸门示意：5 个真前缀至少一条 check 为假
6. 仓库首页截图 + star 引导

## 发布注意

- 避免"最强/第一/保证收益"等绝对化表述；数字均来自仓库实测，可附截图
- 不声称"755 篇全部复现"：写清"族级抽象 + 代表工作"
- 如需引用实时热榜数据，需先配置红狐 API key 再校验后再引用
