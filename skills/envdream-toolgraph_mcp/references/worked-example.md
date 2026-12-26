# 参考示例：toolgraph_mcp

## env.json

```json
{
  "env_id": "orders_toolgraph",
  "method_id": "toolgraph_mcp",
  "topic": "工具依赖图上的订单报告链",
  "description": "工具图环境：list_tools/unlock/invoke；unlock 要求依赖已解锁且已调用，每个工具产出确定性 artifact。",
  "class_name": "Env",
  "tools": [
    "invoke",
    "list_tools",
    "unlock"
  ],
  "state_keys": [
    "artifacts",
    "invocations",
    "tools",
    "unlocks",
    "world"
  ],
  "provenance": [
    {
      "name": "awesome-environment (工具依赖图 / MCP 生态环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "ToolVerse",
      "url": "https://arxiv.org/abs/2607.15660"
    },
    {
      "name": "MCP-Universe RL",
      "url": "https://arxiv.org/abs/2608.22167"
    },
    {
      "name": "SynthAPI (Scaling Laws for Tool-Use Agents)",
      "url": "https://arxiv.org/abs/2610.37648"
    },
    {
      "name": "EE-MCP",
      "url": "https://arxiv.org/abs/2604.09815"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "在工具依赖图上产出订单报告：先用 auth_login 建立会话（user=analyst），再依次解锁并调用 query_orders、aggregate、render_report，最终 artifacts.report 应等于 ORDERS REPORT | count=3 total=610.00 east=370.00 west=240.00。注意每次 unlock 都要求其依赖工具已解锁且至少被调用过一次。",
  "initial_state": {
    "tools": {
      "auth_login": {
        "deps": [],
        "unlocked": true,
        "description": "open a session for a user"
      },
      "query_orders": {
        "deps": [
          "auth_login"
        ],
        "unlocked": false,
        "description": "load orders into artifacts"
      },
      "aggregate": {
        "deps": [
          "query_orders"
        ],
        "unlocked": false,
        "description": "aggregate orders by region"
      },
      "render_report": {
        "deps": [
          "aggregate"
        ],
        "unlocked": false,
        "description": "render the final report text"
      }
    },
    "invocations": [],
    "unlocks": [],
    "artifacts": {},
    "world": {
      "orders": [
        {
          "id": 1,
          "region": "east",
          "amount": 120
        },
        {
          "id": 2,
          "region": "west",
          "amount": 240
        },
        {
          "id": 3,
          "region": "east",
          "amount": 250
        }
      ]
    }
  }
}
```

## solution.json

```json
[
  {
    "tool": "invoke",
    "args": {
      "tool_name": "auth_login",
      "args": {
        "user": "analyst"
      }
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "query_orders"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "query_orders",
      "args": {}
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "aggregate"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "aggregate",
      "args": {}
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "render_report"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "render_report",
      "args": {}
    }
  }
]
```

## env.py

```python
"""toolgraph_mcp example: build a report by walking a tool-dependency graph with dynamic unlocking.

State: tools{name:{deps[],unlocked,description}}, invocations[], unlocks[], artifacts{}, world{orders[]}.
Rules: unlock(name) needs every dependency already unlocked AND invoked; invoke(name) needs the tool
unlocked; each tool writes a deterministic artifact derived from the previous one.
"""
import copy

DEFAULT_WORLD = {"orders": [{"id": 1, "region": "east", "amount": 120.0},
                            {"id": 2, "region": "west", "amount": 240.0},
                            {"id": 3, "region": "east", "amount": 250.0}]}

DEFAULT_TOOLS = {
    "auth_login": {"deps": [], "unlocked": True, "description": "open a session for a user"},
    "query_orders": {"deps": ["auth_login"], "unlocked": False, "description": "load orders into artifacts"},
    "aggregate": {"deps": ["query_orders"], "unlocked": False, "description": "aggregate orders by region"},
    "render_report": {"deps": ["aggregate"], "unlocked": False, "description": "render the final report text"},
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"tools": copy.deepcopy(DEFAULT_TOOLS), "invocations": [], "unlocks": [],
                          "artifacts": {}, "world": copy.deepcopy(DEFAULT_WORLD)}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("tools", copy.deepcopy(DEFAULT_TOOLS))
            self.state.setdefault("invocations", [])
            self.state.setdefault("unlocks", [])
            self.state.setdefault("artifacts", {})
            self.state.setdefault("world", copy.deepcopy(DEFAULT_WORLD))

    def get_state(self):
        """Return a deep copy of the tool-graph state."""
        return copy.deepcopy(self.state)

    def list_tools(self):
        """List tools with their dependency list and unlock state."""
        return {name: {"deps": t["deps"], "unlocked": t["unlocked"], "description": t["description"]}
                for name, t in sorted(self.state["tools"].items())}

    def unlock(self, tool_name):
        """Unlock a tool whose dependencies are already unlocked and invoked."""
        if tool_name not in self.state["tools"]:
            raise ValueError("unknown tool: %s" % tool_name)
        tool = self.state["tools"][tool_name]
        if tool["unlocked"]:
            raise ValueError("tool already unlocked: %s" % tool_name)
        for dep in tool["deps"]:
            if not self.state["tools"][dep]["unlocked"]:
                raise ValueError("dependency %s is not unlocked" % dep)
            if dep not in self.state["invocations"]:
                raise ValueError("dependency %s must be invoked at least once before unlocking %s" % (dep, tool_name))
        tool["unlocked"] = True
        self.state["unlocks"].append(tool_name)
        return {"unlocked": tool_name}

    def invoke(self, tool_name, args=None):
        """Call an unlocked tool; writes its deterministic artifact."""
        args = args or {}
        if tool_name not in self.state["tools"]:
            raise ValueError("unknown tool: %s" % tool_name)
        if not self.state["tools"][tool_name]["unlocked"]:
            raise ValueError("tool is locked: %s (call unlock first)" % tool_name)
        art = self.state["artifacts"]
        if tool_name == "auth_login":
            user = args.get("user")
            if not user:
                raise ValueError("auth_login requires args.user")
            art["session"] = "session:%s" % user
            result = {"session": art["session"]}
        elif tool_name == "query_orders":
            if "session" not in art:
                raise ValueError("query_orders requires a session (call auth_login first)")
            art["orders"] = copy.deepcopy(self.state["world"]["orders"])
            result = {"n_orders": len(art["orders"])}
        elif tool_name == "aggregate":
            if "orders" not in art:
                raise ValueError("aggregate requires query_orders first")
            by_region, total = {}, 0.0
            for o in art["orders"]:
                by_region[o["region"]] = round(by_region.get(o["region"], 0.0) + o["amount"], 2)
                total += o["amount"]
            art["summary"] = {"count": len(art["orders"]), "total": round(total, 2),
                              "by_region": dict(sorted(by_region.items()))}
            result = art["summary"]
        elif tool_name == "render_report":
            if "summary" not in art:
                raise ValueError("render_report requires aggregate first")
            s = art["summary"]
            regions = " ".join("%s=%.2f" % (k, v) for k, v in s["by_region"].items())
            art["report"] = "ORDERS REPORT | count=%d total=%.2f %s" % (s["count"], s["total"], regions)
            result = {"report": art["report"], "chars": len(art["report"])}
        else:
            raise ValueError("tool %s has no implementation" % tool_name)
        self.state["invocations"].append(tool_name)
        return result
```

## checks.py

```python
"""Checks for toolgraph_mcp: full chain unlocked and invoked, exact report text, world intact."""

EXPECTED_REPORT = "ORDERS REPORT | count=3 total=610.00 east=370.00 west=240.00"


def check_all_tools_unlocked(state):
    """四个工具全部解锁。"""
    return all(t["unlocked"] for t in state["tools"].values()) and len(state["tools"]) == 4


def check_invocation_sequence(state):
    """调用顺序为 auth_login → query_orders → aggregate → render_report。"""
    return state.get("invocations") == ["auth_login", "query_orders", "aggregate", "render_report"]


def check_unlock_order_valid(state):
    """解锁顺序为 query_orders → aggregate → render_report，且没有重复。"""
    return state.get("unlocks") == ["query_orders", "aggregate", "render_report"]


def check_report_exact(state):
    """最终报告文本与聚合结果完全一致。"""
    return state.get("artifacts", {}).get("report") == EXPECTED_REPORT


def check_summary_correct(state):
    """聚合摘要为 count=3 total=610.00 east=370.00 west=240.00。"""
    return state.get("artifacts", {}).get("summary") == {
        "count": 3, "total": 610.0, "by_region": {"east": 370.0, "west": 240.0}}


def check_world_intact(state):
    """原始 orders 世界数据未被篡改（防作弊）。"""
    orders = state["world"]["orders"]
    return len(orders) == 3 and round(sum(o["amount"] for o in orders), 2) == 610.0
```

