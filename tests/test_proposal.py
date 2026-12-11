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
