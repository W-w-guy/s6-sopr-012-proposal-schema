# -*- coding: utf-8 -*-
"""由 engine 生成 JSON Schema（draft 2020-12）。字段顺序即 FIELDS 顺序。"""
import json

import engine as E

TITLE = "SOP 改进提案（SOP Improvement Proposal）"
DESC = ("SOP 改进提案的统一格式，供一线员工、SOP 负责人与复盘会议共用。"
        "由 pkg/engine.py 的字段清单生成，Markdown 模板与字段对照表同源。")

# change_type 的逐值条件约束：写成 if/then，使 Schema 与 validator 口径一致
CT_CONDITIONS = {
    "add_step": {"properties": {"change_detail": {"items": {
        "properties": {"before": {"enum": [None, ""]},
                       "after": {"type": ["string", "object"]}},
        "required": ["after"]}}}},
    "remove_step": {"properties": {"change_detail": {"items": {
        "properties": {"before": {"type": ["string", "object"]},
                       "after": {"enum": [None, ""]}},
        "required": ["before"]}}}},
    "change_sla": {"properties": {"change_detail": {"items": {
        "required": ["before", "after"],
        "properties": {"before": {"type": "object", "required": ["sla_hours"]},
                       "after": {"type": "object", "required": ["sla_hours"]}}}}}},
    "change_owner_role": {"properties": {"change_detail": {"items": {
        "required": ["before", "after"],
        "properties": {"before": {"type": "object", "required": ["owner_role"]},
                       "after": {"type": "object", "required": ["owner_role"]}}}}}},
    "change_form_field": {"properties": {"change_detail": {"items": {
        "required": ["after"],
        "properties": {"after": {"type": "object", "required": ["form_field"]}}}}}},
    "other": {"properties": {"change_detail": {"items": {
        "required": ["description"],
        "properties": {"description": {"type": "string", "minLength": E.TEXT_MIN}}}}}},
    "reorder_steps": {"properties": {"change_detail": {"minItems": 2}}},
}


def _field_schema(name, typ):
    """逐字段给出类型约束（与 validator 的逐字段判定对齐）。"""
    if name in ("proposal_no", "base_version_no", "linked_review_no"):
        return {"$ref": "#/$defs/" + name}
    if typ == "array":
        if name == "evidence":
            return {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/evidence_item"}}
        if name == "change_detail":
            return {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/change_item"}}
        return {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1}}
    if typ == "object":
        return {"$ref": "#/$defs/expected_impact"}
    if name == "title":
        return {"type": "string", "minLength": E.TITLE_MIN, "maxLength": E.TITLE_MAX}
    if name in ("problem_statement", "risk_and_mitigation"):
        return {"type": "string", "minLength": E.TEXT_MIN}
    if name == "change_type":
        return {"type": "string", "enum": E.CHANGE_TYPE_VALUES}
    if name == "priority":
        return {"type": "string", "enum": E.PRIORITY_VALUES}
    return {"type": "string", "minLength": 1}


def build():
    props = {}
    for name, cn, typ, example, pat in E.FIELDS:
        s = _field_schema(name, typ)
        s = json.loads(json.dumps(s))  # 深拷贝
        s["title"] = cn
        s["description"] = "示例：%s" % example
        props[name] = s

    defs = {
        "proposal_no": {"type": "string", "pattern": E.FIELDS[0][4],
                        "description": "提案编号，形如 SOPP-2026-001"},
        "base_version_no": {"type": "string", "pattern": r"^v\d+$",
                            "description": "所针对 SOP 的基线版本号，形如 v3"},
        "linked_review_no": {"type": ["string", "null"], "pattern": r"^REV-\d{4}-\d{3}$",
                             "description": "关联复盘编号；P1/P2 必填，P3 可为 null"},
        "evidence_item": {
            "type": "object",
            "required": E.EVIDENCE_ITEM_KEYS,
            "additionalProperties": False,
            "properties": {
                "metric": {"type": "string", "minLength": 1, "description": "指标名"},
                "value": {"type": ["string", "number"], "description": "取值"},
                "period": {"type": "string", "minLength": 1, "description": "统计周期"},
                "source": {"type": "string", "minLength": 1, "description": "数据来源"},
            },
        },
        "change_item": {
            "type": "object",
            "required": ["step_no"],
            "properties": {
                "step_no": {"type": "string", "minLength": 1, "description": "步骤编号，如 S03"},
                "before": {"type": ["string", "object", "null"], "description": "变更前"},
                "after": {"type": ["string", "object", "null"], "description": "变更后"},
                "description": {"type": "string", "description": "change_type=other 时必填"},
            },
        },
        "expected_impact": {
            "type": "object",
            "required": E.IMPACT_KEYS,
            "additionalProperties": False,
            "properties": {
                "metric": {"type": "string", "minLength": 1},
                "current": {"type": ["string", "number"]},
                "target": {"type": ["string", "number"]},
                "observe_period": {"type": "string", "minLength": 1},
            },
        },
    }

    conds = []
    for ct, sub in CT_CONDITIONS.items():
        conds.append({"if": {"properties": {"change_type": {"const": ct}}, "required": ["change_type"]},
                      "then": sub})
    conds.append({"if": {"properties": {"priority": {"enum": ["P1", "P2"]}}, "required": ["priority"]},
                  "then": {"properties": {"linked_review_no": {"type": "string", "minLength": 1}},
                           "required": ["linked_review_no"]}})

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.invalid/schemas/sop-improvement-proposal.schema.json",
        "title": TITLE,
        "description": DESC,
        "type": "object",
        "additionalProperties": False,
        "required": E.REQUIRED,
        "properties": props,
        "$defs": defs,
        "allOf": conds,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2))
