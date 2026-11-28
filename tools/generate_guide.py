#!/usr/bin/env python3
"""Render the interview-guide deliverables from data/questions.json.

Deterministic: the same input always produces byte-identical output, which
tests/test_guide.py::test_regeneration_is_idempotent relies on.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "questions.json"
GUIDE_DIR = ROOT / "guide"

PART_MINUTES = {1: 6, 2: 8, 3: 8, 4: 10, 5: 12, 6: 10, 7: 6}
DURATION_MINUTES = 60

PART_INTRO = {
    1: "开场先建立信任，确认职责边界与负荷，让后续流程描述都能落到具体的人与具体的权限上。本部分不追问敏感信息。",
    2: "本部分围绕档案里有什么、放在哪、谁在改展开。请受访者边打开系统边回答，访谈员记录字段名而不是字段值。",
    3: "本部分从招商签约的最后一刻接起，一直问到会员第一次真正用上权益。重点是交接物、开通步骤与卡点责任人。",
    4: "本部分是服务履约主线：需求从哪里进来、怎么记、多久回、投诉怎么升级。Q18 为关键事件题，请留足 4 分钟。",
    5: "本部分是撮合业务核心，题量最多。先问常规路径（Q20–Q22），再用成功与失败两个关键事件对照（Q23、Q24），最后用 Q25 收口产出量。",
    6: "本部分涉及续约与流失。价格类问题（Q28、Q29）只问规则与权限层级，出现具体数值时按 1.3 第 4 条处理。",
    7: "收尾部分盘点工具栈与跨部门交接，最后用 Q34 让受访者自己排序痛点，作为需求优先级的直接输入。",
}


def load() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def grouped(data: dict) -> dict:
    groups: dict = {}
    for q in data["questions"]:
        groups.setdefault(q["part"], []).append(q)
    return groups


def part_minutes(data: dict) -> dict:
    groups = grouped(data)
    return {p: PART_MINUTES[p] for p in sorted(groups)}


def processes_by_id(data: dict) -> dict:
    return {p["id"]: p for p in data["processes"]}


def render_question(q: dict, processes: dict) -> list:
    lines = []
    lines.append("### %s · %s" % (q["id"], q["title"]))
    lines.append("")
    lines.append("**题型**：%s" % " ｜ ".join(q["tags"]))
    lines.append("")
    lines.append("**题目**：%s" % q["question"])
    lines.append("")
    lines.append("**提问目的**：%s" % q["purpose"])
    lines.append("")
    bp = processes[q["process"]]
    lines.append("**对应业务流程**：%s %s（%s）" % (bp["id"], bp["name"], bp["stage"]))
    lines.append("")
    lines.append("**追问提示**：")
    lines.append("")
    for i, probe in enumerate(q["probes"], start=1):
        lines.append("%d. %s" % (i, probe))
    lines.append("")
    if "ranges" in q:
        lines.append("**区间选项**（受访者只勾区间，访谈员不追问具体数值）：")
        lines.append("")
        for opt in q["ranges"]:
            lines.append("- %s" % opt)
        lines.append("")
    return lines


APPENDIX_BLOCK = [
    "## 附录 A · 材料索取清单（摘要）",
    "",
    "完整清单（含建议字段、脱敏处理、交付格式）见 `guide/material-request-list.md`。索取时整表发出，逐份标注“已提供 / 待补 / 不适用”。",
    "",
    "| 编号 | 材料 | 索取目的 |",
    "| --- | --- | --- |",
]


def appendix_rows(data: dict) -> list:
    rows = []
    for m in data["materials"]:
        rows.append("| %s | %s | %s |" % (m["id"], m["name"], m["why"]))
    return rows



def render_guide(data: dict) -> str:
    parts = data["parts"]
    groups = grouped(data)
    processes = processes_by_id(data)
    total = len(data["questions"])
    quant = [q for q in data["questions"] if "量化题" in q["tags"]]
    events = [q for q in data["questions"] if "关键事件题" in q["tags"]]
    price = [q for q in data["questions"] if "价格规则题" in q["tags"]]
    minutes = part_minutes(data)
    out = []
    out.append("# 会员经理岗位半结构化访谈提纲（60 分钟）")
    out.append("")
    out.append("> 适用阶段：Stage i 蓝图与命名 · 模块：调研与访谈工具  ")
    out.append("> 版本：v1.0 ｜ 适用岗位：会员经理（会员服务 / 撮合 / 续约）  ")
    out.append("> 配套交付物：`guide/material-request-list.md`（材料索取清单）、`guide/process-mapping.md`（题目与业务流程映射表）")
    out.append("")
    out.append("| 项目 | 取值 |")
    out.append("| --- | --- |")
    out.append("| 单次访谈时长 | %d 分钟 |" % DURATION_MINUTES)
    out.append("| 结构 | %d 个部分 |" % len(parts))
    out.append("| 题目总数 | %d 题 |" % total)
    out.append("| 量化题（均附区间选项） | %d 题 |" % len(quant))
    out.append("| 关键事件题 | %d 题 |" % len(events))
    out.append("| 价格规则题（只问规则与权限层级） | %d 题 |" % len(price))
    out.append("| 对应业务流程 | %d 条 |" % len(data["processes"]))
    out.append("| 材料索取清单 | %d 份 |" % len(data["materials"]))
    out.append("")
    out.append("本提纲只使用虚构的岗位场景描述，不采集任何真实个人信息与企业信息，也不记录任何具体金额。")
    out.append("")
    out.append("## 一、使用说明")
    out.append("")
    out.append("### 1.1 访谈前准备")
    out.append("")
    out.append("1. 提前 3 个工作日把材料索取清单（附录 A）发给受访者所在部门，请按脱敏要求准备。")
    out.append("2. 预约 60 分钟不被打断的时段，尽量安排在受访者工位附近的会议室，便于其随时打开系统对照说明。")
    out.append("3. 说明用途与边界：只用于流程梳理；录音需当场征得同意；记录中不出现企业名称、真实人名与任何具体金额。")
    out.append("4. 打印本提纲一份，另一份留给受访者做补充批注。")
    out.append("")
    out.append("### 1.2 60 分钟时间分配")
    out.append("")
    out.append("| 部分 | 主题 | 题号 | 题量 | 建议用时 |")
    out.append("| --- | --- | --- | --- | --- |")
    for p in parts:
        qs = groups[p["no"]]
        ids = "%s–%s" % (qs[0]["id"], qs[-1]["id"])
        out.append("| 第 %d 部分 | %s | %s | %d 题 | %d 分钟 |" % (p["no"], p["title"], ids, len(qs), minutes[p["no"]]))
    out.append("| 合计 | — | Q01–Q%02d | %d 题 | %d 分钟 |" % (total, total, sum(minutes.values())))
    out.append("")
    out.append("### 1.3 访谈中的操作规则")
    out.append("")
    out.append("1. **先开放、后收敛**：每题先让受访者自由叙述，再按追问提示收敛到具体动作与具体时间点。")
    out.append("2. **问过程不问评价**：追问上一次你是怎么做的，而不是问你觉得这个流程好不好。")
    out.append("3. **量化题只勾区间**：受访者给出区间即可，不追问精确数字；受访者主动说出精确数字时，记录为对应区间，不回写具体值。")
    out.append("4. **价格类问题只问规则与层级**：见 Q28、Q29，只确认谁能定、报到哪一层、什么条件必须上报；任何具体金额、比例、折扣都不记录。受访者说出具体数值时，访谈员复述为按你们的分层规则处理，记录留空。")
    out.append("5. **关键事件按时间线追问**：Q18、Q23、Q24、Q30 四题按发生—发现—动作—结果—留痕五段式追问，每段至少落到一个具体时间点或具体动作。")
    out.append("")
    out.append("### 1.4 访谈后 24 小时内整理")
    out.append("")
    out.append("1. 按题号把录音整理成结构化笔记，每题一段，段落标题用题号。")
    out.append("2. 把本次访谈中新出现的流程节点补进映射表，并在流程环节列标注新发现。")
    out.append("3. 把受访者提到但未提供的材料补进材料索取清单，标注待补。")
    out.append("4. 脱敏复核：全文检索企业名、人名、联系方式、金额，命中即为不合格记录，须重写。")
    out.append("")
    out.append("## 二、题目总览")
    out.append("")
    out.append("| 部分 | 主题 | 题量 | 建议用时 | 覆盖业务流程 |")
    out.append("| --- | --- | --- | --- | --- |")
    for p in parts:
        qs = groups[p["no"]]
        bps = []
        for q in qs:
            if q["process"] not in bps:
                bps.append(q["process"])
        out.append("| 第 %d 部分 | %s | %d 题 | %d 分钟 | %s |" % (p["no"], p["title"], len(qs), minutes[p["no"]], "、".join(bps)))
    out.append("")
    base_n = len([q for q in data["questions"] if "基础题" in q["tags"]])
    out.append("题型分布：基础题 %d 题、量化题 %d 题、关键事件题 %d 题、价格规则题 %d 题，一题可带多个题型标签。" % (base_n, len(quant), len(events), len(price)))
    out.append("")
    out.append("关键事件题覆盖的四类经历：最近一次成功撮合（Q23）、最近一次撮合失败（Q24）、最近一次会员流失（Q30）、最近一次投诉（Q18）。")
    out.append("")
    out.append("## 三、访谈提纲正文")
    out.append("")
    for p in parts:
        qs = groups[p["no"]]
        bps = []
        for q in qs:
            if q["process"] not in bps:
                bps.append(q["process"])
        out.append("## 第%d部分 · %s" % (p["no"], p["title"]))
        out.append("")
        out.append("> 题量 %d ｜ 建议用时 %d 分钟 ｜ 覆盖业务流程 %s" % (len(qs), minutes[p["no"]], "、".join(bps)))
        out.append("")
        out.append(PART_INTRO[p["no"]])
        out.append("")
        for q in qs:
            out.extend(render_question(q, processes))
    out.extend(APPENDIX_BLOCK)
    out.extend(appendix_rows(data))
    out.append("")
    out.append("## 附录 B · 题目与业务流程映射（摘要）")
    out.append("")
    out.append("完整正查与反查表见 `guide/process-mapping.md`；下列为流程到题目的反查摘要。")
    out.append("")
    out.append("| 业务流程 | 流程名称 | 环节 | 覆盖题号 |")
    out.append("| --- | --- | --- | --- |")
    for bp in data["processes"]:
        ids = [q["id"] for q in data["questions"] if q["process"] == bp["id"]]
        out.append("| %s | %s | %s | %s |" % (bp["id"], bp["name"], bp["stage"], "、".join(ids)))
    out.append("")
    text = "\n".join(out).rstrip() + "\n"
    return text



def render_materials(data: dict) -> str:
    out = []
    out.append("# 材料索取清单（会员经理岗位访谈配套）")
    out.append("")
    out.append("> 用途：访谈前 3 个工作日发出，请受访部门按脱敏处理列准备；所有材料只用于流程梳理，不留存原件。  ")
    out.append("> 份数：%d 份 ｜ 全部材料须脱敏：企业名称→编号，人名→岗位＋编号，联系方式掩码，金额与折扣字段整列删除。" % len(data["materials"]))
    out.append("")
    out.append("| 编号 | 材料名称 | 索取目的 | 交付格式 | 状态 |")
    out.append("| --- | --- | --- | --- | --- |")
    for m in data["materials"]:
        out.append("| %s | %s | %s | %s | 待提供 |" % (m["id"], m["name"], m["why"], m["form"]))
    out.append("")
    out.append("## 逐份说明")
    out.append("")
    for m in data["materials"]:
        out.append("### %s · %s" % (m["id"], m["name"]))
        out.append("")
        out.append("**索取目的**：%s" % m["why"])
        out.append("")
        out.append("**建议字段（脱敏后）**：%s" % m["fields"])
        out.append("")
        out.append("**脱敏处理**：%s" % m["mask"])
        out.append("")
        out.append("**交付格式**：%s" % m["form"])
        out.append("")
    out.append("## 通用脱敏规则")
    out.append("")
    out.append("1. 企业名称一律替换为 `ORG-001` 形式的编号，编号与真实企业的对照表不随材料提供。")
    out.append("2. 人名只保留岗位，如会员经理 A、招商 B；手机号只保留前三位与后两位，其余掩码。")
    out.append("3. 任何金额、折扣、返点、补偿数值整列删除；确需体现差异时只保留调整类型与审批层级两列。")
    out.append("4. 自由文本备注列默认删除；确需保留时由提供方先做人工脱敏并签字确认。")
    out.append("5. 涉及合同扫描件的只提供条款页，价格条款整段遮蔽。")
    out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_mapping(data: dict) -> str:
    processes = data["processes"]
    qs = data["questions"]
    out = []
    out.append("# 题目与业务流程映射表")
    out.append("")
    out.append("> 用途：把 %d 道题逐题挂到 %d 条业务流程上，保证每条流程至少被一题覆盖，也保证每题都有明确的流程落点。" % (len(qs), len(processes)))
    out.append("")
    out.append("## 一、题目到流程（正查）")
    out.append("")
    out.append("| 题号 | 题目标题 | 部分 | 题型 | 业务流程 | 流程环节 | 该题的流程落点 |")
    out.append("| --- | --- | --- | --- | --- | --- | --- |")
    pmap = processes_by_id(data)
    for q in qs:
        bp = pmap[q["process"]]
        out.append("| %s | %s | 第 %d 部分 | %s | %s %s | %s | %s |" % (
            q["id"], q["title"], q["part"], "、".join(q["tags"]), bp["id"], bp["name"], bp["stage"], bp["focus"]))
    out.append("")
    out.append("## 二、流程到题目（反查）")
    out.append("")
    out.append("| 业务流程 | 流程名称 | 环节 | 输入 | 输出 | 关键记录物 | 覆盖题号 |")
    out.append("| --- | --- | --- | --- | --- | --- | --- |")
    for bp in processes:
        ids = [q["id"] for q in qs if q["process"] == bp["id"]]
        out.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            bp["id"], bp["name"], bp["stage"], bp["input"], bp["output"], bp["artifact"], "、".join(ids)))
    out.append("")
    out.append("## 三、覆盖度核对")
    out.append("")
    uncovered = [bp["id"] for bp in processes if not any(q["process"] == bp["id"] for q in qs)]
    out.append("- 流程条数：%d；被至少一题覆盖：%d；未覆盖：%d。" % (len(processes), len(processes) - len(uncovered), len(uncovered)))
    out.append("- 未被任何题目引用的流程：%s。" % ("无" if not uncovered else "、".join(uncovered)))
    out.append("- 材料清单与流程的对应：M01→BP-01/BP-02，M02→BP-05/BP-06，M03→BP-07/BP-08/BP-09，M04→BP-10/BP-11，M05→BP-06，M06→BP-01，M07→BP-00，M08→BP-04，M09→BP-13，M10→BP-03，M11→BP-12，M12→BP-13。")
    out.append("- 关键事件题与流程的对应：Q18→BP-06（投诉），Q23→BP-09（成功撮合），Q24→BP-09（撮合失败），Q30→BP-12（会员流失）。")
    out.append("")
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    data = load()
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        GUIDE_DIR / "interview-guide.md": render_guide(data),
        GUIDE_DIR / "material-request-list.md": render_materials(data),
        GUIDE_DIR / "process-mapping.md": render_mapping(data),
    }
    for path in sorted(files):
        files[path] and path.write_text(files[path], encoding="utf-8", newline="\n")
    for path in sorted(files):
        print("wrote %s (%d bytes)" % (path.relative_to(ROOT).as_posix(), path.stat().st_size))
    print("questions=%d parts=%d processes=%d materials=%d" % (
        len(data["questions"]), len(data["parts"]), len(data["processes"]), len(data["materials"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

