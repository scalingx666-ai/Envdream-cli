"""Intent routing: map a natural-language synthesis request to envdream method families and tasks."""
import json
import os
import re

CN_NUM = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

ROUTE_KEYWORDS = {
    "spec2stateful": ["业务", "流程", "有状态", "工具环境", "规格", "规则", "状态机", "预约", "借阅", "订单", "审批"],
    "repo2rlenv": ["仓库", "代码库", "修 bug", "修bug", "测试", "git", "repo", "commit", "swe", "补丁", "测试转绿"],
    "web2replica": ["网站", "网页", "站点", "前端", "web", "页面", "表单", "点击", "商城", "下单", "浏览器", "gui"],
    "cua_sandbox": ["桌面", "操作系统", "os", "窗口", "软件操作", "cua", "computer use", "截图", "键盘", "鼠标"],
    "terminal_evolution": ["演化", "加难", "更难", "难度升级", "递归", "evolve", "harder", "加严", "版本升级"],
    "world_model": ["模拟", "动力学", "世界模型", "物理", "仿真", "温度", "控制", "simulate", "world model", "传感器"],
    "toolgraph_mcp": ["mcp", "工具依赖", "工具链", "解锁", "tool", "api", "工具图", "集成"],
    "procedural": ["程序化", "规则生成", "随机", "实例生成", "生成器", "procedural", "puzzle", "题目生成", "抽题"],
    "selfplay": ["自博弈", "自我博弈", "自进化", "设计者", "出题", "self-play", "自对抗", "共演化"],
    "difficulty_adapt": ["难度校准", "通过率", "课程", "自适应", "能力边界", "calibrat", "curriculum", "难度自适应"],
    "verifier_synth": ["验证器", "检查函数", "评分", "奖励", "防作弊", "verifier", "rubric", "hack", "reward"],
    "experience_traj": ["轨迹", "流程数据", "演示", "教程", "步骤", "trajectory", "经验", "数据合成", "对话数据"],
    "domain_vertical": ["生命科学", "细胞", "单细胞", "基因", "转录组", "生物", "医疗", "临床", "科学", "化学",
                        "金融", "财务", "办公", "表格", "excel", "合规", "法务", "科研", "实验"],
    "embodied_multiagent": ["机器人", "具身", "多智能体", "协作", "格子", "网格", "搬运", "embodied", "robot", "social"],
}


def _load_seeds(root):
    p = os.path.join(root, "catalog", "domain_seeds.json")
    if not os.path.exists(p):
        return {"domains": {}}
    return json.load(open(p, encoding="utf-8"))


def _entries(root):
    p = os.path.join(root, "catalog", "entries.jsonl")
    out = []
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _parse_count(intent, default=4):
    m = re.search(r"(\d+)\s*(?:个|道|条|份|题)", intent)
    if m:
        return max(1, min(50, int(m.group(1))))
    for ch, n in CN_NUM.items():
        for suffix in ("个", "道", "题", "份", "条"):
            if ch + suffix in intent:
                return n
    return default


def _parse_format(intent, default="jsonl"):
    low = intent.lower()
    if "harbor" in low or "哈勃" in intent:
        return "harbor"
    if "jsonl" in low or "记录" in intent:
        return "jsonl"
    return default


def route(root, intent, n_tasks=None, output_format=None, methods=None):
    """Score method families for the intent, attach domain seeds and catalog evidence."""
    intent = intent or ""
    low = intent.lower()
    seeds = _load_seeds(root)
    domains = seeds.get("domains", {})
    if methods is None:
        methods = json.load(open(os.path.join(root, "catalog", "methods.json"), encoding="utf-8"))["methods"]
    n = int(n_tasks or _parse_count(intent))
    fmt = (output_format or _parse_format(intent)).lower()

    domain_id, domain_best = None, 0
    for did, d in domains.items():
        hits = sum(1 for kw in d.get("keywords", []) if kw.lower() in low)
        if hits > domain_best:
            domain_id, domain_best = did, hits

    scores, keyword_hits = {}, {}
    for m in methods:
        sc, hits = 0.0, []
        for kw in ROUTE_KEYWORDS.get(m["id"], []):
            if kw.lower() in low:
                sc += 1.0
                hits.append(kw)
        scores[m["id"]] = sc
        keyword_hits[m["id"]] = hits

    evidence = []
    if domain_id:
        for q in domains[domain_id].get("evidence_queries", []):
            for e in _entries(root):
                if q.lower() in (e["title"] + " " + e["summary"]).lower():
                    evidence.append({"title": e["title"], "section": e["section"],
                                     "links": e["links"][:1], "families": e["families"]})
                    for f in e["families"]:
                        scores[f] = scores.get(f, 0.0) + 0.3
    seen, ev2 = set(), []
    for e in evidence:
        if e["title"] not in seen:
            seen.add(e["title"])
            ev2.append(e)

    if domain_id:
        d = domains[domain_id]
        if d.get("default_method"):
            scores[d["default_method"]] = scores.get(d["default_method"], 0.0) + 3.0
        for sec in d.get("secondary_methods", []):
            scores[sec] = scores.get(sec, 0.0) + 1.0
    if not scores or max(scores.values()) <= 0:
        scores["spec2stateful"] = 1.0

    ranking = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    primary = ranking[0][0]
    secondary = [mid for mid, sc in ranking[1:4] if sc > 0]
    rationale = []
    if domain_id:
        rationale.append("领域识别为 %s（%s），命中领域关键词 %d 个" % (domains[domain_id]["name"], domain_id, domain_best))
        rationale.append("领域先验方法 = %s" % domains[domain_id].get("default_method"))
    else:
        rationale.append("未命中内置领域种子库，按方法关键词回退路由")
    if keyword_hits.get(primary):
        rationale.append("主方法关键词命中：" + "、".join(keyword_hits[primary]))
    if ev2:
        rationale.append("目录证据：%d 条 awesome-environment 条目（如 %s）" % (len(ev2), ev2[0]["title"]))
    rationale.append("输出格式=%s，任务数=%d" % (fmt, n))

    plan = []
    if domain_id and domains[domain_id].get("tasks"):
        pool = list(domains[domain_id]["tasks"])
        while len(pool) < n:
            k = len(pool) + 1
            pool.append({"task_id": "%s-extra-%d" % (domain_id, k),
                         "topic": "%s（变体 %d）" % (domains[domain_id]["name"], k),
                         "hint": "围绕领域 %s 构造一个新的有状态工具环境" % domains[domain_id]["name"]})
        for t in pool[:n]:
            plan.append({"task_id": t["task_id"], "method_id": t.get("method_id", primary),
                         "topic": t["topic"], "hint": t.get("hint", ""),
                         "domain": domain_id, "output_format": fmt})
    else:
        for i in range(n):
            plan.append({"task_id": "%s-task-%02d" % (primary, i + 1), "method_id": primary,
                         "topic": "%s（任务 %d）" % (intent[:60], i + 1),
                         "hint": "围绕意图自建一个有状态工具环境：状态 + 3-5 个工具 + 规则校验",
                         "domain": domain_id, "output_format": fmt})
    return {"intent": intent, "n_tasks": n, "output_format": fmt,
            "routing": {"domain": domain_id, "domain_name": (domains.get(domain_id) or {}).get("name"),
                        "primary_method": primary, "secondary_methods": secondary,
                        "scores": {k: round(v, 2) for k, v in ranking if v > 0},
                        "rationale": rationale, "catalog_evidence": ev2[:6]},
            "plan": plan}
