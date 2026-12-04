#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文远 wenyuan — GEO 审计与优化算子（单文件，纯标准库）

铭文：言之无文，行而不远（《左传·襄公二十五年》）
定位：把「让内容被 AI 引用」的方法论提炼成可执行算子——审计评分、
重写建议、AI 爬虫可达性检查、引用基线记录。

独立重写，无代码血缘。方法论致谢上游 notfair-plugin（nowork-studio，
MIT）及其引用的学术来源：Princeton/GA Tech GEO（KDD 2024,
arXiv:2311.09735）、AutoGEO（CMU, ICLR 2026）、C-SEO Bench（NeurIPS 2025）。

边界（如实声明）：
- 评分是「就绪度」启发式，与真实引用概率无校准关系；
- 爬虫检查基于传入的 robots.txt 文本，不做真实网络抓取；
- 引擎打法（各 AI 引擎偏好）为经验规则，随引擎演化会过时。
"""

import json
import re
import sys
import os
import time
from urllib.parse import urlparse

# ---------------------------------------------------------------- 常量

PILLARS = {
    "evidence": {"weight": 0.35, "name": "证据密度"},
    "structure": {"weight": 0.25, "name": "结构与位置"},
    "authority": {"weight": 0.25, "name": "权威信号"},
    "crawlability": {"weight": 0.15, "name": "AI 可达性"},
}

# AI 搜索爬虫（区别于训练爬虫）
AI_SEARCH_CRAWLERS = {
    "OAI-SearchBot": "ChatGPT 搜索",
    "Claude-SearchBot": "Claude 搜索",
    "PerplexityBot": "Perplexity",
    "bingbot": "Bing/Copilot",
    "Googlebot": "Google AI Overviews",
}
TRAINING_CRAWLERS = {
    "GPTBot": "OpenAI 模型训练",
    "ClaudeBot": "Anthropic 模型训练",
    "Google-Extended": "Gemini 训练/接地",
    "Perplexity-User": "Perplexity 用户触发抓取",
    "ChatGPT-User": "ChatGPT 用户触发抓取",
}

# 硬失败反模式（检测到即扣分并标记）
HARD_FAIL_PATTERNS = [
    (r"according to a \d{4} study(?!.*https?://)", "疑似编造引证：「据某年研究」无可核来源"),
    (r"experts estimate|surveys show(?!.*https?://)", "疑似编造引证：「专家估计/调查显示」无可核来源"),
]

# 软失败反模式
SOFT_FAIL_PATTERNS = [
    (r"in today's (rapidly evolving|ever-changing)", "AI 腔开场白（「在当今快速发展的时代」），建议删除"),
    (r"\b(leading| premier) company\b", "模糊实体（「领先公司」），请具体化或删除"),
    (r"studies show(?!.*https?://)", "模糊归因（「研究表明」），请给出真实来源"),
    (r"the (best|most comprehensive) ", "无支撑最高级，请用数据背书或删除"),
]

# ---------------------------------------------------------------- 文本统计

_SENT_SPLIT = re.compile(r"(?<!\d)\.(?!\d)|[!?。！？]+")
_WORD = re.compile(r"[A-Za-z0-9\u4e00-\u9fff]+")

def _sentences(text):
    return [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]

def _words(text):
    return _WORD.findall(text)

def _has_url(s):
    if re.search(r"https?://", s):
        return True
    # 可溯源标识也算：arXiv 号、DOI
    return bool(re.search(r"arXiv:\d{4}\.\d{4,5}|10\.\d{4,}/", s, re.I))

def _has_number_with_unit(s):
    return bool(re.search(r"\d+(\.\d+)?\s?(%|percent|x|倍|万|亿|k|m|bn|billion|million|dollars?|usd|元|美元|人|年|天|小时|个|轮|条|次|minutes?|hours?|days?)(?![A-Za-z])", s, re.I))

_NAMED_SOURCE = re.compile(
    r"\b[A-Z][a-z]+ (?:University|Institute|Research|Group|Labs?)\b"
    r"|\b(?:Pew|Forrester|McKinsey|Gartner|Statista|Princeton|MIT|Stanford|Harvard)\b"
    r"|\b(?:KDD|NeurIPS|ICLR|ICML|Nature|Science|arXiv)\b"
    r"|\b\d{4}\.\d{4,5}\b")

def _source_citations(s):
    """括号式引证（Source, Year）或具名来源。"""
    return len(re.findall(r"\([^)]*\b(?:19|20)\d{2}[^)]*\)", s)) + len(_NAMED_SOURCE.findall(s))

def _pawc_proxy(sentences):
    """PAWC 代理指标：首句权重最高（指数衰减）。返回首 20% 句子的证据密度。"""
    if not sentences:
        return 0.0
    n = len(sentences)
    head = max(1, n // 5)
    head_sents = sentences[:head]
    evidence = sum(1 for s in head_sents if _has_number_with_unit(s) or _has_url(s))
    return evidence / head

# ---------------------------------------------------------------- 审计

def _check_evidence(text, sents):
    checks = []
    n_num = sum(1 for s in sents if _has_number_with_unit(s))
    n_url = sum(1 for s in sents if _has_url(s))
    n_cite = sum(_source_citations(s) for s in sents)
    words = _words(text)
    checks.append(("数字+单位（可验证的量）", "pass" if n_num >= max(1, len(sents)//10) else ("partial" if n_num else "fail"),
                   f"{n_num} 处数字+单位"))
    checks.append(("可点击来源链接", "pass" if n_url >= max(1, len(words)//500) else ("partial" if n_url else "fail"),
                   f"{n_url} 处链接（目标 ≥1/500 词）"))
    n_quote = len(re.findall(r"[「\"][^」\"]{10,}[」\"]", text))
    checks.append(("真实引语（有名有姓）", "pass" if n_quote else ("partial" if n_cite else "fail"), f"{n_quote} 处引语"))
    checks.append(("具名机构/一手数据", "pass" if n_cite >= 2 else ("partial" if n_cite else "fail"), f"{n_cite} 处具名来源/括号引证"))
    return checks

def _check_structure(text, sents):
    checks = []
    first150 = " ".join(_words(text)[:150])
    checks.append(("首 150 词直给答案", "pass" if _has_number_with_unit(first150) or _has_url(first150) else "fail",
                   "首句应含可提取的证据（PAWC：首句权重 ≈5×尾句）"))
    has_tldr = bool(re.search(r"(TL;DR|要点|关键要点|Key Takeaways)", text, re.I))
    checks.append(("TL;DR/要点框", "pass" if has_tldr else "partial", "顶部给摘要框"))
    headings = re.findall(r"^#{1,6}\s", text, re.M)
    checks.append(("标题层级", "pass" if len(headings) >= 2 else ("partial" if headings else "fail"),
                   f"{len(headings)} 个标题"))
    has_table = "|" in text and text.count("|") >= 6
    has_list = bool(re.search(r"^\s*[\d]+[.)]\s", text, re.M))
    checks.append(("对比用表格/步骤用列表", "pass" if (has_table or has_list) else "partial",
                   f"表格:{has_table} 列表:{has_list}"))
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    avg_len = sum(len(_words(p)) for p in paras) / max(1, len(paras))
    checks.append(("段落长度 2–4 句", "pass" if avg_len <= 150 else "partial", f"平均 {avg_len:.0f} 词/段"))
    has_faq = bool(re.search(r"FAQ|常见问题", text, re.I))
    checks.append(("FAQ 节", "pass" if has_faq else "na", "可选：回答真实追问时加"))
    return checks

def _check_authority(text, sents):
    checks = []
    has_author = bool(re.search(r"(author|作者|written by|by )[::\s]", text, re.I)) or "sameAs" in text
    checks.append(("署名作者/发布方", "pass" if has_author else "fail", "匿名内容很少被引用"))
    has_date = bool(re.search(r"\b(19|20)\d{2}\b", text))
    checks.append(("时效日期", "pass" if has_date else "partial", "事实性内容标注核查日期"))
    has_method = bool(re.search(r"(methodology|方法|样本|sample|n=)", text, re.I))
    checks.append(("方法披露", "pass" if has_method else "partial", "样本量、口径、日期"))
    has_limits = bool(re.search(r"(limitation|局限|caveat|注意)", text, re.I))
    checks.append(("局限声明（抗幻觉信号）", "pass" if has_limits else "partial", "承认边界反而更可信"))
    first_party = bool(re.search(r"(we tested|our analysis|我们(测试|分析|实测))", text, re.I))
    checks.append(("一手经验标记", "pass" if first_party else "partial", "「我们实测了 N…」优于「专家说」"))
    return checks

def check_crawlability(robots_txt, url=""):
    """解析 robots.txt 文本，报告 AI 搜索爬虫的可达性。只读，不发请求。"""
    host = urlparse(url).netloc if url else "(未提供 URL)"
    lines = [l.strip() for l in (robots_txt or "").splitlines()]
    groups, cur_agents = [], []
    for line in lines:
        if not line or line.startswith("#"):
            continue
        m = re.match(r"(?i)user-agent\s*:\s*(.+)", line)
        if m:
            cur_agents.append(m.group(1).strip())
            continue
        m = re.match(r"(?i)(disallow|allow)\s*:\s*(.*)", line)
        if m and cur_agents:
            groups.append((cur_agents[:], m.group(1).lower(), m.group(2).strip()))
    report = {}
    for bot, role in AI_SEARCH_CRAWLERS.items():
        verdict, detail = "unknown", "robots.txt 中未见该爬虫的显式规则"
        for agents, kind, path in groups:
            if any(a.lower() == bot.lower() for a in agents):
                if kind == "disallow" and (path == "" or path == "/"):
                    verdict, detail = "blocked", "全站 Disallow"
                elif kind == "disallow":
                    verdict, detail = "partial", f"路径受限: {path}"
                elif kind == "allow":
                    verdict, detail = "allowed", f"显式 Allow: {path or '/'}"
                break
        report[bot] = {"surface": role, "verdict": verdict, "detail": detail}
    training = {}
    for bot, role in TRAINING_CRAWLERS.items():
        blocked = any(a.lower() == bot.lower() and kind == "disallow" and (path == "" or path == "/")
                      for agents, kind, path in groups for a in agents)
        training[bot] = {"role": role, "training_blocked": blocked}
    return {"host": host, "ai_search": report, "training": training,
            "note": "训练偏好应予保留；仅当目标页面本应可被搜索时，搜索爬虫被封才算问题"}

check_crawlability_alias = check_crawlability
crawl_check = check_crawlability  # 对外别名

def _check_crawl_from_text(text):
    """审计时若无 robots.txt，检查文中是否提及爬虫策略。"""
    has_robots_mention = bool(re.search(r"robots\.txt|OAI-SearchBot|PerplexityBot|Claude-SearchBot", text, re.I))
    return [("AI 爬虫策略说明", "pass" if has_robots_mention else "na",
             "完整检查请用 check_crawlability 传入 robots.txt")]

def audit(text, robots_txt=None, url=""):
    """四支柱加权评分 + 一票否决。返回 dict。"""
    sents = _sentences(text)
    checks = {
        "evidence": _check_evidence(text, sents),
        "structure": _check_structure(text, sents),
        "authority": _check_authority(text, sents),
        "crawlability": _check_crawl_from_text(text),
    }
    scores, findings = {}, []
    for key, cl in checks.items():
        vals = [v for _, v, _ in cl if v != "na"]
        if not vals:
            scores[key] = None
            continue
        pts = sum({"pass": 1.0, "partial": 0.5, "fail": 0.0}[v] for v in vals) / len(vals)
        scores[key] = round(pts * 100)
    total = 0.0
    weighted_any = False
    for key, meta in PILLARS.items():
        if scores[key] is None:
            findings.append(f"[{meta['name']}] 全部不适用，未计入总分")
            continue
        total += scores[key] * meta["weight"]
        weighted_any = True
    total = round(total) if weighted_any else None

    # 一票否决
    vetoes = []
    for pat, msg in HARD_FAIL_PATTERNS:
        if re.search(pat, text, re.I):
            vetoes.append(msg)
    if total is not None and vetoes:
        total = min(total, 60)
    if re.search(r"keyword (stuffing|stuff)", text, re.I):
        findings.append("检测到关键词堆砌迹象（Princeton 实测 −8%，停用）")

    # PAWC 代理
    pawc = round(_pawc_proxy(sents), 2)

    # 软失败
    soft = [msg for pat, msg in SOFT_FAIL_PATTERNS if re.search(pat, text, re.I)]

    band = ("80–100 就绪度高" if total and total >= 80 else
            "60–79 基础扎实，缺 1–3 个高杠杆信号" if total and total >= 60 else
            "40–59 需先做结构性修复" if total is not None else "证据不足，无法评分")
    return {
        "score": total, "band": band, "vetoes": vetoes,
        "pillar_scores": {PILLARS[k]["name"]: scores[k] for k in PILLARS},
        "pawc_head_density": pawc,
        "checks": {PILLARS[k]["name"]: [{"item": i, "verdict": v, "note": n} for i, v, n in cl]
                   for k, cl in checks.items()},
        "soft_issues": soft,
        "findings": findings,
        "disclaimer": "评分为就绪度启发式，与真实引用概率无校准关系（如实边界）",
    }

# ---------------------------------------------------------------- 重写建议

def suggest(text):
    """按优先级返回缺失的重写模式（六模式，来自 GEO 方法论）。"""
    sents = _sentences(text)
    recs = []
    first150 = " ".join(_words(text)[:150])
    if not (_has_number_with_unit(first150) or _has_url(first150)):
        recs.append(("P1 前置答案", "首句改为：具体数字＋单位＋真实来源＋年份＋三步预览。首句 PAWC 权重 ≈5×尾句。"))
    n_num = sum(1 for s in sents if _has_number_with_unit(s))
    if n_num < max(1, len(sents)//20):
        recs.append(("P2 补真实统计", "每个可量化的主张都配真实数字+来源+URL+样本量；找不到真实来源就删掉主张，不要留模糊表述。"))
    if not re.search(r"[「\"][^」\"]{10,}[」\"]", text):
        recs.append(("P3 补真实引语", "引用真实人物+真实机构+真实出版物（+年份+URL）；找不到就说明该主张非承重墙，可删。"))
    words = _words(text)
    if sum(1 for s in sents if _has_url(s)) < max(1, len(words)//500):
        recs.append(("P4 补引证", "≥1 引证/500 词，≥3 种来源类型（论文/政府数据/研究机构/一手数据），每条必须带可点 URL。"))
    if re.search(r"in today's (rapidly|ever)", text, re.I) or not re.search(r"[。.!?]\s*[A-Z]", text):
        recs.append(("P5 流畅度优化", "一段一个想法；长短句交替；主动语态；删掉不挣工资的词。最后做，先补证据。"))
    if "schema.org" not in text:
        recs.append(("P6 结构化标记", "文章类内容至少加 Article JSON-LD（headline/author+sameAs/datePublished/publisher）。"))
    if not recs:
        recs.append(("已达标", "六模式均已覆盖；用 measurement 建立引擎基线，跟踪真实引用。"))
    return [{"pattern": p, "action": a} for p, a in recs]

# ---------------------------------------------------------------- 基线

def _baseline_path(base_dir=None):
    return os.path.join(base_dir or os.path.dirname(os.path.abspath(__file__)), "baseline.jsonl")

def baseline_record(question, surface, mentioned=None, recommended=None, cited_url=None, note="", base_dir=None):
    """记录一次引擎基线观测（JSONL 追加，只增不改）。"""
    row = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "question": question, "surface": surface,
        "mentioned": mentioned, "recommended": recommended,
        "cited_url": cited_url, "note": note,
    }
    with open(_baseline_path(base_dir), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row

def baseline_summary(base_dir=None):
    """按 surface 汇总提及/推荐/引用率（unknown 不进分母）。"""
    path = _baseline_path(base_dir)
    if not os.path.exists(path):
        return {"total": 0, "by_surface": {}}
    agg = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            s = agg.setdefault(r["surface"], {"n": 0, "mentioned": 0, "recommended": 0, "cited": 0})
            s["n"] += 1
            for key in ("mentioned", "recommended"):
                if r.get(key) is True:
                    s[key] += 1
            if r.get("cited_url"):
                s["cited"] += 1
    out = {"total": sum(s["n"] for s in agg.values()), "by_surface": {}}
    for surf, s in agg.items():
        out["by_surface"][surf] = {
            "runs": s["n"],
            "mention_rate": round(s["mentioned"] / s["n"], 2),
            "recommend_rate": round(s["recommended"] / s["n"], 2),
            "citation_rate": round(s["cited"] / s["n"], 2),
        }
    return out

# ---------------------------------------------------------------- MCP stdio

TOOLS = [
    {"name": "geo_audit", "description": "GEO 就绪度审计：四支柱加权评分（证据密度35/结构25/权威25/可达性15）+一票否决+PAWC 代理。输入 text（页面/文章文本），可选 robots_txt 与 url。",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"}, "robots_txt": {"type": "string"}, "url": {"type": "string"}},
         "required": ["text"]}},
    {"name": "geo_suggest", "description": "按优先级返回缺失的六个重写模式（前置答案/补统计/补引语/补引证/流畅度/结构化标记）。",
     "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}},
    {"name": "crawl_check", "description": "解析 robots.txt 文本，报告各 AI 搜索爬虫（ChatGPT/Claude/Perplexity/Bing/Google）可达性与训练爬虫封锁状态。只读，不发请求。",
     "inputSchema": {"type": "object", "properties": {"robots_txt": {"type": "string"}, "url": {"type": "string"}},
                     "required": ["robots_txt"]}},
    {"name": "baseline_record", "description": "记录一次 AI 引擎引用基线观测（JSONL 只增）。",
     "inputSchema": {"type": "object", "properties": {
         "question": {"type": "string"}, "surface": {"type": "string"},
         "mentioned": {"type": "boolean"}, "recommended": {"type": "boolean"},
         "cited_url": {"type": "string"}, "note": {"type": "string"}},
         "required": ["question", "surface"]}},
    {"name": "baseline_summary", "description": "按引擎汇总提及率/推荐率/引用率（unknown 不进分母）。",
     "inputSchema": {"type": "object", "properties": {}}},
]

def _dispatch(name, args):
    if name == "geo_audit":
        return audit(args["text"], args.get("robots_txt"), args.get("url", ""))
    if name == "geo_suggest":
        return suggest(args["text"])
    if name == "crawl_check":
        return check_crawlability(args["robots_txt"], args.get("url", ""))
    if name == "baseline_record":
        return baseline_record(args["question"], args["surface"], args.get("mentioned"),
                               args.get("recommended"), args.get("cited_url"), args.get("note", ""))
    if name == "baseline_summary":
        return baseline_summary()
    raise ValueError(f"unknown tool: {name}")

def serve():
    """JSON-RPC 2.0 over stdio（零依赖 MCP）。"""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = {"jsonrpc": "2.0", "id": req.get("id")}
        method = req.get("method", "")
        if method == "initialize":
            resp["result"] = {"protocolVersion": "2024-11-05",
                              "capabilities": {"tools": {}},
                              "serverInfo": {"name": "wenyuan", "version": "0.1.0"}}
        elif method == "tools/list":
            resp["result"] = {"tools": TOOLS}
        elif method == "tools/call":
            params = req.get("params") or {}
            try:
                resp["result"] = {"content": [{"type": "text",
                                               "text": json.dumps(_dispatch(params.get("name", ""),
                                                                             params.get("args") or {}),
                                                                  ensure_ascii=False)}]}
            except Exception as e:
                resp["error"] = {"code": -32603, "message": str(e)}
        elif method == "notifications/initialized":
            continue
        else:
            if "id" in req:
                resp["error"] = {"code": -32601, "message": "method not found"}
            else:
                continue
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        serve()
    elif len(sys.argv) > 2 and sys.argv[1] == "audit":
        print(json.dumps(audit(open(sys.argv[2], encoding="utf-8").read()), ensure_ascii=False, indent=2))
    else:
        print("用法: wenyuan.py serve | wenyuan.py audit <file>", file=sys.stderr)
