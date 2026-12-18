# 验收证据（ACCEPTANCE）

本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的**真实输出**生成，每条 AC 的四行证据都是逐字摘取，不是手写。

```
SUMMARY 73/73 PASS
```

## 逐条证据

### AC1 原文：3 个示例 JSON 均通过 Schema 校验；5 个故意写错的样例，脚本都能报出对应字段错误

判定方式：3 个示例 JSON 均通过 Schema 校验；5 个故意写错的样例，脚本都能报出对应字段错误 —— 三条互不依赖的验证路径：路径①自研逐字段校验器 pkg/validator.py（不读 Schema，按 engine 字段清单逐字段判，返回 (JSON 指针, 错误码)）；路径②官方 jsonschema 库按 draft 2020-12 判同一份文档；路径③真跑 validate_proposal.py 这个脚本（读 stdout 与退出码）。逐对象：3 个示例逐个、5 个错误样例逐个断言「文件名 + 指针 + 错误码」都在 stdout 里。边界：错误样例各只坏一处，断言要求「恰好 1 处错误」且指针与错误码与 examples/expected_errors.json 逐字相同。反证：删掉必填字段后两条路径都必须变红；喂不存在的文件与坏 JSON，脚本必须退出码 2；变异 M01 把校验器改成恒放行后 5 个错误样例全部漏报。

复核命令：

```
cd s6-sopr-012-proposal-schema && python validate_proposal.py examples/01_add_step.json examples/02_change_sla.json examples/03_change_owner_role.json && python validate_proposal.py examples/invalid
```

实际输出原文：

[PASS] [AC1] 路径① 校验器：3 个示例逐个 0 字段错误 逐个实测错误数 {'01_add_step.json': 0, '02_change_sla.json': 0, '03_change_owner_role.json': 0}（须全为 0）
[PASS] [AC1] 路径② 官方 jsonschema 库：3 个示例逐个通过 逐个实测 jsonschema 错误数 {'01_add_step.json': 0, '02_change_sla.json': 0, '03_change_owner_role.json': 0}（须全为 0）
[PASS] [AC1] 脚本实跑：3 个示例逐个退出码 0（脚本这一层，不是只测函数） 退出码=0 ｜ [PASS] 行数=3 ｜ 摘要=[SUMMARY] 文件 3 ｜ 通过 3 ｜ 字段错误 0 ｜ 读取失败 0
[PASS] [AC1] 脚本实跑：5 个错误样例逐个在 stdout 里报出「文件名 + 指针 + 错误码」 退出码=1 ｜ 逐样例命中 {'01_missing_field.json': True, '02_bad_enum.json': True, '03_bad_pattern.json': True, '04_title_too_short.json': True, '05_type_mismatch.json': True} ｜ 摘要=[SUMMARY] 文件 5 ｜ 通过 0 ｜ 字段错误 5 ｜ 读取失败 0

### AC2 原文：change_type 枚举正好 8 个值；P1 / P2 / P3 各有书面判定标准

判定方式：change_type 枚举正好 8 个值；P1 / P2 / P3 各有书面判定标准 —— 两条独立验证路径：路径一从 pkg/engine.py 的 CHANGE_TYPE_VALUES 取；路径二从 proposal.schema.json 的 properties.change_type.enum 取，并第三个来源从 template_proposal.md 正则抓取值，三处集合两两相等。逐对象：8 个取值逐个点名、3 个优先级逐档断言「判据 ≥2 条 + 时限 int + 是否需关联复盘 bool + 模板里逐条出现」。边界：三档时限严格递增（24 < 72 < 168）；P1/P2 必须关联复盘、P3 可 null。反证：三档判据集合去重必须恰 3 份（不能一份文案套三档）；变异 M02 删掉 other、M10 让 Schema enum 少一个，均实测变红。

复核命令：

```
cd s6-sopr-012-proposal-schema && python tools/verify.py 2>&1 | grep "\[AC2\]"
```

实际输出原文：

[PASS] [AC2] change_type 在 engine 里正好 8 个值（逐值点名，不多不少） engine 实测 8 个 ['add_step', 'remove_step', 'modify_step', 'reorder_steps', 'change_sla', 'change_owner_role', 'change_form_field', 'other']
[PASS] [AC2] change_type 在 JSON Schema enum 里正好 8 个值且与 engine 集合相等 Schema enum 8 个 ['add_step', 'remove_step', 'modify_step', 'reorder_steps', 'change_sla', 'change_owner_role', 'change_form_field', 'other']
[PASS] [AC2] change_type 在 Markdown 模板里也正好 8 个值（第三个来源） 模板里出现 8 个 ['add_step', 'change_form_field', 'change_owner_role', 'change_sla', 'modify_step', 'other', 'remove_step', 'reorder_steps']
[PASS] [AC2] P1 有书面判定标准（判据 ≥2 条 + 时限 + 是否需关联复盘） 判据 3 条 ｜ 时限 24 小时 ｜ 需关联复盘=True ｜ 模板中逐条出现=True

### AC3 原文：Markdown 模板与 JSON Schema 字段一一对应，附对照表

判定方式：Markdown 模板与 JSON Schema 字段一一对应，附对照表 —— 两条独立验证路径：路径一从 proposal.schema.json 的 properties 键序列取 14 个字段；路径二从 template_proposal.md 的 `### N. \`字段\`` 小节与 docs/field_mapping.md 的表格行取，三方逐字段比对（双向包含：模板有的 Schema 必须有、反之亦然）。逐对象：14 个字段逐个、14 行对照表逐行、14 个小节序号 1..14 逐号对齐。边界：evidence 4 个子字段与 expected_impact 4 个子字段也必须在模板里逐项出现；对照表每行「Schema 约束」与「错误码」两列不得留空。反证：把模板里一个字段名改掉后双向包含必须变红（实测只缺 proposal_no）；变异 M11 删掉 linked_review_no 字段后变红。

复核命令：

```
cd s6-sopr-012-proposal-schema && python tools/verify.py 2>&1 | grep "\[AC3\]"
```

实际输出原文：

[PASS] [AC3] Schema properties 字段数与顺序 == 14 个期望字段 Schema 实测 14 个 ['proposal_no', 'template_id', 'base_version_no', 'title', 'problem_statement', 'evidence', 'change_type', 'change_detail', 'expected_impact', 'risk_and_mitigation', 'affected_site_ids', 'proposer_role', 'priority', 'linked_review_no']
[PASS] [AC3] 字段对照表逐行列出 14 个字段且顺序与 Schema 相同 对照表实测 14 行 ['proposal_no', 'template_id', 'base_version_no', 'title', 'problem_statement', 'evidence', 'change_type', 'change_detail', 'expected_impact', 'risk_and_mitigation', 'affected_site_ids', 'proposer_role', 'priority', 'linked_review_no']
[PASS] [AC3] 模板与 Schema 字段双向包含（各有、各无遗漏） 模板缺 无 ｜ Schema 多 无 ｜ 双向共 14 个字段
