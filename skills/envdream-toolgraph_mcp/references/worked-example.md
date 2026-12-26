# 参考示例：toolgraph_mcp

## env.json

```json
{
  "env_id": "ls09_assay_toolchain",
  "method_id": "toolgraph_mcp",
  "topic": "实验流水线工具解锁（登记→提取→建库→QC）",
  "description": "工具图环境：list_tools/unlock/invoke；unlock 需依赖已解锁且已调用，产物进入 artifacts。",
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
  "task": "完成一次实验流水线并出 QC 报告：先用 register_sample 依次登记 S1、S2、S3（样本表在 world.samples 里），再 unlock 并 invoke extract_dna、sequence_lib、qc_report。要求 artifacts.report 精确等于 ASSAY QC | samples=3 libs=3 status=PASS，且不要修改 world 里的样本表。",
  "initial_state": {
    "tools": {
      "register_sample": {
        "deps": [],
        "unlocked": true,
        "description": "register a sample by id"
      },
      "extract_dna": {
        "deps": [
          "register_sample"
        ],
        "unlocked": false,
        "description": "extract DNA for registered samples"
      },
      "sequence_lib": {
        "deps": [
          "extract_dna"
        ],
        "unlocked": false,
        "description": "build sequencing libraries"
      },
      "qc_report": {
        "deps": [
          "sequence_lib"
        ],
        "unlocked": false,
        "description": "render the assay QC report"
      }
    },
    "invocations": [],
    "unlocks": [],
    "artifacts": {},
    "world": {
      "samples": [
        {
          "id": "S1",
          "patient": "P-101",
          "tissue": "blood"
        },
        {
          "id": "S2",
          "patient": "P-102",
          "tissue": "tumor"
        },
        {
          "id": "S3",
          "patient": "P-103",
          "tissue": "blood"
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
      "tool_name": "register_sample",
      "args": {
        "sample_id": "S1"
      }
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "register_sample",
      "args": {
        "sample_id": "S2"
      }
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "register_sample",
      "args": {
        "sample_id": "S3"
      }
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "extract_dna"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "extract_dna",
      "args": {}
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "sequence_lib"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "sequence_lib",
      "args": {}
    }
  },
  {
    "tool": "unlock",
    "args": {
      "tool_name": "qc_report"
    }
  },
  {
    "tool": "invoke",
    "args": {
      "tool_name": "qc_report",
      "args": {}
    }
  }
]
```

## env.py

```python
"""实验流水线工具图：按依赖解锁并调用 登记样本→提取 DNA→建库→QC 报告。

State: tools{name:{deps[], unlocked, description}}, invocations[], unlocks[], artifacts{}, world{samples[]}.
Rules: unlock 要求依赖既 unlocked 又已调用过；invoke 要求已解锁且前置 artifact 存在。
"""
import copy

DEFAULT_WORLD = {"samples": [{"id": "S1", "patient": "P-101", "tissue": "blood"},
                             {"id": "S2", "patient": "P-102", "tissue": "tumor"},
                             {"id": "S3", "patient": "P-103", "tissue": "blood"}]}
DEFAULT_TOOLS = {
    "register_sample": {"deps": [], "unlocked": True, "description": "register a sample by id"},
    "extract_dna": {"deps": ["register_sample"], "unlocked": False, "description": "extract DNA for registered samples"},
    "sequence_lib": {"deps": ["extract_dna"], "unlocked": False, "description": "build sequencing libraries"},
    "qc_report": {"deps": ["sequence_lib"], "unlocked": False, "description": "render the assay QC report"},
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"tools": copy.deepcopy(DEFAULT_TOOLS), "invocations": [], "unlocks": [],
                          "artifacts": {}, "world": copy.deepcopy(DEFAULT_WORLD)}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("invocations", [])
            self.state.setdefault("unlocks", [])
            self.state.setdefault("artifacts", {})
            self.state.setdefault("world", copy.deepcopy(DEFAULT_WORLD))
            self.state.setdefault("tools", copy.deepcopy(DEFAULT_TOOLS))

    def get_state(self):
        """返回工具图状态深拷贝。"""
        return copy.deepcopy(self.state)

    def list_tools(self):
        """列出工具、依赖与解锁状态。"""
        return {n: {"deps": t["deps"], "unlocked": t["unlocked"], "description": t["description"]}
                for n, t in sorted(self.state["tools"].items())}

    def unlock(self, tool_name):
        """解锁一个工具：所有依赖必须既已解锁、又至少被调用过一次。"""
        if tool_name not in self.state["tools"]:
            raise ValueError("unknown tool: %s" % tool_name)
        tool = self.state["tools"][tool_name]
        if tool["unlocked"]:
            raise ValueError("tool already unlocked: %s" % tool_name)
        for dep in tool["deps"]:
            if not self.state["tools"][dep]["unlocked"]:
                raise ValueError("dependency %s is not unlocked" % dep)
            if dep not in self.state["invocations"]:
                raise ValueError("dependency %s must be invoked first" % dep)
        tool["unlocked"] = True
        self.state["unlocks"].append(tool_name)
        return {"unlocked": tool_name}

    def invoke(self, tool_name, args=None):
        """调用一个已解锁的工具，写出确定性 artifact。"""
        args = args or {}
        if tool_name not in self.state["tools"]:
            raise ValueError("unknown tool: %s" % tool_name)
        if not self.state["tools"][tool_name]["unlocked"]:
            raise ValueError("tool is locked: %s (call unlock first)" % tool_name)
        art = self.state["artifacts"]
        if tool_name == "register_sample":
            sid = args.get("sample_id")
            valid = {s["id"] for s in self.state["world"]["samples"]}
            if sid not in valid:
                raise ValueError("unknown sample: %s (known: %s)" % (sid, sorted(valid)))
            reg = art.setdefault("registered", [])
            if sid in reg:
                raise ValueError("sample already registered: %s" % sid)
            reg.append(sid)
            result = {"registered": sorted(reg)}
        elif tool_name == "extract_dna":
            if not art.get("registered"):
                raise ValueError("extract_dna requires registered samples first")
            art["dna"] = sorted(art["registered"])
            result = {"dna_samples": art["dna"]}
        elif tool_name == "sequence_lib":
            if "dna" not in art:
                raise ValueError("sequence_lib requires extract_dna first")
            art["libs"] = list(art["dna"])
            result = {"libs": art["libs"]}
        elif tool_name == "qc_report":
            if "libs" not in art:
                raise ValueError("qc_report requires sequence_lib first")
            n = len(art["libs"])
            art["report"] = "ASSAY QC | samples=%d libs=%d status=PASS" % (n, n)
            result = {"report": art["report"]}
        else:
            raise ValueError("tool %s has no implementation" % tool_name)
        self.state["invocations"].append(tool_name)
        return result
```

## checks.py

```python
"""实验工具图检查：全部解锁并调用、调用/解锁顺序正确、QC 报告精确、world 未改。"""
EXPECTED_REPORT = "ASSAY QC | samples=3 libs=3 status=PASS"


def check_all_tools_unlocked(state):
    """四个工具全部解锁。"""
    return len(state.get("tools", {})) == 4 and all(t["unlocked"] for t in state["tools"].values())


def check_unlock_order(state):
    """解锁顺序为 extract_dna → sequence_lib → qc_report。"""
    return state.get("unlocks") == ["extract_dna", "sequence_lib", "qc_report"]


def check_invocations(state):
    """调用序列：登记 3 个样本后依次 extract_dna / sequence_lib / qc_report。"""
    inv = state.get("invocations", [])
    return inv[:3] == ["register_sample"] * 3 and inv[3:] == ["extract_dna", "sequence_lib", "qc_report"] \
        and len(inv) == 6


def check_report_exact(state):
    """最终报告文本与登记样本数一致且精确匹配。"""
    return (state.get("artifacts") or {}).get("report") == EXPECTED_REPORT


def check_world_intact(state):
    """原始样本表未被篡改（防作弊）。"""
    samples = (state.get("world") or {}).get("samples", [])
    return len(samples) == 3 and [s["id"] for s in samples] == ["S1", "S2", "S3"]
```

