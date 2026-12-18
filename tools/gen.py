# -*- coding: utf-8 -*-
"""生成全部交付产物：JSON Schema、Markdown 模板、字段对照表、3 个示例、5 个错误样例。

★ 产物全部由 pkg/engine.py 的字段清单派生 —— 模板与 Schema「一一对应」不是人工同步，
  而是同源生成；verify 再用一条断言把两边逐字段比一遍（两条独立路径）。
★ 幂等：写文件一律 newline="\n"，且不含时间戳/随机数，重跑字节完全一致。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E          # noqa: E402
import schema as S          # noqa: E402

WROTE = []


def W(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True) if os.path.dirname(p) else None
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    WROTE.append(rel)


def markdown_template():
    """人工填写用的 Markdown 模板：每个字段一个二级标题 + 填写说明 + 示例。"""
    L = ["# SOP 改进提案（人工填写模板）", "",
         "> 本模板与 `proposal.schema.json` 同源生成：字段名、顺序、必填性、"
         "枚举取值三者完全一致。填完请用 `python validate_proposal.py <文件>.json` 自查。", "",
         "## 填写步骤", "",
         "1. 先按下面的字段说明填成 JSON（字段名严格照抄，不要改名）",
         "2. 运行 `python validate_proposal.py 你的提案.json`，逐字段错误会直接打出来",
         "3. 全部通过后再提交（脚本退出码 0 表示通过，1 表示有字段错误）",
         "", "## 字段清单（共 %d 个，全部必填；`linked_review_no` 允许为 null）" % len(E.FIELDS), ""]
    for i, (name, cn, typ, example, pat) in enumerate(E.FIELDS, 1):
        L.append("### %d. `%s` — %s" % (i, name, cn))
        L.append("")
        L.append("- 类型：`%s`" % typ)
        if pat:
            L.append("- 格式：必须匹配 `%s`" % pat)
        if name == "change_type":
            L.append("- 取值（8 选 1，正好 8 个）：")
            for v, label, rule in E.CHANGE_TYPES:
                L.append("  - `%s` — %s；%s" % (v, label, rule))
        elif name == "priority":
            L.append("- 取值（3 选 1），各档书面判定标准：")
            for pv in E.PRIORITY_VALUES:
                st = E.PRIORITY_STANDARDS[pv]
                L.append("  - `%s` — %s（时限 %d 小时%s）"
                         % (pv, st["label"], st["sla_hours"],
                            "，必须填 linked_review_no" if st["need_linked_review"] else "，linked_review_no 可为 null"))
                for c in st["criteria"]:
                    L.append("    - %s" % c)
        elif name == "evidence":
            L.append("- 每项必须含四个子字段：`%s`；至少 1 项"
                     % "`、`".join(E.EVIDENCE_ITEM_KEYS))
            L.append("- `value` 可以是数字或字符串；**取值 0 是合法取值**（例如「投诉数 0」），"
                     "不会被当成缺失；`metric` / `period` / `source` 必须是非空字符串")
        elif name == "expected_impact":
            L.append("- 必须含四个子字段：`%s`" % "`、`".join(E.IMPACT_KEYS))
        elif name == "change_detail":
            L.append("- 每项必须含 `step_no`、`before`（变更前）、`after`（变更后）三个键；"
                     "值能不能为空只由 change_type 决定（只有 `add_step` 的 `before`、"
                     "`remove_step` 的 `after` 允许为空）")
            for v, label, rule in E.CHANGE_TYPES:
                L.append("  - `%s`：%s" % (v, rule))
        L.append("- 示例：`%s`" % example)
        L.append("")
    L += ["## 完整示例（change_type = add_step）", "",
          "```json", json.dumps(EXAMPLES[0][1], ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(L)


def field_mapping():
    """字段对照表：Markdown 模板 ↔ JSON Schema ↔ validator 三方逐字段对照。"""
    L = ["# 字段对照表（Markdown 模板 ↔ JSON Schema ↔ 校验器）", "",
         "本表由 `pkg/engine.py` 的字段清单生成，不是手工誊写。三方含义：", "",
         "- **Markdown 模板**：`template_proposal.md` 里的二级/三级标题序号",
         "- **JSON Schema**：`proposal.schema.json` 的 `properties` 键名与约束",
         "- **校验器**：`pkg/validator.py` 逐字段实现给出的错误码", "",
         "| # | 字段 | 中文名 | 类型 | 模板小节 | Schema 约束 | 校验错误码 |",
         "|---|---|---|---|---|---|---|"]
    for i, (name, cn, typ, example, pat) in enumerate(E.FIELDS, 1):
        if pat:
            sc = "pattern %s" % pat
        elif name == "title":
            sc = "minLength %d / maxLength %d" % (E.TITLE_MIN, E.TITLE_MAX)
        elif name in ("problem_statement", "risk_and_mitigation"):
            sc = "minLength %d" % E.TEXT_MIN
        elif name == "change_type":
            sc = "enum（8 个值）"
        elif name == "priority":
            sc = "enum（3 个值）"
        elif name == "evidence":
            sc = "array, minItems 1, items=$defs/evidence_item"
        elif name == "change_detail":
            sc = "array, minItems 1, items=$defs/change_item"
        elif name == "expected_impact":
            sc = "object, required %s" % "/".join(E.IMPACT_KEYS)
        elif name == "affected_site_ids":
            sc = "array, minItems 1, items=string"
        elif name == "linked_review_no":
            sc = "type [string,null], pattern"
        else:
            sc = "type string, minLength 1"
        code = {"title": "E_LEN", "problem_statement": "E_LEN", "risk_and_mitigation": "E_LEN",
                "change_type": "E_ENUM", "priority": "E_ENUM", "evidence": "E_MINITEMS / E_ITEM_KEY",
                "change_detail": "E_MINITEMS / E_CROSS", "expected_impact": "E_ITEM_KEY",
                "affected_site_ids": "E_MINITEMS"}.get(name, "E_PATTERN" if pat else "E_REQUIRED")
        L.append("| %d | `%s` | %s | %s | 第 %d 节 | %s | %s |" % (i, name, cn, typ, i, sc, code))
    L += ["", "## 一致性判据", "",
          "1. 表里字段数 = %d = Markdown 模板小节数 = JSON Schema `required` 数组长度" % len(E.FIELDS),
          "2. 逐字段：模板里出现的字段名必须在 Schema `properties` 里，反之亦然（双向包含）",
          "3. `change_type` 的 8 个取值：模板列 8 个、Schema enum 8 个、engine 常量 8 个，三处集合相等",
          "", "## change_detail 的「变更前 / 变更后」口径（Schema 与校验器同表）", "",
          "每一步都必须写出 `before` 与 `after` 两个键（`$defs/change_item` 的 required 是"
          " `step_no` / `before` / `after` 三个）。值是否允许为空**只由 change_type 决定**：", "",
          "| change_type | before | after | 其它约束 |", "|---|---|---|---|",
          "| `add_step` | 必须为空（null 或 ""） | 必须非空 | — |",
          "| `remove_step` | 必须非空 | 必须为空（null 或 ""） | — |",
          "| `modify_step` | 必须非空 | 必须非空 | 两者不得完全相同（仅校验器可判，见下节） |",
          "| `reorder_steps` | 必须非空 | 必须非空 | 至少 2 项 |",
          "| `change_sla` | 必须非空对象 | 必须非空对象 | 两侧都要给出大于 0 的 `sla_hours` |",
          "| `change_owner_role` | 必须非空对象 | 必须非空对象 | 两侧都要给出非空 `owner_role` |",
          "| `change_form_field` | 必须非空 | 必须非空对象 | `after.form_field` 必填 |",
          "| `other` | 必须非空 | 必须非空 | `description` 必填且 >= 10 字 |", "",
          "「非空」= 非空字符串或至少有一个键的对象（Schema 的 `$defs/nonempty_value`，"
          "`anyOf` 两项：`string` + `minLength 1`、`object` + `minProperties 1`）；"
          "「空」= `null` 或 `""`（`$defs/empty_value`）。"
          "这两种形态在 draft 2020-12 里都能表达，所以 **Schema 里真的写了这些约束**，"
          "不是只写在文书里。", "",
          "## 表达力边界（如实说明）", "",
          "唯一表达不了的是「同一对象内两字段不相等」：draft 2020-12 没有跨字段比较关键字，"
          "因此「`modify_step` 的 `before` 与 `after` 不能完全相同」这一条**只在校验器里实现**，"
          "Schema 里没有对应约束。这条不是遗漏，是格式表达力边界；"
          "`verify` 有一条断言专门证明该规则在校验器里生效、且 Schema 确实管不到它。", ""]
    return "\n".join(L)


def _base():
    return {
        "proposal_no": "SOPP-2026-001",
        "template_id": "TPL-DEMO-001",
        "base_version_no": "v3",
        "title": "把报价复核卡在提交前，避免超权限折扣流出",
        "problem_statement": "当前报价单在提交前没有复核环节，业务员可直接按超权限折扣成交，复核只能事后补。",
        "evidence": [
            {"metric": "超权限折扣单占比", "value": 0.18, "period": "2026-02", "source": "示例报价系统月度导出"},
        ],
        "change_type": "add_step",
        "change_detail": [
            {"step_no": "S05", "before": None,
             "after": {"text": "提交前由销售主管复核折扣权限", "sla_hours": 4, "owner_role": "sales_lead"}},
        ],
        "expected_impact": {"metric": "超权限折扣单占比", "current": 0.18, "target": 0.05, "observe_period": "4 周"},
        "risk_and_mitigation": "复核节点可能拖慢成交；缓解办法是只在折扣率超出权限时才触发，且时限 4 小时。",
        "affected_site_ids": ["SITE-DEMO-01"],
        "proposer_role": "sales_lead",
        "priority": "P2",
        "linked_review_no": "REV-2026-011",
    }


EXAMPLES = []


def build_examples():
    a = _base()
    a["proposal_no"] = "SOPP-2026-001"
    a["title"] = "把报价复核卡在提交前，避免超权限折扣流出"
    a["change_type"] = "add_step"
    EXAMPLES.append(("01_add_step.json", a))

    b = _base()
    b.update({
        "proposal_no": "SOPP-2026-002",
        "title": "把房源锁定确认的时限从 8 小时压到 2 小时",
        "problem_statement": "房源锁定后要等 8 小时才自动释放，热门房源在等待期内无人能订，实测日均浪费 3.5 个房态小时。",
        "change_type": "change_sla",
        "change_detail": [
            {"step_no": "S02",
             "before": {"text": "锁定后 8 小时内确认", "sla_hours": 8, "owner_role": "sales"},
             "after": {"text": "锁定后 2 小时内确认", "sla_hours": 2, "owner_role": "sales"}},
        ],
        "evidence": [
            {"metric": "锁定等待时长（小时）", "value": 8, "period": "2026-02", "source": "示例房态系统日志"},
            {"metric": "日均可释放房源数", "value": 3.5, "period": "2026-02", "source": "示例房态系统日报"},
        ],
        "expected_impact": {"metric": "房源周转率", "current": 0.61, "target": 0.78, "observe_period": "6 周"},
        "risk_and_mitigation": "时限缩短可能让业务员来不及确认；缓解办法是超时前 30 分钟自动提醒，并允许一次续期。",
        "priority": "P1",
        "linked_review_no": "REV-2026-012",
    })
    EXAMPLES.append(("02_change_sla.json", b))

    c = _base()
    c.update({
        "proposal_no": "SOPP-2026-003",
        "title": "合同复核的负责角色从业务员改为合同专员",
        "problem_statement": "合同条款复核由业务员自己做，既当运动员又当裁判，去年有 2 单付款条款与约定不一致。",
        "change_type": "change_owner_role",
        "change_detail": [
            {"step_no": "S07",
             "before": {"text": "业务员自行复核合同条款", "owner_role": "sales"},
             "after": {"text": "提交合同专员复核条款", "owner_role": "contract_specialist"}},
        ],
        "evidence": [
            {"metric": "条款不一致单数", "value": 2, "period": "2025 全年", "source": "示例合同归档台账"},
        ],
        "expected_impact": {"metric": "条款不一致单数", "current": 2, "target": 0, "observe_period": "3 个月"},
        "risk_and_mitigation": "合同专员人手不足可能积压；缓解办法是只复核金额超过 10 万的合同，其余仍走抽查。",
        "priority": "P2",
        "linked_review_no": "REV-2026-013",
    })
    EXAMPLES.append(("03_change_owner_role.json", c))


INVALID = []


def build_invalid():
    """5 个故意写错的样例，每个只坏一处，且记录期望被报出的字段与错误码。

    期望表放在 examples/ 而不是 examples/invalid/ —— 后者会被 validate_proposal.py
    当成样例一起校验（实测会多报 6 个文件、把「5 个样例」这个 AC 数字搞乱）。
    """
    # 1) 缺必填字段
    d = json.loads(json.dumps(EXAMPLES[0][1]))
    d.pop("risk_and_mitigation")
    INVALID.append(("01_missing_field.json", d, "/risk_and_mitigation", "E_REQUIRED",
                    "删掉必填字段 risk_and_mitigation"))
    # 2) change_type 不在 8 个枚举里
    d = json.loads(json.dumps(EXAMPLES[0][1]))
    d["change_type"] = "add_steps"
    INVALID.append(("02_bad_enum.json", d, "/change_type", "E_ENUM",
                    "change_type 写成 add_steps（正确是 add_step）"))
    # 3) proposal_no 格式不符
    d = json.loads(json.dumps(EXAMPLES[0][1]))
    d["proposal_no"] = "SOPP-26-1"
    INVALID.append(("03_bad_pattern.json", d, "/proposal_no", "E_PATTERN",
                    "proposal_no 写成 SOPP-26-1（正确形如 SOPP-2026-001）"))
    # 4) title 太短（少于 10 字）
    d = json.loads(json.dumps(EXAMPLES[0][1]))
    d["title"] = "太短了"
    INVALID.append(("04_title_too_short.json", d, "/title", "E_LEN",
                    "title 只有 3 字（要求 10-60 字）"))
    # 5) add_step 却给了 before（与 change_type 不自洽）
    d = json.loads(json.dumps(EXAMPLES[0][1]))
    d["change_detail"][0]["before"] = {"text": "原本不存在的步骤"}
    INVALID.append(("05_type_mismatch.json", d, "/change_detail/0/before", "E_CROSS",
                    "change_type=add_step 却填了 before"))


def main():
    build_examples()
    build_invalid()

    W("proposal.schema.json", json.dumps(S.build(), ensure_ascii=False, indent=2) + "\n")
    W("template_proposal.md", markdown_template())
    W("docs/field_mapping.md", field_mapping())

    for name, doc in EXAMPLES:
        W("examples/" + name, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    exp = {}
    for name, doc, ptr, code, why in INVALID:
        W("examples/invalid/" + name, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        exp[name] = {"pointer": ptr, "code": code, "why": why}
    W("examples/expected_errors.json", json.dumps(exp, ensure_ascii=False, indent=2) + "\n")

    print("WROTE %d files: %s" % (len(WROTE), ", ".join(sorted(WROTE))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
