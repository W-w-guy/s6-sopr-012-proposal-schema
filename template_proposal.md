# SOP 改进提案（人工填写模板）

> 本模板与 `proposal.schema.json` 同源生成：字段名、顺序、必填性、枚举取值三者完全一致。填完请用 `python validate_proposal.py <文件>.json` 自查。

## 填写步骤

1. 先按下面的字段说明填成 JSON（字段名严格照抄，不要改名）
2. 运行 `python validate_proposal.py 你的提案.json`，逐字段错误会直接打出来
3. 全部通过后再提交（脚本退出码 0 表示通过，1 表示有字段错误）

## 字段清单（共 14 个，全部必填；`linked_review_no` 允许为 null）

### 1. `proposal_no` — 提案编号

- 类型：`string`
- 格式：必须匹配 `^SOPP-\d{4}-\d{3}$`
- 示例：`SOPP-YYYY-NNN`

### 2. `template_id` — 所针对的 SOP 模板

- 类型：`string`
- 示例：`TPL-DEMO-001`

### 3. `base_version_no` — 基线版本号

- 类型：`string`
- 格式：必须匹配 `^v\d+$`
- 示例：`v3`

### 4. `title` — 提案标题（10-60 字）

- 类型：`string`
- 示例：`把报价复核卡在提交前`

### 5. `problem_statement` — 问题描述

- 类型：`string`
- 示例：`>=10 字`

### 6. `evidence` — 证据（>=1 项）

- 类型：`array`
- 每项必须含四个子字段：`metric`、`value`、`period`、`source`；至少 1 项
- `value` 可以是数字或字符串；**取值 0 是合法取值**（例如「投诉数 0」），不会被当成缺失；`metric` / `period` / `source` 必须是非空字符串
- 示例：`metric/value/period/source`

### 7. `change_type` — 变更类型（8 选 1）

- 类型：`string`
- 取值（8 选 1，正好 8 个）：
  - `add_step` — 增加一个步骤；change_detail 每项 before 必须为空、after 必须非空
  - `remove_step` — 删除一个步骤；change_detail 每项 before 必须非空、after 必须为空
  - `modify_step` — 修改步骤内容；before 与 after 都必须非空且不相同
  - `reorder_steps` — 调整步骤顺序；change_detail 至少 2 项；每项 before 与 after 都必须非空（调整前与调整后的顺序）
  - `change_sla` — 调整时限（SLA）；before 与 after 都必须非空且给出 sla_hours
  - `change_owner_role` — 更换负责角色；before 与 after 都必须非空且给出 owner_role
  - `change_form_field` — 调整表单字段；before 与 after 都必须非空；after 必须给出 form_field
  - `other` — 其他（需说明）；before 与 after 都必须非空；必须给出 description，长度 >= 10 字
- 示例：`add_step | remove_step | modify_step | reorder_steps | change_sla | change_owner_role | change_form_field | other`

### 8. `change_detail` — 逐步骤变更（before/after）

- 类型：`array`
- 每项必须含 `step_no`、`before`（变更前）、`after`（变更后）三个键；值能不能为空只由 change_type 决定（只有 `add_step` 的 `before`、`remove_step` 的 `after` 允许为空）
  - `add_step`：change_detail 每项 before 必须为空、after 必须非空
  - `remove_step`：change_detail 每项 before 必须非空、after 必须为空
  - `modify_step`：before 与 after 都必须非空且不相同
  - `reorder_steps`：change_detail 至少 2 项；每项 before 与 after 都必须非空（调整前与调整后的顺序）
  - `change_sla`：before 与 after 都必须非空且给出 sla_hours
  - `change_owner_role`：before 与 after 都必须非空且给出 owner_role
  - `change_form_field`：before 与 after 都必须非空；after 必须给出 form_field
  - `other`：before 与 after 都必须非空；必须给出 description，长度 >= 10 字
- 示例：`>=1 项`

### 9. `expected_impact` — 预期影响

- 类型：`object`
- 必须含四个子字段：`metric`、`current`、`target`、`observe_period`
- 示例：`metric/current/target/observe_period`

### 10. `risk_and_mitigation` — 风险与缓解

- 类型：`string`
- 示例：`>=10 字`

### 11. `affected_site_ids` — 受影响站点（>=1）

- 类型：`array`
- 示例：`SITE-DEMO-01`

### 12. `proposer_role` — 提案人角色

- 类型：`string`
- 示例：`sales_lead`

### 13. `priority` — 优先级（P1/P2/P3）

- 类型：`string`
- 取值（3 选 1），各档书面判定标准：
  - `P1` — 紧急 · 立即处理（时限 24 小时，必须填 linked_review_no）
    - 触及合规、数据安全或对外承诺（含合同条款）
    - 同一问题在连续 2 个复盘周期仍未闭合
    - 已造成客户可见的交付延误或金额差异
  - `P2` — 重要 · 本周期内处理（时限 72 小时，必须填 linked_review_no）
    - 影响流程效率或数据准确性，但未触及合规与对外承诺
    - 有明确指标证据（如平均耗时上升 >= 20%）
    - 不满足 P1 的任一条件
  - `P3` — 一般 · 排期优化（时限 168 小时，linked_review_no 可为 null）
    - 仅涉及表述、表单提示或界面细节，不改变结论与责任归属
    - 不满足 P1、P2 的任一条件
- 示例：`P1 | P2 | P3`

### 14. `linked_review_no` — 关联复盘编号

- 类型：`string|null`
- 格式：必须匹配 `^REV-\d{4}-\d{3}$`
- 示例：`REV-YYYY-NNN 或 null`

## 完整示例（change_type = add_step）

```json
{
  "proposal_no": "SOPP-2026-001",
  "template_id": "TPL-DEMO-001",
  "base_version_no": "v3",
  "title": "把报价复核卡在提交前，避免超权限折扣流出",
  "problem_statement": "当前报价单在提交前没有复核环节，业务员可直接按超权限折扣成交，复核只能事后补。",
  "evidence": [
    {
      "metric": "超权限折扣单占比",
      "value": 0.18,
      "period": "2026-02",
      "source": "示例报价系统月度导出"
    }
  ],
  "change_type": "add_step",
  "change_detail": [
    {
      "step_no": "S05",
      "before": null,
      "after": {
        "text": "提交前由销售主管复核折扣权限",
        "sla_hours": 4,
        "owner_role": "sales_lead"
      }
    }
  ],
  "expected_impact": {
    "metric": "超权限折扣单占比",
    "current": 0.18,
    "target": 0.05,
    "observe_period": "4 周"
  },
  "risk_and_mitigation": "复核节点可能拖慢成交；缓解办法是只在折扣率超出权限时才触发，且时限 4 小时。",
  "affected_site_ids": [
    "SITE-DEMO-01"
  ],
  "proposer_role": "sales_lead",
  "priority": "P2",
  "linked_review_no": "REV-2026-011"
}
```
