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
