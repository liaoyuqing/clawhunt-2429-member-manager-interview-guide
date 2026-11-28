"""Acceptance tests for the deliverable set.

Each test maps to one numbered acceptance criterion of problem #2429, plus one
negative-control test that proves the checks can actually fail.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import count_checks as cc  # noqa: E402
import generate_guide as gg  # noqa: E402


@pytest.fixture(scope="module")
def data() -> dict:
    return cc.load_data()


@pytest.fixture(scope="module")
def texts() -> dict:
    return cc.guide_texts()


@pytest.fixture(scope="module")
def records(data, texts) -> list:
    return cc.run_checks(data, texts)


def by_item(records, ac, needle):
    hits = [r for r in records if r["ac"] == ac and needle in r["item"]]
    assert hits, "no record for %s / %s" % (ac, needle)
    return hits


# ---------- AC1: 28–38 questions, 7 parts, full annotation per question -------

def test_ac1_question_total_in_range(data):
    total = len(data["questions"])
    assert 28 <= total <= 38, "question total %d out of 28–38" % total


def test_ac1_exactly_seven_parts_and_ids_contiguous(data):
    parts = sorted({q["part"] for q in data["questions"]})
    assert parts == [1, 2, 3, 4, 5, 6, 7]


def test_ac1_every_question_has_purpose_process_and_two_probes(data):
    known = {p["id"] for p in data["processes"]}
    for q in data["questions"]:
        assert q["purpose"].strip(), q["id"] + " missing purpose"
        assert q["process"] in known, q["id"] + " references unknown process"
        assert len(q["probes"]) >= 2, q["id"] + " has fewer than 2 probes"


def test_ac1_question_ids_are_sequential(data):
    ids = [q["id"] for q in data["questions"]]
    assert ids == ["Q%02d" % i for i in range(1, len(ids) + 1)]


def test_ac1_duration_sums_to_sixty_minutes(data):
    assert sum(cc.part_minutes(data).values()) == 60


def test_ac1_material_list_covers_minimum_and_masks_every_item(data):
    assert len(data["materials"]) >= 8
    assert all(m["mask"].strip() for m in data["materials"])


def test_ac1_every_process_is_referenced_by_a_question(data):
    used = {q["process"] for q in data["questions"]}
    assert used == {p["id"] for p in data["processes"]}


# ---------- AC2: four critical-incident questions, four distinct topics ------

def test_ac2_at_least_four_event_questions(data):
    events = [q for q in data["questions"] if "关键事件题" in q["tags"]]
    assert len(events) >= 4


@pytest.mark.parametrize("topic", ["成功撮合", "撮合失败", "会员流失", "投诉"])
def test_ac2_each_event_topic_covered(data, topic):
    hits = [q["id"] for q in data["questions"] if "关键事件题" in q["tags"] and topic in q["tags"]]
    assert len(hits) == 1, "%s covered by %s" % (topic, hits)


# ---------- AC3: at least five quantitative questions, each with ranges ------

def test_ac3_at_least_five_quant_questions(data):
    quant = [q for q in data["questions"] if "量化题" in q["tags"]]
    assert len(quant) >= 5


def test_ac3_every_quant_question_has_at_least_three_ranges(data):
    quant = [q for q in data["questions"] if "量化题" in q["tags"]]
    for q in quant:
        assert len(q["ranges"]) >= 3, q["id"]
        assert all(r.strip() for r in q["ranges"]), q["id"]


def test_ac3_range_blocks_visible_in_rendered_guide(data):
    text = (ROOT / "guide" / "interview-guide.md").read_text(encoding="utf-8")
    quant = [q for q in data["questions"] if "量化题" in q["tags"]]
    assert text.count("**区间选项**") == len(quant)


# ---------- AC4: price questions ask rules/levels only, no amounts -----------

def test_ac4_price_questions_exist_and_ask_rules_levels(data):
    price = [q for q in data["questions"] if "价格规则题" in q["tags"]]
    assert len(price) >= 1
    for q in price:
        blob = q["question"] + "".join(q["probes"])
        assert any(t in blob for t in ["权限", "层级", "审批", "规则", "上报"]), q["id"]


def test_ac4_no_amount_pattern_in_any_deliverable(texts):
    hits = []
    for name, text in texts.items():
        hits.extend(cc.scan_amounts(text, name))
    assert hits == [], hits


@pytest.mark.parametrize("sample", [
    "年费 12000 元",
    "折扣 8.5 折",
    "约 30% 的会员",
    "约 30 percent 的会员",
    "￥ 5,000",
    "RMB 12000",
    "12000 USD",
    "12000 dollars",
    "服务费 3 万元",
    "押金 5 千元",
    "押金 12000 港币",
])
def test_ac4_amount_scanner_catches_each_amount_family(sample):
    assert cc.scan_amounts(sample, "probe"), sample


def test_ac4_amount_scanner_ignores_amount_free_text():
    assert cc.scan_amounts("没有金额的一段话", "probe") == []
    assert cc.scan_amounts("价格与条款调整只问规则与审批层级，不记录数值", "probe") == []


# ---------- overall evidence log --------------------------------------------

def test_all_checks_pass(records):
    failed = [r for r in records if not r["ok"]]
    assert failed == [], failed
    assert len(records) >= 15


def test_ac_states_log_is_machine_readable(records):
    text = cc.format_ac_states(records)
    rows = [ln for ln in text.splitlines() if ln.startswith("AC") and ln.split(" | ", 1)[0][2:].isdigit()]
    assert len(rows) == len(records)
    for row in rows:
        assert len(row.split(" | ")) == 6, row


# ---------- regeneration & negative control --------------------------------

def test_regeneration_is_idempotent(tmp_path, data):
    before = {p.name: p.read_bytes() for p in (ROOT / "guide").glob("*.md")}
    gg.main()
    after = {p.name: p.read_bytes() for p in (ROOT / "guide").glob("*.md")}
    assert before == after


def test_checks_fail_when_question_total_exceeds_range(data, texts):
    broken = copy.deepcopy(data)
    template = copy.deepcopy(broken["questions"][0])
    for i in range(10):
        q = copy.deepcopy(template)
        q["id"] = "Q%02d" % (100 + i)
        broken["questions"].append(q)
    records = cc.run_checks(broken, texts)
    hit = by_item(records, "AC1", "题目总数")
    assert hit[0]["ok"] is False


def test_checks_fail_when_a_quant_question_loses_ranges(data, texts):
    broken = copy.deepcopy(data)
    for q in broken["questions"]:
        if "量化题" in q["tags"]:
            q["ranges"] = q["ranges"][:2]
            break
    records = cc.run_checks(broken, texts)
    hit = by_item(records, "AC3", "区间选项（≥3 段）")
    assert hit[0]["ok"] is False


def test_checks_fail_when_a_price_question_leaks_an_amount(data, texts):
    broken = copy.deepcopy(data)
    for q in broken["questions"]:
        if "价格规则题" in q["tags"]:
            q["probes"].append("这个折扣是 8.5 折吗？")
            break
    texts_broken = dict(texts)
    records = cc.run_checks(broken, texts_broken)
    leaked = by_item(records, "AC4", "价格题内不含任何金额字样")
    assert leaked[0]["ok"] is False
    assert "8.5 折" in leaked[0]["actual"]

