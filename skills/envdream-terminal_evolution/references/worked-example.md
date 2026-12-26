# 参考示例：terminal_evolution

## env.json

```json
{
  "env_id": "csv_task_evolution",
  "method_id": "terminal_evolution",
  "topic": "CSV 解析任务 v1→v2 递归演化",
  "description": "任务演化环境：add_requirement 加需求+测试、submit_solution 跑 verifier、evolve 要求 verifier 变更严且旧解被拒。state 版本号单调增。",
  "class_name": "Env",
  "tools": [
    "add_requirement",
    "evolve",
    "get_task",
    "submit_solution"
  ],
  "state_keys": [
    "history",
    "submissions",
    "task",
    "verifier"
  ],
  "provenance": [
    {
      "name": "awesome-environment (任务递归演化/加难)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "RST (Recursive Synthetic Terminal Tasks)",
      "url": "https://arxiv.org/abs/2608.05466"
    },
    {
      "name": "GEvol: Graph-Guided Benchmark Evolution for Terminal Agents",
      "url": "https://arxiv.org/abs/2612.29820"
    },
    {
      "name": "BenchEvolver: Frontier Task Synthesis via Solution-Centric Evolution",
      "url": "https://arxiv.org/abs/2606.01286"
    },
    {
      "name": "SkillSynth（Toward Scalable Terminal Task Synthesis via Skill Graphs）",
      "url": "https://arxiv.org/abs/2604.25727"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "把仓库里的 CSV 解析任务从 version 1 演化到 version 2：新增需求 quoted_fields（引号包裹的字段内部可以含逗号，不能被简单 split 切开），并附带一条可执行测试 t2（输入 name,city / \"Ada,Lovelace\",London，期望 [{name: Ada,Lovelace, city: London}]）；提交一个能同时通过 t1 与 t2 的新解法 v2，然后执行 evolve() 升到 version 2。",
  "initial_state": {
    "task": {
      "version": 1,
      "requirements": [
        {
          "id": "basic_rows",
          "text": "parse plain comma-separated rows into list of dicts"
        }
      ],
      "tests": [
        {
          "id": "t1",
          "input": "name,city\nAda,London\nBob,Paris\n",
          "expected": [
            {
              "name": "Ada",
              "city": "London"
            },
            {
              "name": "Bob",
              "city": "Paris"
            }
          ]
        }
      ]
    },
    "verifier": {
      "test_ids": [
        "t1"
      ]
    },
    "submissions": {
      "v1": {
        "code": "def parse_csv(text):\n    lines = [l for l in text.strip().split(chr(10)) if l]\n    header = lines[0].split(chr(44))\n    return [dict(zip(header, l.split(chr(44)))) for l in lines[1:]]\n",
        "result": {
          "passed": [
            "t1"
          ],
          "failed": []
        }
      }
    },
    "history": [
      {
        "op": "seed_loaded",
        "version": 1
      }
    ]
  }
}
```

## solution.json

```json
[
  {
    "tool": "add_requirement",
    "args": {
      "req_id": "quoted_fields",
      "text": "quoted fields may contain commas and must not be split by a naive comma split",
      "test": {
        "id": "t2",
        "input": "name,city\n\"Ada,Lovelace\",London\n",
        "expected": [
          {
            "name": "Ada,Lovelace",
            "city": "London"
          }
        ]
      }
    }
  },
  {
    "tool": "submit_solution",
    "args": {
      "name": "v2",
      "code": "import csv, io\n\n\ndef parse_csv(text):\n    return [dict(row) for row in csv.DictReader(io.StringIO(text))]\n"
    }
  },
  {
    "tool": "evolve",
    "args": {}
  }
]
```

## env.py

```python
"""terminal_evolution example: evolve a CSV-parser task from v1 to v2 with a stricter verifier.

State: task{version, requirements[], tests[]}, verifier{test_ids[]}, submissions{name:{code,result}},
history[]. Tools: get_task, add_requirement, submit_solution, evolve.
Rules enforced by evolve(): the verifier must have grown, a submission must pass every current test,
and an older submission must fail at least one of them (difficulty really increased).
"""
import copy

SEED_TESTS = [
    {"id": "t1", "input": "name,city\nAda,London\nBob,Paris\n",
     "expected": [{"name": "Ada", "city": "London"}, {"name": "Bob", "city": "Paris"}]},
]
V1_CODE = (
    "def parse_csv(text):\n"
    "    lines = [l for l in text.strip().split(chr(10)) if l]\n"
    "    header = lines[0].split(chr(44))\n"
    "    return [dict(zip(header, l.split(chr(44)))) for l in lines[1:]]\n"
)


def _eval_parser(code, text):
    ns = {}
    exec(compile(code, "submission.py", "exec"), ns)
    fn = ns.get("parse_csv")
    if not callable(fn):
        raise ValueError("submission must define parse_csv(text)")
    return fn(text)


def _run_submission(code, tests):
    passed, failed = [], []
    for t in tests:
        try:
            ok = _eval_parser(code, t["input"]) == t["expected"]
        except Exception:  # noqa: BLE001
            ok = False
        (passed if ok else failed).append(t["id"])
    return {"passed": passed, "failed": failed}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {
                "task": {"version": 1,
                         "requirements": [{"id": "basic_rows",
                                           "text": "parse plain comma-separated rows into list of dicts"}],
                         "tests": copy.deepcopy(SEED_TESTS)},
                "verifier": {"test_ids": ["t1"]},
                "submissions": {"v1": {"code": V1_CODE,
                                       "result": {"passed": ["t1"], "failed": []}}},
                "history": [],
            }
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("history", [])

    def get_state(self):
        """Return a deep copy of the task evolution state."""
        return copy.deepcopy(self.state)

    def get_task(self):
        """Return the current task version, requirements and test ids."""
        return {"version": self.state["task"]["version"],
                "requirements": copy.deepcopy(self.state["task"]["requirements"]),
                "tests": [t["id"] for t in self.state["task"]["tests"]],
                "verifier": list(self.state["verifier"]["test_ids"])}

    def add_requirement(self, req_id, text, test):
        """Append a requirement with a matching executable test case to task and verifier."""
        if not req_id or not text:
            raise ValueError("req_id and text are required")
        if any(r["id"] == req_id for r in self.state["task"]["requirements"]):
            raise ValueError("duplicate requirement id: %s" % req_id)
        if not isinstance(test, dict) or {"id", "input", "expected"} - set(test):
            raise ValueError("test must be {id, input, expected}")
        if test["id"] in self.state["verifier"]["test_ids"]:
            raise ValueError("duplicate test id: %s" % test["id"])
        self.state["task"]["requirements"].append({"id": req_id, "text": text})
        self.state["task"]["tests"].append(copy.deepcopy(test))
        self.state["verifier"]["test_ids"].append(test["id"])
        self.state["history"].append({"op": "add_requirement", "id": req_id, "test": test["id"]})
        return {"requirements": len(self.state["task"]["requirements"]),
                "verifier_tests": list(self.state["verifier"]["test_ids"])}

    def submit_solution(self, name, code):
        """Run a candidate solution against every test in the current verifier."""
        if not name or not code:
            raise ValueError("name and code are required")
        if name in self.state["submissions"]:
            raise ValueError("submission already exists: %s" % name)
        ids = self.state["verifier"]["test_ids"]
        tests = [t for t in self.state["task"]["tests"] if t["id"] in ids]
        res = _run_submission(code, tests)
        self.state["submissions"][name] = {"code": code, "result": res}
        self.state["history"].append({"op": "submit_solution", "name": name,
                                      "passed": res["passed"], "failed": res["failed"]})
        return {"name": name, "result": res}

    def evolve(self):
        """Bump the task version once the verifier is strictly harder and a submission passes it."""
        v = self.state["task"]["version"]
        ids = self.state["verifier"]["test_ids"]
        if len(ids) < 2:
            raise ValueError("verifier must have at least 2 tests before evolving")
        tests = [t for t in self.state["task"]["tests"] if t["id"] in ids]
        passing, failing = [], []
        for name, sub in self.state["submissions"].items():
            res = _run_submission(sub["code"], tests)
            (passing if not res["failed"] else failing).append(name)
        if not passing:
            raise ValueError("no submission passes the current verifier; cannot evolve")
        if not failing:
            raise ValueError("no older submission is rejected by the current verifier; difficulty did not increase")
        self.state["task"]["version"] = v + 1
        self.state["history"].append({"op": "evolve", "from": v, "to": v + 1,
                                      "passing": sorted(passing), "failing": sorted(failing)})
        return {"version": v + 1, "passing": sorted(passing), "failing": sorted(failing)}
```

## checks.py

```python
"""Checks for terminal_evolution: v2 exists, new verifier rejects v1 and accepts v2."""


def _eval_parser(code, text):
    ns = {}
    exec(compile(code, "submission.py", "exec"), ns)
    fn = ns.get("parse_csv")
    if not callable(fn):
        raise ValueError("submission must define parse_csv(text)")
    return fn(text)


def _passes(code, test):
    try:
        return _eval_parser(code, test["input"]) == test["expected"]
    except Exception:  # noqa: BLE001
        return False


def check_version_evolved(state):
    """任务版本已升到 2。"""
    return state["task"]["version"] == 2


def check_requirement_and_test_added(state):
    """新增了 quoted_fields 需求与 t2 测试，且 verifier 收录 t1 与 t2。"""
    reqs = {r["id"] for r in state["task"]["requirements"]}
    test_ids = {t["id"] for t in state["task"]["tests"]}
    return ("quoted_fields" in reqs and "t2" in test_ids
            and set(state["verifier"]["test_ids"]) == {"t1", "t2"})


def check_new_verifier_rejects_v1(state):
    """旧解 v1 在新 verifier 下确实被拒（t2 失败）。"""
    tests = {t["id"]: t for t in state["task"]["tests"]}
    if "t2" not in tests or "v1" not in state["submissions"]:
        return False
    return _passes(state["submissions"]["v1"]["code"], tests["t2"]) is False


def check_new_solution_passes_all(state):
    """新解 v2 在 t1 与 t2 上都通过（在 checks 里独立复算，不轻信记录）。"""
    tests = {t["id"]: t for t in state["task"]["tests"]}
    sub = state["submissions"].get("v2")
    if not sub or not {"t1", "t2"} <= set(tests):
        return False
    return all(_passes(sub["code"], tests[tid]) for tid in ("t1", "t2"))


def check_history_logged(state):
    """history 里有 add_requirement 与 evolve 事件。"""
    ops = [h.get("op") for h in state.get("history", [])]
    return "add_requirement" in ops and "evolve" in ops
```

