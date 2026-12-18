# -*- coding: utf-8 -*-
"""SOP 改进提案 —— 单一事实来源（口径常量 + 字段清单 + Schema 生成）。"""

# ★ 规则列（第三项）就是「逐步骤写变更前与变更后」的统一口径：
#   每一步都必须写出 before 与 after；只有类型本身决定为空的两处允许为空
#   （add_step 的 before、remove_step 的 after）。Schema 与 validator 都按这张表实现。
CHANGE_TYPES = [
    ("add_step", "增加一个步骤", "change_detail 每项 before 必须为空、after 必须非空"),
    ("remove_step", "删除一个步骤", "change_detail 每项 before 必须非空、after 必须为空"),
    ("modify_step", "修改步骤内容", "before 与 after 都必须非空且不相同"),
    ("reorder_steps", "调整步骤顺序", "change_detail 至少 2 项；每项 before 与 after 都必须非空（调整前与调整后的顺序）"),
    ("change_sla", "调整时限（SLA）", "before 与 after 都必须非空且给出 sla_hours"),
    ("change_owner_role", "更换负责角色", "before 与 after 都必须非空且给出 owner_role"),
    ("change_form_field", "调整表单字段", "before 与 after 都必须非空；after 必须给出 form_field"),
    ("other", "其他（需说明）", "before 与 after 都必须非空；必须给出 description，长度 >= 10 字"),
]
CHANGE_TYPE_VALUES = [c[0] for c in CHANGE_TYPES]

PRIORITY_STANDARDS = {
    "P1": {"label": "紧急 · 立即处理",
           "criteria": ["触及合规、数据安全或对外承诺（含合同条款）",
                        "同一问题在连续 2 个复盘周期仍未闭合",
                        "已造成客户可见的交付延误或金额差异"],
           "sla_hours": 24, "need_linked_review": True},
    "P2": {"label": "重要 · 本周期内处理",
           "criteria": ["影响流程效率或数据准确性，但未触及合规与对外承诺",
                        "有明确指标证据（如平均耗时上升 >= 20%）",
                        "不满足 P1 的任一条件"],
           "sla_hours": 72, "need_linked_review": True},
    "P3": {"label": "一般 · 排期优化",
           "criteria": ["仅涉及表述、表单提示或界面细节，不改变结论与责任归属",
                        "不满足 P1、P2 的任一条件"],
           "sla_hours": 168, "need_linked_review": False},
}
PRIORITY_VALUES = ["P1", "P2", "P3"]

FIELDS = [
    ("proposal_no", "提案编号", "string", "SOPP-YYYY-NNN", r"^SOPP-\d{4}-\d{3}$"),
    ("template_id", "所针对的 SOP 模板", "string", "TPL-DEMO-001", None),
    ("base_version_no", "基线版本号", "string", "v3", r"^v\d+$"),
    ("title", "提案标题（10-60 字）", "string", "把报价复核卡在提交前", None),
    ("problem_statement", "问题描述", "string", ">=10 字", None),
    ("evidence", "证据（>=1 项）", "array", "metric/value/period/source", None),
    ("change_type", "变更类型（8 选 1）", "string", " | ".join(CHANGE_TYPE_VALUES), None),
    ("change_detail", "逐步骤变更（before/after）", "array", ">=1 项", None),
    ("expected_impact", "预期影响", "object", "metric/current/target/observe_period", None),
    ("risk_and_mitigation", "风险与缓解", "string", ">=10 字", None),
    ("affected_site_ids", "受影响站点（>=1）", "array", "SITE-DEMO-01", None),
    ("proposer_role", "提案人角色", "string", "sales_lead", None),
    ("priority", "优先级（P1/P2/P3）", "string", "P1 | P2 | P3", None),
    ("linked_review_no", "关联复盘编号", "string|null", "REV-YYYY-NNN 或 null", r"^REV-\d{4}-\d{3}$"),
]
FIELD_NAMES = [f[0] for f in FIELDS]
REQUIRED = FIELD_NAMES[:]
TITLE_MIN, TITLE_MAX = 10, 60
TEXT_MIN = 10
EVIDENCE_ITEM_KEYS = ["metric", "value", "period", "source"]
IMPACT_KEYS = ["metric", "current", "target", "observe_period"]
