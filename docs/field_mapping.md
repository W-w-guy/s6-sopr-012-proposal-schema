# 字段对照表（Markdown 模板 ↔ JSON Schema ↔ 校验器）

本表由 `pkg/engine.py` 的字段清单生成，不是手工誊写。三方含义：

- **Markdown 模板**：`template_proposal.md` 里的二级/三级标题序号
- **JSON Schema**：`proposal.schema.json` 的 `properties` 键名与约束
- **校验器**：`pkg/validator.py` 逐字段实现给出的错误码

| # | 字段 | 中文名 | 类型 | 模板小节 | Schema 约束 | 校验错误码 |
|---|---|---|---|---|---|---|
| 1 | `proposal_no` | 提案编号 | string | 第 1 节 | pattern ^SOPP-\d{4}-\d{3}$ | E_PATTERN |
| 2 | `template_id` | 所针对的 SOP 模板 | string | 第 2 节 | type string, minLength 1 | E_REQUIRED |
| 3 | `base_version_no` | 基线版本号 | string | 第 3 节 | pattern ^v\d+$ | E_PATTERN |
| 4 | `title` | 提案标题（10-60 字） | string | 第 4 节 | minLength 10 / maxLength 60 | E_LEN |
| 5 | `problem_statement` | 问题描述 | string | 第 5 节 | minLength 10 | E_LEN |
| 6 | `evidence` | 证据（>=1 项） | array | 第 6 节 | array, minItems 1, items=$defs/evidence_item | E_MINITEMS / E_ITEM_KEY |
| 7 | `change_type` | 变更类型（8 选 1） | string | 第 7 节 | enum（8 个值） | E_ENUM |
| 8 | `change_detail` | 逐步骤变更（before/after） | array | 第 8 节 | array, minItems 1, items=$defs/change_item | E_MINITEMS / E_CROSS |
| 9 | `expected_impact` | 预期影响 | object | 第 9 节 | object, required metric/current/target/observe_period | E_ITEM_KEY |
| 10 | `risk_and_mitigation` | 风险与缓解 | string | 第 10 节 | minLength 10 | E_LEN |
| 11 | `affected_site_ids` | 受影响站点（>=1） | array | 第 11 节 | array, minItems 1, items=string | E_MINITEMS |
| 12 | `proposer_role` | 提案人角色 | string | 第 12 节 | type string, minLength 1 | E_REQUIRED |
| 13 | `priority` | 优先级（P1/P2/P3） | string | 第 13 节 | enum（3 个值） | E_ENUM |
| 14 | `linked_review_no` | 关联复盘编号 | string|null | 第 14 节 | pattern ^REV-\d{4}-\d{3}$ | E_PATTERN |

## 一致性判据

1. 表里字段数 = 14 = Markdown 模板小节数 = JSON Schema `required` 数组长度
2. 逐字段：模板里出现的字段名必须在 Schema `properties` 里，反之亦然（双向包含）
3. `change_type` 的 8 个取值：模板列 8 个、Schema enum 8 个、engine 常量 8 个，三处集合相等

## change_detail 的「变更前 / 变更后」口径（Schema 与校验器同表）

每一步都必须写出 `before` 与 `after` 两个键（`$defs/change_item` 的 required 是 `step_no` / `before` / `after` 三个）。值是否允许为空**只由 change_type 决定**：

| change_type | before | after | 其它约束 |
|---|---|---|---|
| `add_step` | 必须为空（null 或 ） | 必须非空 | — |
| `remove_step` | 必须非空 | 必须为空（null 或 ） | — |
| `modify_step` | 必须非空 | 必须非空 | 两者不得完全相同（仅校验器可判，见下节） |
| `reorder_steps` | 必须非空 | 必须非空 | 至少 2 项 |
| `change_sla` | 必须非空对象 | 必须非空对象 | 两侧都要给出大于 0 的 `sla_hours` |
| `change_owner_role` | 必须非空对象 | 必须非空对象 | 两侧都要给出非空 `owner_role` |
| `change_form_field` | 必须非空 | 必须非空对象 | `after.form_field` 必填 |
| `other` | 必须非空 | 必须非空 | `description` 必填且 >= 10 字 |

「非空」= 非空字符串或至少有一个键的对象（Schema 的 `$defs/nonempty_value`，`anyOf` 两项：`string` + `minLength 1`、`object` + `minProperties 1`）；「空」= `null` 或 ``（`$defs/empty_value`）。这两种形态在 draft 2020-12 里都能表达，所以 **Schema 里真的写了这些约束**，不是只写在文书里。

## 表达力边界（如实说明）

唯一表达不了的是「同一对象内两字段不相等」：draft 2020-12 没有跨字段比较关键字，因此「`modify_step` 的 `before` 与 `after` 不能完全相同」这一条**只在校验器里实现**，Schema 里没有对应约束。这条不是遗漏，是格式表达力边界；`verify` 有一条断言专门证明该规则在校验器里生效、且 Schema 确实管不到它。
