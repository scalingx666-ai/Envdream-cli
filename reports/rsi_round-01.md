# RSI 第 1 轮（Recursive Self-Improvement）

- 审计环境数：20；平均分：58.8（上一轮：—）
- 判定分布：needs_revision=17，pass=1，reject=2
- flags 频次：no_data_source=20，hardcoded_entity_ids_in_checks=19，redundant_solution_steps=6，vacuous_check_on_empty_state=5

## 本轮新学到的生成约束（注入下一轮 seed / 生成者提示）
- checks 禁止用字面量实体 id（C1/P1/S1…）逐条比对，必须写 _helper 从 state 重算
- env.json 必须声明 data_source{dataset, accession, metric}，初始状态数值须来自真实实测数据（实体≥15、数值字段≥25、去重值≥10）
- solution 每步都必须不可省略：删掉任意一步后终态不得全绿
- 每条 check 对空 state {} 必须返回 False 且不抛异常（用 bool(state.get(...)) 守卫）

## 本轮自动追加的算子（pipelines/env-quality.json）
- {"name": "filter_flags_absent", "banned": ["redundant_solution_steps"]}
- {"name": "filter_flags_absent", "banned": ["vacuous_check_on_empty_state"]}

## 下一轮生成指令

- 生成者（envdream-<method>）在写新环境时必须满足上面全部约束；
- 检查者（envdream-checker）用 quality_review 逐条复核，verdict=pass 才能 export；
- 重新运行 tools/review_examples.py 与 tools/rsi_loop.py --once 观察均分与 flags 是否下降。
