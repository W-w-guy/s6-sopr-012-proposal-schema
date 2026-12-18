# -*- coding: utf-8 -*-
"""逐字段校验器：返回 [(JSON 指针, 错误码, 说明), ...]，空列表即通过。

★ 与 JSON Schema 是两条独立路径：Schema 交给 jsonschema 库按 draft 2020-12 判，
  这里是自己的逐字段实现。两条必须给出一致结论（verify 里有一条断言比对两者）。
"""
import re

import engine as E

CODES = {
    "E_REQUIRED": "缺少必填字段",
    "E_TYPE": "类型不符",
    "E_PATTERN": "格式不符",
    "E_ENUM": "取值不在枚举内",
    "E_LEN": "长度越界",
    "E_MINITEMS": "数组项数不足",
    "E_ITEM_KEY": "数组/对象项缺少子字段",
    "E_CROSS": "字段间约束不满足",
}


def _is_num(x):
    """JSON 数字（bool 在 JSON Schema 里不算 number，这里保持一致）。"""
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _nonempty(x):
    """before / after 的「非空」判定：非 None、非空字符串、非空对象。"""
    if x is None:
        return False
    if isinstance(x, str):
        return len(x) > 0
    if isinstance(x, dict):
        return len(x) > 0
    return False


def _present(d, k):
    """键存在且值不为 null —— 取值 0 / "" / False 都算「有值」，不是缺失。"""
    return k in d and d[k] is not None


def validate(doc):
    errs = []

    def err(path, code, msg):
        errs.append((path, code, msg))

    if not isinstance(doc, dict):
        return [("/", "E_TYPE", "顶层必须是 JSON 对象（现在是 %s）" % type(doc).__name__)]

    for name, cn, typ, example, pat in E.FIELDS:
        if name not in doc:
            err("/" + name, "E_REQUIRED", "缺少必填字段 %s（%s）" % (name, cn))
            continue
        v = doc[name]
        if name == "linked_review_no":
            if v is not None and not isinstance(v, str):
                err("/linked_review_no", "E_TYPE", "linked_review_no 必须是字符串或 null")
        elif typ == "array":
            if not isinstance(v, list):
                err("/" + name, "E_TYPE", "%s 必须是数组" % name)
        elif typ == "object":
            if not isinstance(v, dict):
                err("/" + name, "E_TYPE", "%s 必须是对象" % name)
        elif not isinstance(v, str):
            err("/" + name, "E_TYPE", "%s 必须是字符串" % name)

    for name, cn, typ, example, pat in E.FIELDS:
        if pat and isinstance(doc.get(name), str):
            if not re.match(pat, doc[name]):
                err("/" + name, "E_PATTERN",
                    "%s 必须匹配 %s（示例 %s），当前 %r" % (name, pat, example, doc[name]))

    ct = doc.get("change_type")
    if isinstance(ct, str) and ct not in E.CHANGE_TYPE_VALUES:
        err("/change_type", "E_ENUM",
            "change_type 必须是 %s 之一，当前 %r" % (" / ".join(E.CHANGE_TYPE_VALUES), ct))
    pr = doc.get("priority")
    if isinstance(pr, str) and pr not in E.PRIORITY_VALUES:
        err("/priority", "E_ENUM", "priority 必须是 %s 之一，当前 %r" % (" / ".join(E.PRIORITY_VALUES), pr))

    ti = doc.get("title")
    if isinstance(ti, str) and not (E.TITLE_MIN <= len(ti) <= E.TITLE_MAX):
        err("/title", "E_LEN", "title 长度必须 %d-%d 字，当前 %d 字" % (E.TITLE_MIN, E.TITLE_MAX, len(ti)))
    for name in ("problem_statement", "risk_and_mitigation"):
        v = doc.get(name)
        if isinstance(v, str) and len(v) < E.TEXT_MIN:
            err("/" + name, "E_LEN", "%s 至少 %d 字，当前 %d 字" % (name, E.TEXT_MIN, len(v)))

    ev = doc.get("evidence")
    if isinstance(ev, list):
        if len(ev) < 1:
            err("/evidence", "E_MINITEMS", "evidence 至少 1 项，当前 0 项")
        for i, it in enumerate(ev):
            base = "/evidence/%d" % i
            if not isinstance(it, dict):
                err(base, "E_TYPE", "evidence[%d] 必须是对象" % i)
                continue
            # ★ 判「键存在且值不为 null」，不用真值判定：取值 0（如「投诉数 0」）是合法取值，
            #   用 `if not it.get(k)` 会把它误报成「缺少 value」（与 Schema 的 type [string, number] 冲突）。
            for k in E.EVIDENCE_ITEM_KEYS:
                if not _present(it, k):
                    err(base + "/" + k, "E_ITEM_KEY", "evidence[%d] 缺少 %s" % (i, k))
                elif k in ("metric", "period", "source") and (
                        not isinstance(it[k], str) or not it[k].strip()):
                    err(base + "/" + k, "E_ITEM_KEY", "evidence[%d] 的 %s 必须是非空字符串" % (i, k))
                elif k == "value" and not (isinstance(it[k], str) or _is_num(it[k])):
                    err(base + "/" + k, "E_TYPE", "evidence[%d] 的 value 必须是字符串或数字" % i)

    imp = doc.get("expected_impact")
    if isinstance(imp, dict):
        for k in E.IMPACT_KEYS:
            if not _present(imp, k):
                err("/expected_impact/" + k, "E_ITEM_KEY", "expected_impact 缺少 %s" % k)
            elif k in ("metric", "observe_period") and (
                    not isinstance(imp[k], str) or not imp[k].strip()):
                err("/expected_impact/" + k, "E_ITEM_KEY",
                    "expected_impact 的 %s 必须是非空字符串" % k)
            elif k in ("current", "target") and not (isinstance(imp[k], str) or _is_num(imp[k])):
                err("/expected_impact/" + k, "E_TYPE",
                    "expected_impact 的 %s 必须是字符串或数字" % k)

    sites = doc.get("affected_site_ids")
    if isinstance(sites, list):
        if len(sites) < 1:
            err("/affected_site_ids", "E_MINITEMS", "affected_site_ids 至少 1 项")
        for i, s in enumerate(sites):
            if not isinstance(s, str) or not s.strip():
                err("/affected_site_ids/%d" % i, "E_TYPE", "affected_site_ids[%d] 必须是非空字符串" % i)

    cd = doc.get("change_detail")
    if isinstance(cd, list):
        if len(cd) < 1:
            err("/change_detail", "E_MINITEMS", "change_detail 至少 1 项")
        if ct == "reorder_steps" and len(cd) < 2:
            err("/change_detail", "E_CROSS", "reorder_steps 至少要 2 项才能表达顺序调整")
        for i, it in enumerate(cd):
            base = "/change_detail/%d" % i
            if not isinstance(it, dict):
                err(base, "E_TYPE", "change_detail[%d] 必须是对象" % i)
                continue
            if "step_no" not in it:
                err(base + "/step_no", "E_ITEM_KEY", "change_detail[%d] 缺少 step_no" % i)
            # ★ 每一步都必须写出 before 与 after（键必须在）——与 Schema 的
            #   $defs/change_item.required 对齐；只有 add_step 的 before、remove_step 的 after 可空。
            for side in ("before", "after"):
                if side not in it:
                    err("%s/%s" % (base, side), "E_ITEM_KEY",
                        "change_detail[%d] 缺少 %s（每一步都要写变更前与变更后）" % (i, side))
            b, a = it.get("before"), it.get("after")
            if ct == "add_step":
                if b not in (None, ""):
                    err(base + "/before", "E_CROSS", "add_step 的 before 必须为空")
                if not a:
                    err(base + "/after", "E_CROSS", "add_step 的 after 不能为空")
            elif ct == "remove_step":
                if not b:
                    err(base + "/before", "E_CROSS", "remove_step 的 before 不能为空")
                if a not in (None, ""):
                    err(base + "/after", "E_CROSS", "remove_step 的 after 必须为空")
            elif ct in ("modify_step", "reorder_steps", "change_sla", "change_owner_role",
                        "change_form_field", "other"):
                if not _nonempty(b):
                    err(base + "/before", "E_CROSS", "%s 的 before 不能为空" % ct)
                if not _nonempty(a):
                    err(base + "/after", "E_CROSS", "%s 的 after 不能为空" % ct)
                if ct == "modify_step" and isinstance(b, dict) and b == a:
                    err(base + "/after", "E_CROSS", "modify_step 的 before 与 after 不能完全相同")
            if ct == "change_sla":
                for side, obj in (("before", b), ("after", a)):
                    if not isinstance(obj, dict) or not _is_num(obj.get("sla_hours")) \
                            or obj.get("sla_hours") <= 0:
                        err("%s/%s/sla_hours" % (base, side), "E_CROSS",
                            "change_sla 的 %s 必须是对象且给出大于 0 的 sla_hours" % side)
            if ct == "change_owner_role":
                for side, obj in (("before", b), ("after", a)):
                    if not isinstance(obj, dict) or not isinstance(obj.get("owner_role"), str) \
                            or not obj.get("owner_role").strip():
                        err("%s/%s/owner_role" % (base, side), "E_CROSS",
                            "change_owner_role 的 %s 必须是对象且给出非空 owner_role" % side)
            if ct == "change_form_field" and (
                    not isinstance(a, dict) or not isinstance(a.get("form_field"), str)
                    or not a.get("form_field").strip()):
                err(base + "/after/form_field", "E_CROSS",
                    "change_form_field 的 after 必须是对象且给出 form_field")
            if ct == "other":
                if not it.get("description"):
                    err(base + "/description", "E_CROSS", "change_type=other 必须给出 description")
                elif len(str(it.get("description"))) < E.TEXT_MIN:
                    err(base + "/description", "E_LEN",
                        "change_type=other 的 description 至少 %d 字" % E.TEXT_MIN)

    if pr in ("P1", "P2") and doc.get("linked_review_no") in (None, ""):
        err("/linked_review_no", "E_CROSS", "%s 必须填写关联复盘编号（不能为 null）" % pr)

    return errs
