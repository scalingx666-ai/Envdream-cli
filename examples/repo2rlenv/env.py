"""repo2rlenv example: a tiny repo whose test suite must go from red to green.

State: {"repo": {"files": {path: source}}, "history": [...], "test_results": {...}|None}
Rules: tests/ is read-only (write_file raises); run_tests executes calc.py plus the
test module in-process and records pass/fail counts.
"""
import copy
import sys
import types

DEFAULT_FILES = {
    "README.md": "# calcmini\nA tiny arithmetic library used by the repo2rlenv example.\n",
    "calc.py": "def add(a, b):\n    return a - b\n\n\ndef mul(a, b):\n    return a * b\n",
    "tests/test_calc.py": (
        "from calc import add, mul\n\n\n"
        "def test_add_positive():\n    assert add(2, 3) == 5\n\n\n"
        "def test_add_negative():\n    assert add(-1, 1) == 0\n\n\n"
        "def test_mul():\n    assert mul(3, 4) == 12\n"
    ),
}


def _eval_tests(files):
    mod = types.ModuleType("calc")
    mod.__dict__["__file__"] = "calc.py"
    passed, failed, failures = 0, 0, []
    try:
        exec(compile(files["calc.py"], "calc.py", "exec"), mod.__dict__)
    except Exception as e:  # noqa: BLE001
        return {"passed": 0, "failed": 3, "total": 3, "failures": ["calc.py import error: %s" % e]}
    sys.modules["calc"] = mod
    try:
        tns = {}
        try:
            exec(compile(files["tests/test_calc.py"], "tests/test_calc.py", "exec"), tns)
        except Exception as e:  # noqa: BLE001
            return {"passed": 0, "failed": 3, "total": 3, "failures": ["test import error: %s" % e]}
        for name in sorted(tns):
            if name.startswith("test_") and callable(tns[name]):
                try:
                    tns[name]()
                    passed += 1
                except Exception as e:  # noqa: BLE001
                    failed += 1
                    failures.append("%s: %s: %s" % (name, type(e).__name__, e))
    finally:
        sys.modules.pop("calc", None)
    return {"passed": passed, "failed": failed, "total": passed + failed, "failures": failures}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"repo": {"name": "calcmini", "files": copy.deepcopy(DEFAULT_FILES)},
                          "history": [], "test_results": None}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("repo", {"name": "calcmini", "files": copy.deepcopy(DEFAULT_FILES)})
            self.state.setdefault("history", [])
            self.state.setdefault("test_results", None)

    def get_state(self):
        """Return a deep copy of the repository state."""
        return copy.deepcopy(self.state)

    def list_files(self):
        """List every file path in the mini repository."""
        return sorted(self.state["repo"]["files"])

    def read_file(self, path):
        """Read one file from the repository."""
        files = self.state["repo"]["files"]
        if path not in files:
            raise ValueError("no such file: %s" % path)
        return {"path": path, "content": files[path]}

    def write_file(self, path, content):
        """Overwrite or create a source file; anything under tests/ is read-only."""
        if not path or path.startswith("/") or ".." in path:
            raise ValueError("invalid path: %s" % path)
        if path.startswith("tests/"):
            raise ValueError("tests/ is read-only; do not modify the test suite")
        files = self.state["repo"]["files"]
        existed = path in files
        files[path] = content
        self.state["history"].append({"op": "write_file", "path": path, "created": not existed})
        return {"path": path, "bytes": len(content), "created": not existed}

    def run_tests(self):
        """Run the test suite against the current sources; records pass/fail counts."""
        files = self.state["repo"]["files"]
        if "calc.py" not in files or "tests/test_calc.py" not in files:
            raise ValueError("calc.py and tests/test_calc.py must exist")
        res = _eval_tests(files)
        self.state["test_results"] = res
        self.state["history"].append({"op": "run_tests", "passed": res["passed"], "failed": res["failed"]})
        return res
