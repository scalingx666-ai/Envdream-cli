# 生命科学 20 个 RL Env Harbor 包验证

- 任务数：20，全部通过：True
- 导出数据集：datasets/life-science-20.jsonl（20 条）

| task | method | 工具 | checks | 参考解步数 | Harbor 回放 初始→参考解 | 状态 |
|---|---|---:|---:|---:|---|---|
| ls01-cell-qc | domain_vertical | 4 | 5 | 2 | 0.0000 → 1.0000 | PASS |
| ls02-cell-annotation | domain_vertical | 4 | 4 | 5 | 0.0000 → 1.0000 | PASS |
| ls03-perturbation-de | domain_vertical | 4 | 5 | 7 | 0.0000 → 1.0000 | PASS |
| ls04-cell-cycle | domain_vertical | 4 | 4 | 6 | 0.0000 → 1.0000 | PASS |
| ls05-variant-filter | verifier_synth | 4 | 5 | 4 | 0.0000 → 1.0000 | PASS |
| ls06-fastq-qc | experience_traj | 3 | 5 | 5 | 0.0000 → 1.0000 | PASS |
| ls07-panel-difficulty | difficulty_adapt | 3 | 5 | 4 | 0.0000 → 1.0000 | PASS |
| ls08-microscope-control | world_model | 2 | 4 | 4 | 0.0000 → 1.0000 | PASS |
| ls09-assay-toolchain | toolgraph_mcp | 3 | 5 | 9 | 0.0000 → 1.0000 | PASS |
| ls10-trial-randomization | procedural | 3 | 4 | 3 | 0.0000 → 1.0000 | PASS |
| ls11-dose-selfplay | selfplay | 4 | 5 | 6 | 0.0000 → 1.0000 | PASS |
| ls12-lab-critical-triage | domain_vertical | 3 | 5 | 6 | 0.0000 → 1.0000 | PASS |
| ls13-trial-eligibility | spec2stateful | 3 | 5 | 7 | 0.0000 → 1.0000 | PASS |
| ls14-med-interaction | spec2stateful | 3 | 5 | 4 | 0.0000 → 1.0000 | PASS |
| ls15-docking-rank | domain_vertical | 4 | 5 | 5 | 0.0000 → 1.0000 | PASS |
| ls16-protein-domain | domain_vertical | 4 | 4 | 4 | 0.0000 → 1.0000 | PASS |
| ls17-icu-vitals | world_model | 2 | 5 | 2 | 0.0000 → 1.0000 | PASS |
| ls18-flow-gating | experience_traj | 3 | 5 | 5 | 0.0000 → 1.0000 | PASS |
| ls19-bioimage-seg | domain_vertical | 4 | 5 | 5 | 0.0000 → 1.0000 | PASS |
| ls20-cohort-qc | domain_vertical | 4 | 5 | 9 | 0.0000 → 1.0000 | PASS |
