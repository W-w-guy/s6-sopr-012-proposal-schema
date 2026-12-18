# 验收证据（ACCEPTANCE）

本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的**真实输出**生成，每条 AC 的四行证据都是逐字摘取，不是手写。

```
SUMMARY 73/73 PASS
```

## 逐条证据

### AC1 原文：3 个示例 JSON 均通过 Schema 校验；5 个故意写错的样例，脚本都能报出对应字段错误

判定方式：见 `docs/field_mapping.md` 的「一致性判据」一节与 `docs/VERIFICATION_MATRIX.md`；每条 AC 都在 `pkg/checks.py` 里实现为独立断言，并对「应该失败」的路径各配一条反证。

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

判定方式：见 `docs/field_mapping.md` 的「一致性判据」一节与 `docs/VERIFICATION_MATRIX.md`；每条 AC 都在 `pkg/checks.py` 里实现为独立断言，并对「应该失败」的路径各配一条反证。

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

判定方式：见 `docs/field_mapping.md` 的「一致性判据」一节与 `docs/VERIFICATION_MATRIX.md`；每条 AC 都在 `pkg/checks.py` 里实现为独立断言，并对「应该失败」的路径各配一条反证。

复核命令：

```
cd s6-sopr-012-proposal-schema && python tools/verify.py 2>&1 | grep "\[AC3\]"
```

实际输出原文：

[PASS] [AC3] Schema properties 字段数与顺序 == 14 个期望字段 Schema 实测 14 个 ['proposal_no', 'template_id', 'base_version_no', 'title', 'problem_statement', 'evidence', 'change_type', 'change_detail', 'expected_impact', 'risk_and_mitigation', 'affected_site_ids', 'proposer_role', 'priority', 'linked_review_no']
[PASS] [AC3] 字段对照表逐行列出 14 个字段且顺序与 Schema 相同 对照表实测 14 行 ['proposal_no', 'template_id', 'base_version_no', 'title', 'problem_statement', 'evidence', 'change_type', 'change_detail', 'expected_impact', 'risk_and_mitigation', 'affected_site_ids', 'proposer_role', 'priority', 'linked_review_no']
[PASS] [AC3] 模板与 Schema 字段双向包含（各有、各无遗漏） 模板缺 无 ｜ Schema 多 无 ｜ 双向共 14 个字段
