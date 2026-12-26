# 小红书宣传文案 · Envdream-cli（v3 · 短版）

> 未配红狐 API key，未拉实时热榜；按通用结构撰写，未编造参考笔记。

## 标题（4 选 1）

1. 一句话，造出生命科学 RL 环境｜开源
2. 我把 755 条环境合成文献，压成了 14 个方法族
3. Agent 缺环境练？开源一套「造环境」工具链
4. 自动路由 + 五道闸门 + Harbor 打包，全开源

## 正文（短版，约 280 字）

做 Agent 训练最贵的不是算力，是**环境**。

我把 755 条环境合成文献压成 14 个方法族，做成一套开源工具链：

一句话需求 → 自动路由到方法族 → 按方法 skill 写环境 → 过 5 道闸门（产物 / 接口 / 回放 / 可证伪 / 来源）→ 导出 Harbor 任务包。

• 15 个 skill：1 个路由 + 14 个方法，每个只讲一种方法
• 每个方法绑一个 MCP（envdream-<method>），带配方 / 知识 / 示例
• 不绑 Agent：MCP + ACP 通用（mcode / Claude Code / Codex / Gemini / Cursor）
• 生命科学全领域已实测：单细胞、基因组、蛋白、对接、临床、ICU —— 全部过闸门，Harbor 回放 0 → 1

⚠️ 分类为启发式；环境是按 seed 实现的真实可执行环境；Harbor 用无 Docker 回放校验。

🔗 github.com/scalingx666-ai/Envdream-cli

## 极短版（评论区 / 朋友圈）

一句话 → 自动路由 → 方法 skill/MCP → 五道闸门 → Harbor 任务包。14 个方法族、15 个 skill、MCP+ACP 通用，生命科学环境全量实测。开源：github.com/scalingx666-ai/Envdream-cli

## 标签

#Agent #AI训练 #环境合成 #MCP #Skill #开源项目 #大模型 #Benchmark #生命科学

## 配图

1. 封面：新版海报（一句话，造出生命科学 RL 环境）
2. 14 方法族 × 15 skill 表（README 截图）
3. Harbor 目录树 + reward 0.0000 → 1.0000

## 发布注意

- 避免“最强 / 第一”等绝对化表述；数字均来自仓库实测
- 不把“合成多少个”当卖点；不声称“755 篇全部复现”
