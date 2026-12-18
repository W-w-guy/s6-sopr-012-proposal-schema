# -*- coding: utf-8 -*-
"""由 engine 生成 JSON Schema（draft 2020-12）。字段顺序即 FIELDS 顺序。"""
import json

import engine as E

TITLE = "SOP 改进提案（SOP Improvement Proposal）"
DESC = ("SOP 改进提案的统一格式，供一线员工、SOP 负责人与复盘会议共用。"
        "由 pkg/engine.py 的字段清单生成，Markdown 模板与字段对照表同源。")

# change_type 的逐值条件约束：写成 if/then，使 Schema 与 validator 口径一致。
# ★ 通口径：change_detail 每一项都必须写出 before 与 after（$defs/change_item 的 required），
#   只有类型本身决定为空的两处允许为空：add_step 的 before、remove_step 的 after。
#   「非空」在 draft 2020-12 里可以表达（minLength / minProperties），所以 Schema 里真的写了；
#   表达不了的只有「before 与 after 不相同」（属表达力边界，见 docs/field_mapping.md）。
def _nonempty_items(before, after, **extra):
    """把「每项 before/after 的取值约束」拼成 change_detail 的 then 分支。

    ★ extra 里的 properties 必须与 before/after 合并，不能整键覆盖 ——
      覆盖会把 before/after 的约束悄悄丢掉（第一版就是这样：other 的
      properties={"description": ...} 把 before/after 覆盖掉，Schema 于是放行了
      before=null 的 other 项，与校验器结论不一致）。
    """
    props = {"before": before, "after": after}
    props.update(extra.pop("properties", {}) or {})
    item = {"properties": props}
    item.update(extra)
    return {"properties": {"change_detail": {"items": item}}}


NONEMPTY = {"$ref": "#/$defs/nonempty_value"}
EMPTY = {"$ref": "#/$defs/empty_value"}
SLA_OBJ = {"type": "object", "required": ["sla_hours"],
           "properties": {"sla_hours": {"type": ["integer", "number"], "exclusiveMinimum": 0}}}
OWNER_OBJ = {"type": "object", "required": ["owner_role"],
             "properties": {"owner_role": {"type": "string", "minLength": 1}}}
FORM_OBJ = {"type": "object", "required": ["form_field"], "minProperties": 1,
            "properties": {"form_field": {"type": "string", "minLength": 1}}}

CT_CONDITIONS = {
    "add_step": _nonempty_items(EMPTY, NONEMPTY),
    "remove_step": _nonempty_items(NONEMPTY, EMPTY),
    "modify_step": _nonempty_items(NONEMPTY, NONEMPTY),
    "reorder_steps": {"properties": {"change_detail": {"minItems": 2, "items": {
        "properties": {"before": NONEMPTY, "after": NONEMPTY}}}}},
    "change_sla": _nonempty_items(SLA_OBJ, SLA_OBJ),
    "change_owner_role": _nonempty_items(OWNER_OBJ, OWNER_OBJ),
    "change_form_field": _nonempty_items(NONEMPTY, FORM_OBJ),
    "other": _nonempty_items(NONEMPTY, NONEMPTY,
                             required=["description"],
                             properties={"description": {"type": "string", "minLength": E.TEXT_MIN}}),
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
        # ★ 每一项都必须写出 step_no / before / after 三个键（required）：
        #   「逐步骤写变更前与变更后」是工单【本单范围】原文要求；
        #   值能不能为空由 change_type 的 then 分支决定（只有 add_step 的 before、
        #   remove_step 的 after 允许为空）。
        "change_item": {
            "type": "object",
            "required": ["step_no", "before", "after"],
            "properties": {
                "step_no": {"type": "string", "minLength": 1, "description": "步骤编号，如 S03"},
                "before": {"type": ["string", "object", "null"],
                           "description": "变更前（仅 add_step 允许为空）"},
                "after": {"type": ["string", "object", "null"],
                          "description": "变更后（仅 remove_step 允许为空）"},
                "description": {"type": "string", "description": "change_type=other 时必填"},
            },
        },
        # 「非空 / 空」两种取值形态：draft 2020-12 能表达「非空」（minLength / minProperties），
        # 所以无需要求「不为空」的约束全部写进 Schema，与校验器逐条对齐。
        "nonempty_value": {
            "description": "非空取值：非空字符串或至少有一个键的对象",
            "anyOf": [{"type": "string", "minLength": 1},
                      {"type": "object", "minProperties": 1}],
        },
        "empty_value": {
            "description": "空取值：null 或空字符串",
            "enum": [None, ""],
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
