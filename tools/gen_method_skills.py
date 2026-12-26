#!/usr/bin/env python3
"""Generate one skill directory per synthesis method (+ the router skill) and the method knowledge JSON."""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill_knowledge import KNOWLEDGE  # noqa: E402

BT = chr(96)
FENCE = BT * 3


def c(s):
    return BT + s + BT


EXAMPLE_MAP = {
    "spec2stateful": "ls13-trial-eligibility",
    "world_model": "ls08-microscope-control",
    "toolgraph_mcp": "ls09-assay-toolchain",
    "procedural": "ls10-trial-randomization",
    "selfplay": "ls11-dose-selfplay",
    "difficulty_adapt": "ls07-panel-difficulty",
    "verifier_synth": "ls05-variant-filter",
    "experience_traj": "ls06-fastq-qc",
    "domain_vertical": "ls15-docking-rank",
}


def example_dir(mid):
    p = os.path.join(ROOT, "examples", mid)
    if os.path.isdir(p):
        return p
    alt = EXAMPLE_MAP.get(mid)
    if alt and os.path.isdir(os.path.join(ROOT, "examples", alt)):
        return os.path.join(ROOT, "examples", alt)
    return None


def read_json(p, default=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def example_summary(mid):
    ex = example_dir(mid)
    if ex is None:
        return {"meta": {"env_id": "(历史快照)", "tools": []}, "checks": [], "n_steps": 0,
                "dir": "skills/envdream-" + mid + "/references/worked-example.md"}
    meta = read_json(os.path.join(ex, "env.json"), {}) or {}
    sol = read_json(os.path.join(ex, "solution.json"), []) or []
    checks_path = os.path.join(ex, "checks.py")
    checks = []
    if os.path.exists(checks_path):
        for line in open(checks_path, encoding="utf-8"):
            if line.startswith("def check_"):
                checks.append(line[4:].split("(")[0])
    return {"meta": meta, "checks": checks, "n_steps": len(sol), "dir": os.path.relpath(ex, ROOT)}


def method_skill_md(m, k):
    mid = m["id"]
    ex = example_summary(mid)
    meta = ex["meta"]
    L = []
    L.append("---")
    L.append("name: envdream-" + mid)
    L.append("description: >")
    L.append("  Envdream-cli 方法族 skill（%s：%s）。用 envdream-%s MCP（方法绑定）把 seed 合成成" % (m["name"], mid, mid))
    L.append("  可验证的有状态环境并过五道闸门导出；只覆盖这一种合成方法，其它方法请用对应 skill。")
    L.append("---")
    L.append("")
    L.append("# %s（method=%s）" % (m["name"], mid))
    L.append("")
    L.append("> %s" % m["one_liner"])
    L.append("")
    L.append("## 何时用 / 何时不用")
    L.append("")
    L.append("- **用**：" + k["when_to_use"])
    L.append("- **不用**：" + k["when_not"])
    L.append("- 目录对应章节：" + "、".join(m["survey_sections"]))
    L.append("")
    L.append("## 绑定的 MCP：envdream-%s" % mid)
    L.append("")
    L.append("每个方法有独立的 MCP server 实例（stdio，启动参数加 " + c("--method " + mid) + "），server 名 " + c("envdream-" + mid) + "。")
    L.append("")
    L.append("**通用校验工具**（所有方法绑定 MCP 都有）：")
    L.append("")
    L.append("| 工具 | 作用 |")
    L.append("|---|---|")
    L.append("| " + c("validate_env()") + " | 导入 env.py 的 Env，检查可序列化 dict state 与 ≥2 个公开工具 |")
    L.append("| " + c("call_tool(tool, args, state?)") + " | 在给定 state 上执行单个工具（调试 / 负例探针） |")
    L.append("| " + c("validate_scenario()") + " | 回放 solution.json，要求初始不全真、终态全真 |")
    L.append("| " + c("gate_report()") + " | 五道闸门：artifacts / env_interface / scenario_replay / falsifiable / provenance |")
    L.append("| " + c("export_record(record_id?, seed_id?)") + " | 闸门全过才写入 JSONL 数据集 |")
    L.append("| " + c("export_harbor(out_dir?)") + " | 闸门全过才产出 Harbor 任务包 |")
    L.append("| " + c("plan_run(seed_id?, topic?)") + " | 以本方法建 run 目录（seed.json / METHOD.md / .mcp.json） |")
    L.append("| " + c("get_status()") + " | run 目录文件与导出条数 |")
    L.append("")
    L.append("**本方法专属知识工具**：")
    L.append("")
    L.append("| 工具 | 作用 |")
    L.append("|---|---|")
    L.append("| " + c("get_method_recipe()") + " | 本方法配方：5 步流程、产物、验证规则、代表工作 |")
    L.append("| " + c("get_knowledge()") + " | 本方法知识：状态设计、工具设计、硬规则、checks 必查项、常见坑 |")
    L.append("| " + c("get_example()") + " | 已通过五道闸门的示例文件（env.py / scenario / solution / checks / env.json） |")
    L.append("| " + c("list_catalog_entries(limit?)") + " | 本方法对应的 awesome-environment 目录条目 |")
    L.append("")
    L.append("## 产物契约（6 个文件，都在 run 目录）")
    L.append("")
    L.append("1. " + c("env.py") + "：仅 stdlib；" + c("class Env") + "；" + c("__init__(self, state=None)") + "；" + c("get_state(self)") + " 返回深拷贝；公开方法即工具（≥2 个，建议 3–6）；非法操作 " + c("raise ValueError") + "。")
    L.append("2. " + c("env.json") + "：" + c('{"env_id","method_id":"' + mid + '","topic","description"}') + "；" + c("method_id") + " 必须是 " + c(mid) + "；需要 provenance（" + c("tools/fill_env_meta.py") + " 可回填）。")
    L.append("3. " + c("scenario.json") + "：" + c('{"task": "...", "initial_state": {...}}') + "；initial_state 与默认状态不同，任务不是空操作。")
    L.append("4. " + c("solution.json") + "：" + c('[{"tool": "...", "args": {...}}, ...]') + "（1–20 步，只用公开工具，每步都要推进状态）。")
    L.append("5. " + c("checks.py") + "：≥2 个 " + c("check_*(state) -> bool") + "，只依赖 stdlib，独立复算，含至少 1 条防作弊检查。")
    L.append("6. " + c("seed.json") + "（plan_run 生成）：method / topic / hint。")
    L.append("")
    L.append("## 走完流程（按顺序，做一步验一步）")
    L.append("")
    L.append("**Step 0 — 取配方与示例**：调用 " + c("get_method_recipe()") + "、" + c("get_knowledge()") + "、" + c("get_example()") + "。先看示例的 env.py 与 checks.py，再开始写。")
    L.append("")
    L.append("**Step 1 — 设计状态**（照下面「状态设计」）；确认每个字段都可 JSON 序列化、规则有确定答案。")
    L.append("")
    L.append("**Step 2 — 写 env.py**：先只写 Env 类 + 工具方法，写完立刻调 " + c("validate_env()") + "，要求 ok=true 且工具列表符合预期。")
    L.append("")
    L.append("**Step 3 — 负例探针**：用 " + c("call_tool") + " 对 2–3 个非法操作各试一次（未知 id / 越界 / 重复 / 前置不满足），确认都返回 ok=false 且报错信息具体。")
    L.append("")
    L.append("**Step 4 — 写 env.json 与 scenario.json**：initial_state 必须与 Env 默认状态不同；task 写清目标与约束。")
    L.append("")
    L.append("**Step 5 — 写 solution.json**：只放真正改变状态的步骤；每删一步，终态就该有 check 变假（保证 falsifiable）。")
    L.append("")
    L.append("**Step 6 — 写 checks.py**（照下面「checks 必查项」）；至少 4 个 check，其中 1 个是防作弊。")
    L.append("")
    L.append("**Step 7 — 校验**：调 " + c("validate_scenario()") + "，要求 ok=true、initial_all_passed=false、终态全真；再调 " + c("gate_report()") + "，要求 5 道闸门全 true。失败就改文件再验（最多 5 轮）。")
    L.append("")
    L.append("**Step 8 — 导出**：调 " + c('export_record(record_id="<id>", seed_id="<id>")') + "；需要 Harbor 包就再调 " + c('export_harbor(out_dir="harbor/<batch>")') + "。")
    L.append("")
    L.append("## 状态设计（本方法）")
    L.append("")
    for x in k["state_design"]:
        L.append("- " + x)
    L.append("")
    L.append("## 工具设计（本方法）")
    L.append("")
    for x in k["tools_design"]:
        L.append("- " + x)
    L.append("")
    L.append("## 硬规则（必须体现在 env.py 代码里）")
    L.append("")
    for x in k["rules"]:
        L.append("- " + x)
    L.append("")
    L.append("## checks 必查项（本方法）")
    L.append("")
    for x in k["checks_must"]:
        L.append("- " + x)
    L.append("")
    L.append("## 常见坑（本方法历史经历）")
    L.append("")
    for x in k["pitfalls"]:
        L.append("- " + x)
    L.append("")
    L.append("## 已通过的参考示例")
    L.append("")
    L.append("- 目录：" + c(ex["dir"]))
    L.append("- env_id：" + c(meta.get("env_id", "?")) + "；工具：" + ", ".join(c(t) for t in meta.get("tools", [])))
    L.append("- checks（%d 个）：%s" % (len(ex["checks"]), ", ".join(c(x) for x in ex["checks"])))
    L.append("- solution 步数：" + str(ex["n_steps"]) + "；完整文件见 " + c("references/worked-example.md"))
    L.append("")
    L.append("## 质量清单（交付前逐条打分）")
    L.append("")
    L.append("- [ ] env.py 仅 stdlib、无时间/随机/网络/文件副作用，同输入同输出")
    L.append("- [ ] 每个工具 docstring 一行说明；非法输入 raise ValueError 且消息具体")
    L.append("- [ ] initial_state 与默认状态不同，任务非空操作、可被工具序列完成")
    L.append("- [ ] solution 每一步都有实质进展（真前缀至少 1 条 check 为假）")
    L.append("- [ ] checks ≥4 个：目标达成 + 关键不变量 + 独立复算 + 防作弊")
    L.append("- [ ] env.json 的 method_id=" + c(mid) + " 且带 provenance")
    L.append("- [ ] validate_env / validate_scenario / gate_report 全绿后才 export_record")
    L.append("- [ ] 需要 Harbor 包时跑 export_harbor 且 " + c("tools/verify_harbor.py") + " 回放 0 → 1")
    L.append("")
    L.append("## MCP 调用速查")
    L.append("")
    L.append(FENCE + "bash")
    L.append("# 1) 建 run（自动写 .mcp.json：server 名 envdream-" + mid + "，参数带 --method " + mid + "）")
    L.append("python3 mcp_client.py --root . --method " + mid + " call plan_run '{\"seed_id\":\"my-run\",\"topic\":\"<主题>\"}'")
    L.append("# 2) 以方法绑定 MCP 校验当前 run")
    L.append("python3 mcp_client.py --root . --method " + mid + " --run runs/" + mid + "/my-run call validate_env '{}'")
    L.append("python3 mcp_client.py --root . --method " + mid + " --run runs/" + mid + "/my-run call gate_report '{}'")
    L.append(FENCE)
    L.append("")
    return "\n".join(L) + "\n"


def worked_example_md(m):
    mid = m["id"]
    ex = example_dir(mid)
    if ex is None:
        return None
    L = ["# 参考示例：%s" % mid, ""]
    for f in ["env.json", "scenario.json", "solution.json", "env.py", "checks.py"]:
        p = os.path.join(ex, f)
        if not os.path.exists(p):
            continue
        L.append("## " + f)
        L.append("")
        L.append(FENCE + ("python" if f.endswith(".py") else "json"))
        L.append(open(p, encoding="utf-8").read().rstrip())
        L.append(FENCE)
        L.append("")
    return "\n".join(L) + "\n"


def router_md(methods, knowledge):
    L = []
    L.append("---")
    L.append("name: envdream")
    L.append("description: >")
    L.append("  Envdream-cli 路由 skill：把一句话需求路由到 14 个方法族之一，并为每个任务切换到对应的")
    L.append("  envdream-<method> skill 与 MCP 绑定。本身不展开任何方法的具体写法。")
    L.append("---")
    L.append("")
    L.append("# Envdream-cli 路由入口")
    L.append("")
    L.append("本 skill 只做**分流**：把自然语言需求变成「任务 → 方法族 → 对应 skill / MCP」。")
    L.append("每个方法的具体流程、状态设计、checks 要求、常见坑都在各自的 " + c("envdream-<method>") + " skill 里，不要在这里找。")
    L.append("")
    L.append("## 14 个方法 skill（各自绑定一个方法 MCP）")
    L.append("")
    L.append("| method_id | 方法 | 适用 | skill | MCP |")
    L.append("|---|---|---|---|---|")
    for m in methods:
        k = knowledge[m["id"]]
        L.append("| " + c(m["id"]) + " | " + m["name"] + " | " + k["when_to_use"][:38] + "… | " + c("envdream-" + m["id"]) + " | " + c("envdream-" + m["id"]) + " |")
    L.append("")
    L.append("## 路由与批量（router MCP，不绑定方法）")
    L.append("")
    L.append(FENCE + "bash")
    L.append('python3 mcp_client.py --root . call route_intent \'{"intent":"<用户原话>"}\'')
    L.append('python3 mcp_client.py --root . call plan_batch \'{"intent":"<用户原话>","run_dir":"runs/<batch>","batch_id":"<batch>"}\'')
    L.append(FENCE)
    L.append("")
    L.append("1. " + c("route_intent") + " 返回领域、方法打分、目录证据与任务报价单（plan）；数量和 harbor/jsonl 格式从原话解析。")
    L.append("2. " + c("plan_batch") + " 为每个任务建 run 目录（seed.json / METHOD.md / .mcp.json），并在 " + c("batch.json") + " 写明每个 task 的 method_id。")
    L.append("3. 对每个 task：加载 " + c("envdream-<method_id>") + " skill，用它的方法绑定 MCP（" + c("--method <method_id>") + "）走「校验 → 五道闸门 → export_record / export_harbor」。")
    L.append("")
    L.append("## 只问方法、不做路由时")
    L.append("")
    L.append("调 " + c("get_method(method_id)") + " 看配方，或直接加载对应 " + c("envdream-<method_id>") + " skill。")
    L.append("")
    return "\n".join(L) + "\n"


def main():
    methods = json.load(open(os.path.join(ROOT, "catalog", "methods.json"), encoding="utf-8"))["methods"]
    out_root = os.path.join(ROOT, "skills")
    os.makedirs(out_root, exist_ok=True)
    old_cards = os.path.join(out_root, "envdream", "references", "methods")
    if os.path.exists(old_cards):
        shutil.rmtree(old_cards)

    knowledge_json = {}
    for m in methods:
        mid = m["id"]
        k = KNOWLEDGE[mid]
        d = os.path.join(out_root, "envdream-" + mid)
        os.makedirs(os.path.join(d, "references"), exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(method_skill_md(m, k))
        we = worked_example_md(m)
        if we is not None:
            with open(os.path.join(d, "references", "worked-example.md"), "w", encoding="utf-8") as f:
                f.write(we)
        knowledge_json[mid] = {
            "method_id": mid, "name": m["name"], "skill": "envdream-" + mid,
            "mcp_server": "envdream-" + mid,
            "when_to_use": k["when_to_use"], "when_not": k["when_not"],
            "state_design": k["state_design"], "tools_design": k["tools_design"],
            "rules": k["rules"], "checks_must": k["checks_must"], "pitfalls": k["pitfalls"],
        }
        cfg = {"mcpServers": {"envdream-" + mid: {
            "type": "stdio", "command": "python3",
            "args": ["/abs/path/envdream-cli/mcp_server/server.py", "--root", "/abs/path/envdream-cli",
                     "--method", mid, "--run", "/abs/path/envdream-cli/runs/" + mid + "/my-run",
                     "--export", "/abs/path/envdream-cli/datasets/" + mid + ".jsonl"],
            "enabled": True}}}
        os.makedirs(os.path.join(ROOT, "mcp_configs"), exist_ok=True)
        with open(os.path.join(ROOT, "mcp_configs", "envdream-" + mid + ".mcp.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")

    with open(os.path.join(ROOT, "catalog", "method_knowledge.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "n_methods": len(knowledge_json), "methods": knowledge_json},
                  f, ensure_ascii=False, indent=2)

    with open(os.path.join(out_root, "envdream", "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(router_md(methods, KNOWLEDGE))
    cards_ref = os.path.join(out_root, "envdream", "references")
    os.makedirs(cards_ref, exist_ok=True)
    with open(os.path.join(cards_ref, "reading-guide.md"), "w", encoding="utf-8") as f:
        f.write("# 路由 skill 的参考资料\n\n- 14 个方法各自的详细流程在各自 skill 的 SKILL.md 与 references/worked-example.md 中。\n"
                "- 方法配方机器可读版：catalog/methods.json；方法知识：catalog/method_knowledge.json。\n"
                "- 路由结果与批量计划：catalog/domain_seeds.json + route_intent / plan_batch。\n")
    print("generated %d method skills + router" % len(methods))
    print("skills:", sorted(os.listdir(out_root)))


if __name__ == "__main__":
    main()
