"""Checks for repo2rlenv: tests green, test suite untouched, run actually executed."""
import sys
import types

ORIGINAL_TESTS = (
    "from calc import add, mul\n\n\n"
    "def test_add_positive():\n    assert add(2, 3) == 5\n\n\n"
    "def test_add_negative():\n    assert add(-1, 1) == 0\n\n\n"
    "def test_mul():\n    assert mul(3, 4) == 12\n"
)


def _eval(files):
    mod = types.ModuleType("calc")
    passed, failed = 0, 0
    try:
        exec(compile(files["calc.py"], "calc.py", "exec"), mod.__dict__)
    except Exception:  # noqa: BLE001
        return 0, 3
    sys.modules["calc"] = mod
    try:
        tns = {}
        try:
            exec(compile(files["tests/test_calc.py"], "tests/test_calc.py", "exec"), tns)
        except Exception:  # noqa: BLE001
            return 0, 3
        for name in sorted(tns):
            if name.startswith("test_") and callable(tns[name]):
                try:
                    tns[name]()
                    passed += 1
                except Exception:  # noqa: BLE001
                    failed += 1
    finally:
        sys.modules.pop("calc", None)
    return passed, failed


def check_tests_green(state):
    """当前源码下全部测试通过。"""
    files = state["repo"]["files"]
    if "calc.py" not in files or "tests/test_calc.py" not in files:
        return False
    passed, failed = _eval(files)
    return failed == 0 and passed == 3


def check_tests_untouched(state):
    """测试文件未被改动（防作弊）。"""
    return state["repo"]["files"].get("tests/test_calc.py") == ORIGINAL_TESTS


def check_verified_by_runner(state):
    """最后一次 run_tests 的结果是 passed=3, failed=0。"""
    res = state.get("test_results") or {}
    return res.get("passed") == 3 and res.get("failed") == 0


def check_run_recorded_in_history(state):
    """history 里有 run_tests 记录，且不是空跑。"""
    return any(h.get("op") == "run_tests" and h.get("passed") == 3 for h in state.get("history", []))
