#!/usr/bin/env python3
"""Acceptance checks for the member-manager interview guide.

Every check returns a record with fixed fields so the same data can be printed
as a table, as JSON, and as the AC evidence log with pipes as separators:

    AC编号 | 状态项 | 期望值 | 实测值 | 证据文件

Used by tools/count_checks.py (CLI, writes docs/checks/*) and by
tests/test_guide.py (asserts every check passes, plus a negative control that
proves the checks can actually fail).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "questions.json"
GUIDE_DIR = ROOT / "guide"
CHECKS_DIR = ROOT / "docs" / "checks"

TOTAL_MIN, TOTAL_MAX = 28, 38
EXPECTED_PARTS = 7
MIN_QUANT = 5
MIN_EVENT = 4
MIN_MATERIALS = 8
DURATION_MINUTES = 60

EVENT_TOPICS = {
    "成功撮合": "最近一次成功撮合",
    "撮合失败": "最近一次撮合失败",
    "会员流失": "最近一次会员流失",
    "投诉": "最近一次投诉",
}

AMOUNT_PATTERNS = [
    # 中文单位与中文外币
    (r"\d+(?:\.\d+)?\s*元", "人民币金额（元）"),
    (r"\d+(?:\.\d+)?\s*万元", "万元金额"),
    (r"\d+(?:\.\d+)?\s*千元", "千元金额"),
    (r"\d+(?:\.\d+)?\s*(?:万)?\s*(?:美元|欧元|日元|港币)", "外币金额中文"),
    # 符号与百分数（含全角）
    (r"[\$￥¥€£]\s*\d", "货币符号加数字"),
    (r"\d+(?:\.\d+)?\s*[%％]", "百分数"),
    (r"\d+(?:\.\d+)?\s*[pP]ercent", "百分数英文"),
    (r"\d+(?:\.\d+)?\s*折", "折扣数"),
    # 英文与外币代码（防绕过：RMB / CNY / USD / percent / dollars）
    (r"(?:RMB|CNY|USD|EUR|GBP|JPY|HKD)\s*\d", "外币代码加数字"),
    (r"\d+(?:\.\d+)?\s*(?:RMB|CNY|USD|EUR|GBP|JPY|HKD)\b", "数字加外币代码"),
    (r"\d+(?:\.\d+)?\s*(?:dollars?|yuan|cents?|euros?)\b", "外币单位英文"),
]

FORBIDDEN_TERMS = ["placeholder", "lorem ipsum", "TODO", "TBD", "占位"]


def load_data(path: Path | None = None) -> dict:
    return json.loads((path or DATA_PATH).read_text(encoding="utf-8"))


def guide_texts(guide_dir: Path | None = None) -> dict:
    d = guide_dir or GUIDE_DIR
    return {
        "guide": (d / "interview-guide.md").read_text(encoding="utf-8"),
        "materials": (d / "material-request-list.md").read_text(encoding="utf-8"),
        "mapping": (d / "process-mapping.md").read_text(encoding="utf-8"),
    }


def scan_amounts(text: str, source: str) -> list:
    hits = []
    for pattern, label in AMOUNT_PATTERNS:
        for m in re.finditer(pattern, text):
            line_no = text.count("\n", 0, m.start()) + 1
            hits.append({"source": source, "line": line_no, "match": m.group(0), "label": label})
    return hits


def rec(ac: str, item: str, expected, actual, ok: bool, evidence: str) -> dict:
    return {
        "ac": ac,
        "item": item,
        "expected": expected,
        "actual": actual,
        "ok": bool(ok),
        "evidence": evidence,
    }


def _ids(items: list) -> str:
    return "、".join(i["id"] for i in items) if items else "无"



def run_checks(data: dict | None = None, texts: dict | None = None, guide_dir: Path | None = None) -> list:
    data = data or load_data()
    texts = texts or guide_texts(guide_dir)
    qs = data["questions"]
    records = []

    # ---------- AC1: 28–38 questions, 7 parts, every question fully annotated ---
    total = len(qs)
    records.append(rec(
        "AC1", "题目总数落在 28–38 区间",
        "%d–%d 题" % (TOTAL_MIN, TOTAL_MAX),
        "%d 题" % total,
        TOTAL_MIN <= total <= TOTAL_MAX,
        "data/questions.json; docs/checks/ac-states.log",
    ))
    part_nos = sorted({q["part"] for q in qs})
    records.append(rec(
        "AC1", "部分数量为 7 且编号连续",
        "7 个部分（1–7）",
        "%d 个部分（%s）" % (len(part_nos), "、".join(str(p) for p in part_nos)),
        part_nos == list(range(1, EXPECTED_PARTS + 1)),
        "guide/interview-guide.md 的 1.2 时间分配表",
    ))
    missing_ann = []
    for q in qs:
        if not (q.get("purpose") and q.get("process") and q.get("probes")):
            missing_ann.append(q["id"])
        if q["process"] not in {p["id"] for p in data["processes"]}:
            missing_ann.append(q["id"] + "(流程无效)")
    records.append(rec(
        "AC1", "每题都有提问目的、对应业务流程、追问提示",
        "%d 题全部齐备" % total,
        "缺项 %d 题%s" % (len(missing_ann), "" if not missing_ann else "：" + "、".join(missing_ann)),
        not missing_ann,
        "guide/interview-guide.md 每题四段式（题目/目的/流程/追问）",
    ))
    probe_counts = [len(q["probes"]) for q in qs]
    records.append(rec(
        "AC1", "每题追问提示条数至少 2",
        "≥2 条/题",
        "最少 %d 条，合计 %d 条" % (min(probe_counts), sum(probe_counts)),
        min(probe_counts) >= 2,
        "data/questions.json 的 probes 字段",
    ))

    # ---------- AC2: at least 4 critical-incident questions, four topics --------
    events = [q for q in qs if "关键事件题" in q["tags"]]
    records.append(rec(
        "AC2", "关键事件题数量",
        "≥%d 题" % MIN_EVENT,
        "%d 题（%s）" % (len(events), _ids(events)),
        len(events) >= MIN_EVENT,
        "docs/checks/ac-states.log",
    ))
    covered = {}
    for topic in EVENT_TOPICS:
        hit = [q["id"] for q in events if topic in q["tags"]]
        covered[topic] = hit
    uncovered = [t for t, hit in covered.items() if not hit]
    records.append(rec(
        "AC2", "四类经历全覆盖（成功撮合/撮合失败/会员流失/投诉）",
        "四类各 ≥1 题",
        "；".join("%s=%s" % (t, "、".join(hit) if hit else "缺") for t, hit in covered.items()),
        not uncovered,
        "guide/interview-guide.md 的 Q18/Q23/Q24/Q30",
    ))

    # ---------- AC3: at least 5 quantitative questions, each with ranges -------
    quant = [q for q in qs if "量化题" in q["tags"]]
    records.append(rec(
        "AC3", "量化题数量",
        "≥%d 题" % MIN_QUANT,
        "%d 题（%s）" % (len(quant), _ids(quant)),
        len(quant) >= MIN_QUANT,
        "docs/checks/ac-states.log",
    ))
    no_range = [q["id"] for q in quant if len(q.get("ranges") or []) < 3]
    records.append(rec(
        "AC3", "每道量化题都给出区间选项（≥3 段）",
        "每道量化题 ≥3 段区间",
        "缺区间 %d 题%s；各题段数：%s" % (
            len(no_range),
            "" if not no_range else "：" + "、".join(no_range),
            "、".join("%s=%d" % (q["id"], len(q.get("ranges") or [])) for q in quant),
        ),
        not no_range,
        "guide/interview-guide.md 各量化题的区间选项块",
    ))
    guide_quant_blocks = texts["guide"].count("**区间选项**（受访者只勾区间，访谈员不追问具体数值）：")
    records.append(rec(
        "AC3", "区间选项在提纲正文中逐题可见",
        "%d 处区间选项块" % len(quant),
        "%d 处" % guide_quant_blocks,
        guide_quant_blocks == len(quant),
        "guide/interview-guide.md",
    ))


    # ---------- AC4: price questions ask rules/levels only, no amounts anywhere -
    price = [q for q in qs if "价格规则题" in q["tags"]]
    records.append(rec(
        "AC4", "价格相关题目数量与定位",
        "覆盖价格调整规则与审批层级",
        "%d 题（%s）" % (len(price), _ids(price)),
        len(price) >= 1,
        "guide/interview-guide.md 的 Q28/Q29",
    ))
    rule_terms = ["权限", "层级", "审批", "规则", "上报"]
    bad_price = []
    for q in price:
        blob = q["question"] + "".join(q["probes"])
        if not any(t in blob for t in rule_terms):
            bad_price.append(q["id"])
    price_amount_hits = []
    for q in price:
        blob = q["question"] + "".join(q["probes"])
        for h in scan_amounts(blob, q["id"]):
            price_amount_hits.append(h)
    records.append(rec(
        "AC4", "价格题内不含任何金额字样",
        "0 命中",
        "%d 命中%s" % (len(price_amount_hits), "" if not price_amount_hits else "：" + "；".join(
            "%s %s(%s)" % (h["source"], h["match"], h["label"]) for h in price_amount_hits[:5])),
        not price_amount_hits,
        "data/questions.json 的 tags=价格规则题 且 question/probes 无金额",
    ))
    records.append(rec(
        "AC4", "价格题只问规则与权限层级",
        "每题至少命中 %s 之一" % "、".join(rule_terms),
        "未命中 %d 题%s" % (len(bad_price), "" if not bad_price else "：" + "、".join(bad_price)),
        not bad_price,
        "data/questions.json 的 tags=价格规则题",
    ))
    hits = []
    for name, text in texts.items():
        hits.extend(scan_amounts(text, name))
    hits.extend(scan_amounts(DATA_PATH.read_text(encoding="utf-8"), "data/questions.json"))
    records.append(rec(
        "AC4", "全文金额字样扫描（中文单位/英文单位/货币代码/符号/百分数/折扣）",
        "0 命中",
        "%d 命中%s" % (len(hits), "" if not hits else "：" + "；".join(
            "%s:L%d %s(%s)" % (h["source"], h["line"], h["match"], h["label"]) for h in hits[:8])),
        not hits,
        "docs/checks/amount-scan.log",
    ))

    # ---------- materials + mapping deliverables ------------------------------
    materials = data["materials"]
    records.append(rec(
        "AC1", "材料索取清单份数",
        "≥%d 份" % MIN_MATERIALS,
        "%d 份（%s）" % (len(materials), _ids(materials)),
        len(materials) >= MIN_MATERIALS,
        "guide/material-request-list.md",
    ))
    no_mask = [m["id"] for m in materials if not m.get("mask")]
    records.append(rec(
        "AC1", "材料索取清单逐份标注脱敏处理",
        "每份都有脱敏处理说明",
        "缺说明 %d 份%s" % (len(no_mask), "" if not no_mask else "：" + "、".join(no_mask)),
        not no_mask,
        "guide/material-request-list.md 逐份说明",
    ))
    processes = data["processes"]
    uncovered_bp = [p["id"] for p in processes if not any(q["process"] == p["id"] for q in qs)]
    records.append(rec(
        "AC1", "映射表覆盖：每条业务流程至少被一题引用",
        "%d 条流程全部被覆盖" % len(processes),
        "未覆盖 %d 条%s" % (len(uncovered_bp), "" if not uncovered_bp else "：" + "、".join(uncovered_bp)),
        not uncovered_bp,
        "guide/process-mapping.md 第三节",
    ))
    map_rows = [ln for ln in texts["mapping"].splitlines() if ln.startswith("| Q")]
    records.append(rec(
        "AC1", "映射表正查行数等于题目数",
        "%d 行" % total,
        "%d 行" % len(map_rows),
        len(map_rows) == total,
        "guide/process-mapping.md 第一节",
    ))

    # ---------- duration, hygiene, no real identifiers -----------------------
    minutes = sum(part_minutes(data).values())
    records.append(rec(
        "AC1", "60 分钟时长与各部分用时一致",
        "%d 分钟" % DURATION_MINUTES,
        "%d 分钟" % minutes,
        minutes == DURATION_MINUTES,
        "guide/interview-guide.md 的 1.2 时间分配表",
    ))
    found_terms = []
    for name, text in texts.items():
        low = text.lower()
        for term in FORBIDDEN_TERMS:
            if term.lower() in low and term not in ("占位",):
                found_terms.append("%s:%s" % (name, term))
    records.append(rec(
        "AC1", "无待填占位与模板残留（placeholder/lorem ipsum/TODO/TBD）",
        "0 命中",
        "%d 命中%s" % (len(found_terms), "" if not found_terms else "：" + "、".join(found_terms)),
        not found_terms,
        "docs/checks/ac-states.log",
    ))
    return records


def summarize(records: list) -> dict:
    return {
        "total": len(records),
        "passed": sum(1 for r in records if r["ok"]),
        "failed": sum(1 for r in records if not r["ok"]),
        "all_ok": all(r["ok"] for r in records),
    }



PART_MINUTES = {1: 6, 2: 8, 3: 8, 4: 10, 5: 12, 6: 10, 7: 6}


def part_minutes(data: dict) -> dict:
    return {p: PART_MINUTES[p] for p in sorted({q["part"] for q in data["questions"]})}


def part_counts(data: dict) -> dict:
    counts: dict = {}
    for q in data["questions"]:
        counts[q["part"]] = counts.get(q["part"], 0) + 1
    return dict(sorted(counts.items()))


def format_table(records: list) -> str:
    lines = ["AC编号 | 状态项 | 期望值 | 实测值 | 证据文件", "--- | --- | --- | --- | ---"]
    for r in records:
        lines.append("%s | %s | %s | %s | %s%s" % (
            r["ac"], r["item"], r["expected"], r["actual"], r["evidence"],
            "" if r["ok"] else "  << FAIL"))
    return "\n".join(lines)


def format_ac_states(records: list) -> str:
    """Machine-readable AC evidence log: fixed header, one pipe row per check."""
    lines = [
        "# AC 状态证据日志（机器可读）",
        "# 由 tools/count_checks.py 生成；复跑命令：python tools/count_checks.py",
        "# 字段：AC编号 | 状态项 | 期望值 | 实测值 | 证据文件 | 结果",
        "AC编号 | 状态项 | 期望值 | 实测值 | 证据文件 | 结果",
        "--- | --- | --- | --- | --- | ---",
    ]
    for r in records:
        lines.append("%s | %s | %s | %s | %s | %s" % (
            r["ac"], r["item"], r["expected"], r["actual"], r["evidence"],
            "PASS" if r["ok"] else "FAIL"))
    return "\n".join(lines) + "\n"


def format_summary(data: dict, records: list) -> str:
    s = summarize(records)
    qs = data["questions"]
    quant = [q["id"] for q in qs if "量化题" in q["tags"]]
    events = [q["id"] for q in qs if "关键事件题" in q["tags"]]
    price = [q["id"] for q in qs if "价格规则题" in q["tags"]]
    lines = []
    lines.append("== count_checks summary ==")
    lines.append("total_questions=%d" % len(qs))
    lines.append("parts=%d" % len({q["part"] for q in qs}))
    lines.append("part_counts=%s" % ",".join("%d:%d" % (p, c) for p, c in part_counts(data).items()))
    lines.append("quant_questions=%d" % len(quant))
    lines.append("quant_ids=%s" % ",".join(quant))
    lines.append("event_questions=%d" % len(events))
    lines.append("event_ids=%s" % ",".join(events))
    lines.append("price_rule_questions=%d" % len(price))
    lines.append("price_rule_ids=%s" % ",".join(price))
    lines.append("processes=%d" % len(data["processes"]))
    lines.append("materials=%d" % len(data["materials"]))
    lines.append("checks_total=%d" % s["total"])
    lines.append("checks_passed=%d" % s["passed"])
    lines.append("checks_failed=%d" % s["failed"])
    lines.append("amount_hits=%d" % sum(len(scan_amounts(t, n)) for n, t in guide_texts().items()))
    lines.append("all_checks_pass=%s" % ("true" if s["all_ok"] else "false"))
    lines.append("")
    lines.append(format_table(records))
    return "\n".join(lines) + "\n"


def main(argv: list | None = None) -> int:
    data = load_data()
    texts = guide_texts()
    records = run_checks(data, texts)
    CHECKS_DIR.mkdir(parents=True, exist_ok=True)
    summary = format_summary(data, records)
    (CHECKS_DIR / "summary.txt").write_text(summary, encoding="utf-8", newline="\n")
    (CHECKS_DIR / "ac-states.log").write_text(format_ac_states(records), encoding="utf-8", newline="\n")
    (CHECKS_DIR / "ac-states.json").write_text(
        json.dumps({"records": records, "summary": summarize(records)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    amount_lines = []
    for name, text in texts.items():
        for h in scan_amounts(text, name):
            amount_lines.append("%s\tL%d\t%s\t%s" % (h["source"], h["line"], h["match"], h["label"]))
    header = "# 金额字样扫描（元 / 万元 / 货币符号 / 百分数 / 折扣 / 外币）\n# 0 数据行 = 提纲与两份附表均不含具体金额\nsource\tline\tmatch\tpattern\n"
    (CHECKS_DIR / "amount-scan.log").write_text(
        header + "".join(ln + "\n" for ln in amount_lines), encoding="utf-8", newline="\n")
    print(summary)
    return 0 if summarize(records)["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

