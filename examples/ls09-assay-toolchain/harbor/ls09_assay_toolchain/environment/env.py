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
