# -*- coding: utf-8 -*-
"""独立于 verify 的 pytest 用例：从磁盘读产物、自己算期望值。

与 pkg/checks.py 的分工：checks 面向「给买家看的逐条证据」，
这里面向「回归」—— 用参数化把 14 个字段、8 个枚举值、3 个示例、5 个错误样例
逐个跑一遍，任何一处退化都会立刻红。
"""
import glob
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pkg"))
sys.path.insert(0, ROOT)

import engine as E          # noqa: E402
import validator as V       # noqa: E402

SCHEMA = json.load(open(os.path.join(ROOT, "proposal.schema.json"), encoding="utf-8"))
EXAMPLES = sorted(glob.glob(os.path.join(ROOT, "examples", "*.json")))
EXAMPLES = [p for p in EXAMPLES if os.path.basename(p) != "expected_errors.json"]
INVALID = sorted(glob.glob(os.path.join(ROOT, "examples", "invalid", "*.json")))
EXPECTED = json.load(open(os.path.join(ROOT, "examples", "expected_errors.json"), encoding="utf-8"))


def test_eight_change_types():
    assert len(E.CHANGE_TYPE_VALUES) == 8
    assert len(set(E.CHANGE_TYPE_VALUES)) == 8


@pytest.mark.parametrize("ct", ["add_step", "remove_step", "modify_step", "reorder_steps",
                                "change_sla", "change_owner_role", "change_form_field", "other"])
def test_change_type_in_both_places(ct):
    assert ct in E.CHANGE_TYPE_VALUES
    assert ct in SCHEMA["properties"]["change_type"]["enum"]


@pytest.mark.parametrize("pv", ["P1", "P2", "P3"])
def test_priority_has_written_standard(pv):
    st = E.PRIORITY_STANDARDS[pv]
    assert len(st["criteria"]) >= 2
    assert isinstance(st["sla_hours"], int) and st["sla_hours"] > 0
    assert isinstance(st["need_linked_review"], bool)


def test_priorities_are_distinct_and_ordered():
    crit = [tuple(E.PRIORITY_STANDARDS[p]["criteria"]) for p in ("P1", "P2", "P3")]
    assert len(set(crit)) == 3
    h = [E.PRIORITY_STANDARDS[p]["sla_hours"] for p in ("P1", "P2", "P3")]
    assert h == sorted(h) and len(set(h)) == 3


@pytest.mark.parametrize("n", range(14))
def test_field_is_in_schema_and_template(n):
    name = E.FIELD_NAMES[n]
    assert name in SCHEMA["properties"]
    tpl = open(os.path.join(ROOT, "template_proposal.md"), encoding="utf-8").read()
    assert ("`%s`" % name) in tpl
    assert name in SCHEMA["required"]


@pytest.mark.parametrize("path", EXAMPLES, ids=[os.path.basename(p) for p in EXAMPLES])
def test_example_passes_own_validator(path):
    assert V.validate(json.load(open(path, encoding="utf-8"))) == []


@pytest.mark.parametrize("path", EXAMPLES, ids=[os.path.basename(p) for p in EXAMPLES])
def test_example_passes_jsonschema(path):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator(SCHEMA).validate(json.load(open(path, encoding="utf-8")))


@pytest.mark.parametrize("path", INVALID, ids=[os.path.basename(p) for p in INVALID])
def test_invalid_reports_exactly_one_expected_error(path):
    name = os.path.basename(path)
    errs = V.validate(json.load(open(path, encoding="utf-8")))
    want = EXPECTED[name]
    assert len(errs) == 1, "只坏一处，必须恰报 1 处：%s" % errs
    assert errs[0][0] == want["pointer"]
    assert errs[0][1] == want["code"]


@pytest.mark.parametrize("path", INVALID, ids=[os.path.basename(p) for p in INVALID])
def test_invalid_also_fails_jsonschema(path):
    jsonschema = pytest.importorskip("jsonschema")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(SCHEMA).validate(json.load(open(path, encoding="utf-8")))


def test_script_exit_codes():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    ok = subprocess.run([sys.executable, "validate_proposal.py", "examples/01_add_step.json"],
                        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    assert ok.returncode == 0
    bad = subprocess.run([sys.executable, "validate_proposal.py", "examples/invalid"],
                         cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    assert bad.returncode == 1
    assert "E_REQUIRED" in bad.stdout and "E_ENUM" in bad.stdout


def test_modify_step_same_before_after_is_rejected_by_validator_only():
    """表达力边界：JSON Schema 表达不了「两字段不相等」，故只有校验器拦。"""
    doc = json.load(open(os.path.join(ROOT, "examples", "01_add_step.json"), encoding="utf-8"))
    doc["change_type"] = "modify_step"
    doc["change_detail"] = [{"step_no": "S01", "before": {"text": "A"}, "after": {"text": "A"}}]
    codes = [c for _, c, m in V.validate(doc) if "完全相同" in m]
    assert codes == ["E_CROSS"]
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator(SCHEMA).validate(doc)   # Schema 侧不报错


def test_markdown_template_sections_ordered():
    tpl = open(os.path.join(ROOT, "template_proposal.md"), encoding="utf-8").read()
    import re
    got = re.findall(r"^### (\d+)\. `([a-z_]+)`", tpl, re.M)
    assert [f for _, f in got] == E.FIELD_NAMES


# ============ 本轮返工新增：change_detail 逐步骤写变更前与变更后 + evidence 取值 0 ============

def _base():
    return json.load(open(os.path.join(ROOT, "examples", "01_add_step.json"), encoding="utf-8"))


def _doc(ct, detail):
    d = _base()
    d["change_type"] = ct
    d["change_detail"] = detail
    return d


def _schema_ok(doc):
    jsonschema = pytest.importorskip("jsonschema")
    return not list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(doc))


def test_schema_change_item_requires_before_and_after():
    req = SCHEMA["$defs"]["change_item"]["required"]
    assert req == ["step_no", "before", "after"]
    assert "nonempty_value" in SCHEMA["$defs"] and "empty_value" in SCHEMA["$defs"]


CT_VALID = {
    "add_step": [{"step_no": "S05", "before": None, "after": {"text": "新步骤"}}],
    "remove_step": [{"step_no": "S05", "before": {"text": "旧步骤"}, "after": None}],
    "modify_step": [{"step_no": "S05", "before": {"text": "旧"}, "after": {"text": "新"}}],
    "reorder_steps": [{"step_no": "S01", "before": "A,B", "after": "B,A"},
                      {"step_no": "S02", "before": "C", "after": "C"}],
    "change_sla": [{"step_no": "S02", "before": {"sla_hours": 8}, "after": {"sla_hours": 2}}],
    "change_owner_role": [{"step_no": "S02", "before": {"owner_role": "sales"},
                           "after": {"owner_role": "contract_specialist"}}],
    "change_form_field": [{"step_no": "S02", "before": {"form_field": "旧字段"},
                           "after": {"form_field": "新字段"}}],
    "other": [{"step_no": "S01", "before": "现状", "after": "改后",
               "description": "这是一个超过十个字的说明文字"}],
}


@pytest.mark.parametrize("ct", list(CT_VALID))
def test_valid_change_detail_passes_both_paths(ct):
    doc = _doc(ct, CT_VALID[ct])
    assert V.validate(doc) == []
    assert _schema_ok(doc)


@pytest.mark.parametrize("ct", list(CT_VALID))
def test_missing_before_key_rejected_by_both_paths(ct):
    d = _doc(ct, CT_VALID[ct])
    d["change_detail"] = [dict(it) for it in d["change_detail"]]
    for it in d["change_detail"]:
        it.pop("before")
    assert len(V.validate(d)) >= 1
    assert not _schema_ok(d)


@pytest.mark.parametrize("ct", list(CT_VALID))
def test_missing_after_key_rejected_by_both_paths(ct):
    d = _doc(ct, CT_VALID[ct])
    d["change_detail"] = [dict(it) for it in d["change_detail"]]
    for it in d["change_detail"]:
        it.pop("after")
    assert len(V.validate(d)) >= 1
    assert not _schema_ok(d)


@pytest.mark.parametrize("ct", ["modify_step", "reorder_steps", "change_sla", "change_owner_role",
                                "change_form_field", "other"])
def test_empty_before_or_after_rejected_by_both_paths(ct):
    """除 add_step 的 before、remove_step 的 after 之外，before/after 一律非空。"""
    base = [dict(it) for it in CT_VALID[ct]]
    for side in ("before", "after"):
        items = [dict(it) for it in base]
        items[0][side] = None
        d = _doc(ct, items)
        assert len(V.validate(d)) >= 1, (ct, side)
        assert not _schema_ok(d), (ct, side)


@pytest.mark.parametrize("ct,side", [("add_step", "after"), ("remove_step", "before")])
def test_add_remove_required_side_must_be_nonempty(ct, side):
    items = [dict(it) for it in CT_VALID[ct]]
    items[0][side] = None
    d = _doc(ct, items)
    assert len(V.validate(d)) >= 1
    assert not _schema_ok(d)


def test_evidence_value_zero_is_valid_not_missing():
    """取值 0（投诉数 0）是合法取值：两条路径都通过，不得被报成「缺少 value」。"""
    d = _base()
    d["evidence"] = [{"metric": "投诉数", "value": 0, "period": "2026-02", "source": "示例投诉台账"}]
    assert V.validate(d) == []
    assert _schema_ok(d)


def test_evidence_value_str_zero_is_valid():
    d = _base()
    d["evidence"] = [{"metric": "投诉数", "value": "0", "period": "2026-02", "source": "示例投诉台账"}]
    assert V.validate(d) == []
    assert _schema_ok(d)


def test_evidence_value_missing_or_null_is_rejected():
    d = _base()
    d["evidence"] = [{"metric": "投诉数", "period": "2026-02", "source": "示例投诉台账"}]
    errs = V.validate(d)
    assert any(p == "/evidence/0/value" and c == "E_ITEM_KEY" for p, c, _ in errs)
    assert not _schema_ok(d)
    d2 = _base()
    d2["evidence"] = [{"metric": "投诉数", "value": None, "period": "2026-02", "source": "示例投诉台账"}]
    assert any(p == "/evidence/0/value" for p, _, _ in V.validate(d2))
    assert not _schema_ok(d2)


def test_expected_impact_zero_valid_and_null_rejected():
    d = _base()
    d["expected_impact"] = {"metric": "投诉数", "current": 0, "target": 0, "observe_period": "4 周"}
    assert V.validate(d) == [] and _schema_ok(d)
    d2 = _base()
    d2["expected_impact"] = {"metric": "投诉数", "current": 1, "target": 0, "observe_period": None}
    assert any(p == "/expected_impact/observe_period" for p, _, _ in V.validate(d2))
    assert not _schema_ok(d2)
