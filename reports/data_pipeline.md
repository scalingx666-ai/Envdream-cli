# 数据算子流水线（DataJuicer-style ops on environment records）

- 输入：20 条（examples/ls* 的 review 结果）
- 配置：/run/csi/mount-root/nas/eab0d61a99b6696edb3d2aff87b585e8/envdream-cli/pipelines/env-quality.json
- 输出：datasets/curated.jsonl（0 条）

| op | kind | total | kept | removed | time_ms |
|---|---|---:|---:|---:|---:|
| mapper_default_fields | mapper | 20 | 20 | 0 | 0.02 |
| mapper_add_domain_tag | mapper | 20 | 20 | 0 | 0.01 |
| dedup_by_task_signature | deduplicator | 20 | 20 | 0 | 0.34 |
| filter_has_data_source | filter | 20 | 0 | 20 | 0.01 |
| filter_min_entities | filter | 0 | 0 | 0 | 0.00 |
| filter_min_checks | filter | 0 | 0 | 0 | 0.00 |
| filter_max_literal_ids | filter | 0 | 0 | 0 | 0.00 |
| filter_min_sensitivity | filter | 0 | 0 | 0 | 0.00 |
| filter_flags_absent | filter | 0 | 0 | 0 | 0.00 |
| filter_min_score | filter | 0 | 0 | 0 | 0.00 |
| mapper_add_curation_stamp | mapper | 0 | 0 | 0 | 0.00 |
| select_topk | selector | 0 | 0 | 0 | 0.01 |

**被丢弃**：ls01-cell-qc, ls02-cell-annotation, ls03-perturbation-de, ls04-cell-cycle, ls05-variant-filter, ls06-fastq-qc, ls07-panel-difficulty, ls08-microscope-control, ls09-assay-toolchain, ls10-trial-randomization, ls11-dose-selfplay, ls12-lab-critical-triage, ls13-trial-eligibility, ls14-med-interaction, ls15-docking-rank, ls16-protein-domain, ls17-icu-vitals, ls18-flow-gating, ls19-bioimage-seg, ls20-cohort-qc
