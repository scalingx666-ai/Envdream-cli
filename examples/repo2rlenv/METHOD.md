# Method card: 代码库→可执行 RL 环境 (repo2rlenv)

> 以真实仓库/PR/commit/科学代码为唯一任务信号，抽环境镜像+任务+参考解+verifier，产出可执行 RL 环境或 Harbor 任务包。

## Stages
- **S1** 选定仓库/提交，抽出可复现的初始状态（文件树 + 依赖 + 测试命令） → `seed.json`
- **S2** 把文件树建模为 state（读/写/测试工具），测试执行器保持确定性 → `env.py`
- **S3** 任务 = 让既有测试转绿且不得改测试文件 → `scenario.json`
- **S4** 参考解 = 最小修复补丁；checks 校验测试通过与测试文件未被篡改 → `solution.json, checks.py`
- **S5** 过闸门导出（可选再打成 Harbor task 包） → `datasets/examples.jsonl`

## Verification
测试从红转绿；测试文件哈希不变（防作弊）；解决方案不依赖硬编码常量。

## Required artifacts
`seed.json`, `env.py`, `env.json`, `scenario.json`, `solution.json`, `checks.py`

## Gates
`artifacts`, `env_interface`, `scenario_replay`, `falsifiable`, `provenance`

## Representative works (from awesome-environment)
- Repo2RLEnv https://github.com/huggingface/Repo2RLEnv
- CodeMidas https://arxiv.org/abs/2609.22068
- POSEIDON https://arxiv.org/abs/2610.32448
- SWE-smith https://arxiv.org/abs/2504.21798
- R2E-Gym / AgentGym https://arxiv.org/abs/2504.07164
- Repo2Run https://arxiv.org/abs/2502.13681
- SWE-Factory https://arxiv.org/abs/2506.10954
- Graph-Guided Repository Environment Construction https://arxiv.org/abs/2609.33429

## Skill card
`skills/envdream/references/methods/repo2rlenv.md`
