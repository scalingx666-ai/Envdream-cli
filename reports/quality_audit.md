# 环境质量审计（envdream-checker）

- 审计数：20；平均分：58.8 / 100
- 判定分布：needs_revision=17，pass=1，reject=2
- 五维均分：realism=0.4，interaction=18.5，verifier=17.2，anticheat=9.8，falsifiable=12.9
- 高频问题：no_data_source=20，hardcoded_entity_ids_in_checks=19，redundant_solution_steps=6，vacuous_check_on_empty_state=5

| task | 分数 | 判定 | realism | interaction | verifier | anticheat | falsifiable | entities | data_source | literal_ids | 问题 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| ls01-cell-qc | 59 | needs_revision | 0 | 12 | 17 | 15 | 15 | 6 | no | 10 | hardcoded_entity_ids_in_checks, no_data_source |
| ls02-cell-annotation | 75 | pass | 8 | 20 | 17 | 15 | 15 | 5 | no | 14 | hardcoded_entity_ids_in_checks, no_data_source |
| ls03-perturbation-de | 50 | needs_revision | 0 | 20 | 17 | 5 | 8 | 6 | no | 9 | vacuous_check_on_empty_state, hardcoded_entity_ids_in_checks, redundant_solution_steps, no_data_source |
| ls04-cell-cycle | 67 | needs_revision | 0 | 20 | 17 | 15 | 15 | 5 | no | 8 | hardcoded_entity_ids_in_checks, no_data_source |
| ls05-variant-filter | 57 | needs_revision | 0 | 20 | 17 | 5 | 15 | 5 | no | 8 | vacuous_check_on_empty_state, hardcoded_entity_ids_in_checks, no_data_source |
| ls06-fastq-qc | 52 | needs_revision | 0 | 20 | 17 | 0 | 15 | 5 | no | 7 | vacuous_check_on_empty_state, hardcoded_entity_ids_in_checks, no_data_source |
| ls07-panel-difficulty | 49 | reject | 0 | 20 | 21 | 0 | 8 | 2 | no | 1 | redundant_solution_steps, no_data_source |
| ls08-microscope-control | 55 | needs_revision | 0 | 13 | 17 | 10 | 15 | 3 | no | 2 | hardcoded_entity_ids_in_checks, no_data_source |
| ls09-assay-toolchain | 67 | needs_revision | 0 | 20 | 17 | 15 | 15 | 4 | no | 10 | hardcoded_entity_ids_in_checks, no_data_source |
| ls10-trial-randomization | 67 | needs_revision | 0 | 20 | 17 | 15 | 15 | 0 | no | 3 | hardcoded_entity_ids_in_checks, no_data_source |
| ls11-dose-selfplay | 52 | needs_revision | 0 | 20 | 17 | 0 | 15 | 0 | no | 2 | vacuous_check_on_empty_state, hardcoded_entity_ids_in_checks, no_data_source |
| ls12-lab-critical-triage | 67 | needs_revision | 0 | 20 | 17 | 15 | 15 | 4 | no | 6 | hardcoded_entity_ids_in_checks, no_data_source |
| ls13-trial-eligibility | 57 | needs_revision | 0 | 20 | 17 | 5 | 15 | 5 | no | 7 | hardcoded_entity_ids_in_checks, no_data_source |
| ls14-med-interaction | 60 | needs_revision | 0 | 20 | 17 | 15 | 8 | 3 | no | 6 | hardcoded_entity_ids_in_checks, redundant_solution_steps, no_data_source |
| ls15-docking-rank | 60 | needs_revision | 0 | 20 | 17 | 15 | 8 | 5 | no | 9 | hardcoded_entity_ids_in_checks, redundant_solution_steps, no_data_source |
| ls16-protein-domain | 67 | needs_revision | 0 | 20 | 17 | 15 | 15 | 4 | no | 8 | hardcoded_entity_ids_in_checks, no_data_source |
| ls17-icu-vitals | 47 | reject | 0 | 5 | 17 | 10 | 15 | 4 | no | 2 | hardcoded_entity_ids_in_checks, no_data_source |
| ls18-flow-gating | 52 | needs_revision | 0 | 20 | 17 | 0 | 15 | 5 | no | 7 | vacuous_check_on_empty_state, hardcoded_entity_ids_in_checks, no_data_source |
| ls19-bioimage-seg | 60 | needs_revision | 0 | 20 | 17 | 15 | 8 | 5 | no | 9 | hardcoded_entity_ids_in_checks, redundant_solution_steps, no_data_source |
| ls20-cohort-qc | 55 | needs_revision | 0 | 20 | 17 | 10 | 8 | 5 | no | 8 | hardcoded_entity_ids_in_checks, redundant_solution_steps, no_data_source |
