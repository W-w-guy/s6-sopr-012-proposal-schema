# 验证矩阵（VERIFICATION MATRIX）

本表由 `tools/build_matrix.py` 从**实跑输出**生成：断言行来自 `python tools/verify.py` 的 stdout，注入行来自 `tools/inject.py` 的 INJECTIONS 清单。不是手工誊写。

## 一、逐条 AC 的断言与阈值


### 交付物

| 状态 | 断言 |
|---|---|
| PASS | JSON Schema 文件（proposal.schema.json） 存在=True 字节=13536（阈值 2000） |
| PASS | Markdown 填写模板（template_proposal.md） 存在=True 字节=6408（阈值 1500） |
| PASS | 校验脚本 validate_proposal.py（validate_proposal.py） 存在=True 字节=3259（阈值 1000） |
| PASS | 字段对照表（docs/field_mapping.md） 存在=True 字节=4209（阈值 1500） |
| PASS | 3 个虚构示例 JSON 齐全（逐名点名） 实测 ['01_add_step.json', '02_change_sla.json', '03_change_owner_role.json'] ｜ 期望 ['01_add |
| PASS | 5 个错误样例齐全（逐名点名） 实测 5 个 ['01_missing_field.json', '02_bad_enum.json', '03_bad_pattern.json', '04_title_too_shor |

### AC1

| 状态 | 断言 |
|---|---|
| PASS | proposal.schema.json 是合法 JSON 且声明 draft 2020-12 $schema = https://json-schema.org/draft/2020-12/schema |
| PASS | 路径① 校验器：3 个示例逐个 0 字段错误 逐个实测错误数 {'01_add_step.json': 0, '02_change_sla.json': 0, '03_change_owner_role.json': 0 |
| PASS | 路径② 官方 jsonschema 库：3 个示例逐个通过 逐个实测 jsonschema 错误数 {'01_add_step.json': 0, '02_change_sla.json': 0, '03_change_ |
| PASS | 反证-删掉必填字段后两条路径都必须变红（不是恒通过） 校验器报 1 处 ｜ jsonschema 报 1 处（两边都须 ≥1） |
| PASS | 期望错误表覆盖全部 5 个错误样例 期望表键 ['01_missing_field.json', '02_bad_enum.json', '03_bad_pattern.json', '04_title_too_shor |
| PASS | 错误样例 01_missing_field.json 报出 /risk_and_mitigation E_REQUIRED（逐样例点名，且只坏一处） 实测 1 处错误 [('/risk_and_mitigation',  |
| PASS | 错误样例 02_bad_enum.json 报出 /change_type E_ENUM（逐样例点名，且只坏一处） 实测 1 处错误 [('/change_type', 'E_ENUM')] ｜ 期望恰 1 处 /cha |
| PASS | 错误样例 03_bad_pattern.json 报出 /proposal_no E_PATTERN（逐样例点名，且只坏一处） 实测 1 处错误 [('/proposal_no', 'E_PATTERN')] ｜ 期望恰 |
| PASS | 错误样例 04_title_too_short.json 报出 /title E_LEN（逐样例点名，且只坏一处） 实测 1 处错误 [('/title', 'E_LEN')] ｜ 期望恰 1 处 /title/E_LE |
| PASS | 错误样例 05_type_mismatch.json 报出 /change_detail/0/before E_CROSS（逐样例点名，且只坏一处） 实测 1 处错误 [('/change_detail/0/before |
| PASS | 5 个错误样例在 jsonschema 下也全部失败（两条路径结论一致） 逐个 jsonschema 错误数 {'01_missing_field.json': 1, '02_bad_enum.json': 1, '03 |
| PASS | 两条独立路径（自研校验器 / 官方 jsonschema）结论完全一致 示例：校验器 {'01_add_step.json': 0, '02_change_sla.json': 0, '03_change_owner_r |
| PASS | 反证-校验器若恒放行则错误样例断言必失效（本次实测见变异 M1） 由 tools/mutate.py 的 M1 独立验证：改坏后 5 个错误样例全部漏报 |
| PASS | 脚本实跑：3 个示例逐个退出码 0（脚本这一层，不是只测函数） 退出码=0 ｜ [PASS] 行数=3 ｜ 摘要=[SUMMARY] 文件 3 ｜ 通过 3 ｜ 字段错误 0 ｜ 读取失败 0 |
| PASS | 脚本实跑：5 个错误样例逐个在 stdout 里报出「文件名 + 指针 + 错误码」 退出码=1 ｜ 逐样例命中 {'01_missing_field.json': True, '02_bad_enum.json': T |
| PASS | 反证-脚本遇到读不到的文件必须退出码 2（不静默通过） 退出码=2（须为 2）｜ 输出=[SUMMARY] 文件 1 ｜ 通过 0 ｜ 字段错误 0 ｜ 读取失败 1 |
| PASS | 反证-脚本遇到坏 JSON 必须退出码 2 并报出行号列号 退出码=2 ｜ 输出=[SUMMARY] 文件 1 ｜ 通过 0 ｜ 字段错误 0 ｜ 读取失败 1 |
| PASS | 口径边界反证：problem_statement 只有 9 字 必须报 /problem_statement E_LEN（只有这条规则能拦住） 实测 1 处错误 [('/problem_statement', 'E_LE |
| PASS | 口径边界反证：risk_and_mitigation 只有 9 字 必须报 /risk_and_mitigation E_LEN（只有这条规则能拦住） 实测 1 处错误 [('/risk_and_mitigation', |
| PASS | 口径边界反证：affected_site_ids 为空数组 必须报 /affected_site_ids E_MINITEMS（只有这条规则能拦住） 实测 1 处错误 [('/affected_site_ids', 'E |
| PASS | 口径边界反证：P1 但 linked_review_no 为 null 必须报 /linked_review_no E_CROSS（只有这条规则能拦住） 实测 1 处错误 [('/linked_review_no', ' |
| PASS | 口径边界反证：title 61 字（超上限） 必须报 /title E_LEN（只有这条规则能拦住） 实测 1 处错误 [('/title', 'E_LEN')] |
| PASS | 口径边界反证：evidence 缺 source 子字段 必须报 /evidence/0/source E_ITEM_KEY（只有这条规则能拦住） 实测 1 处错误 [('/evidence/0/source', 'E_ |
| PASS | 口径边界反证：expected_impact 缺 observe_period 必须报 /expected_impact/observe_period E_ITEM_KEY（只有这条规则能拦住） 实测 1 处错误 [(' |
| PASS | 7 条口径边界反证全部命中（逐条点名，不是抽样） 逐条实测 [('problem_statement 只有 9 字', True), ('risk_and_mitigation 只有 9 字', True), ('aff |

### AC2

| 状态 | 断言 |
|---|---|
| PASS | change_type 在 engine 里正好 8 个值（逐值点名，不多不少） engine 实测 8 个 ['add_step', 'remove_step', 'modify_step', 'reorder_ste |
| PASS | change_type 在 JSON Schema enum 里正好 8 个值且与 engine 集合相等 Schema enum 8 个 ['add_step', 'remove_step', 'modify_step |
| PASS | change_type 在 Markdown 模板里也正好 8 个值（第三个来源） 模板里出现 8 个 ['add_step', 'change_form_field', 'change_owner_role', 'ch |
| PASS | 三处来源两两相等（engine == Schema == 模板） engine 8 / Schema 8 / 模板 8 |
| PASS | P1 有书面判定标准（判据 ≥2 条 + 时限 + 是否需关联复盘） 判据 3 条 ｜ 时限 24 小时 ｜ 需关联复盘=True ｜ 模板中逐条出现=True |
| PASS | P2 有书面判定标准（判据 ≥2 条 + 时限 + 是否需关联复盘） 判据 3 条 ｜ 时限 72 小时 ｜ 需关联复盘=True ｜ 模板中逐条出现=True |
| PASS | P3 有书面判定标准（判据 ≥2 条 + 时限 + 是否需关联复盘） 判据 2 条 ｜ 时限 168 小时 ｜ 需关联复盘=False ｜ 模板中逐条出现=True |
| PASS | 三档判定标准互不相同（不能一份文案套三档） 三档判据集合去重后 3 份（须为 3） |
| PASS | 三档时限严格递增（P1 < P2 < P3） 实测 24 / 72 / 168 小时 |
| PASS | 反证-P1/P2 要求关联复盘、P3 不要求（三档的边界差异真实存在） P1=True P2=True P3=False（须 True/True/False） |

### AC3

| 状态 | 断言 |
|---|---|
| PASS | Schema properties 字段数与顺序 == 14 个期望字段 Schema 实测 14 个 ['proposal_no', 'template_id', 'base_version_no', 'title', |
| PASS | Schema required 数组 == 14 个字段（全部必填） required 实测 14 个 |
| PASS | 字段对照表逐行列出 14 个字段且顺序与 Schema 相同 对照表实测 14 行 ['proposal_no', 'template_id', 'base_version_no', 'title', 'problem_ |
| PASS | 模板与 Schema 字段双向包含（各有、各无遗漏） 模板缺 无 ｜ Schema 多 无 ｜ 双向共 14 个字段 |
| PASS | 模板小节序号 1..14 与字段顺序一一对齐 模板实测 14 个小节，序号 ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '1 |
| PASS | 对照表每行都填了 Schema 约束与错误码（无空格子） 空单元格所在字段 无 |
| PASS | 反证-把模板里一个字段名改掉，双向包含必然变红（不是恒绿） 改坏后 Schema 侧缺 ['proposal_no']（须恰为 ['proposal_no']） |
| PASS | 子字段（evidence 4 项 + expected_impact 4 项）在模板里逐项出现 模板里缺少子字段 无 |
| PASS | 已如实声明表达力边界：before==after 只被校验器拦、Schema 表达不了 校验器报 1 处 E_CROSS ｜ Schema 报 0 处（须为 0，证明边界真实存在） |
| PASS | 该边界已写进字段对照表（不是只在代码里） 对照表含「表达力边界」小节=True ｜ 提到 modify_step=True |

### 范围

| 状态 | 断言 |
|---|---|
| PASS | Schema 的 change_item.required 含 step_no / before / after 三个键 实测 required=['step_no', 'before', 'after'] |
| PASS | Schema 的 $defs 定义了 nonempty_value（string minLength 1 / object minProperties 1）与 empty_value（enum [null, ""]） $ |
| PASS | change_type=add_step 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/after=[(N |
| PASS | change_type=remove_step 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/after= |
| PASS | change_type=modify_step 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/after= |
| PASS | change_type=reorder_steps 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/afte |
| PASS | change_type=change_sla 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/after=[ |
| PASS | change_type=change_owner_role 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/ |
| PASS | change_type=change_form_field 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/ |
| PASS | change_type=other 的合法形态（每步都写全 before/after）两条路径都判通过 校验器 0 错误=True ｜ jsonschema 0 错误=True ｜ before/after=[('现状' |
| PASS | 8 种 change_type 的合法形态全部通过（逐对象，不是抽样） 逐类型实测 [('add_step', True, True), ('remove_step', True, True), ('modify_ste |
| PASS | 缺 before / 缺 after / 该非空却为空（共 30 组）两条路径都判拒绝 漏判 无 ｜ 合计 30 组 |
| PASS | 同一份输入上，校验器与 Schema 的通过/拒绝结论逐组一致（不一致=0） 不一致明细 无 |
| PASS | 反证-Schema 的 modify_step 分支确实存在（不是「没有 if/then 就全过」） allOf 里 modify_step 分支数=1 |
| PASS | 反证-8 种 change_type 在 allOf 里逐个都有 if/then 分支（不是只补了一个） 实测分支 ['add_step', 'change_form_field', 'change_owner_role |
| PASS | evidence 取值为 0（投诉数 0）校验器报 0 处错误（不再误报 E_ITEM_KEY） 校验器错误 [] |
| PASS | evidence 取值为 0（投诉数 0）Schema 也判通过（两条路径一致） jsonschema 错误数=0 |
| PASS | evidence 取值为字符串 "0" 同样通过（value 允许 string 或 number） 校验器错误数=0 |
| PASS | 反向对照-把 value 整个键删掉，两条路径都必须报错（不是「一律放行」） 校验器 [('/evidence/0/value', 'E_ITEM_KEY')] ｜ jsonschema 错误数=1 |
| PASS | value 为 null 两条路径都判拒绝（「不为 null」这一半也真的查了） 校验器 [('/evidence/0/value', 'E_ITEM_KEY')] ｜ jsonschema 错误数=1 |
| PASS | expected_impact 取值为 0（current=0 / target=0）两条路径都通过 校验器错误数=0 ｜ jsonschema 错误数=0 |
| PASS | expected_impact 的 observe_period 为 null 必须判缺失（键在但值为 null） 校验器 [('/expected_impact/observe_period', 'E_ITEM_KEY |

## 二、交付物存在性（工单【交付物】6 项）

见上表 `[交付物]` 行：schema / 模板 / 脚本 / 对照表各带最小字节数阈值，示例与错误样例按**文件名逐个点名**（缺一即红），空壳（截断到 200 字节）也判红。

## 三、按 AC 分组的缺陷注入清单（12 处）

任一未被抓到即视为该组判据失效，与交付件缺陷同等严重。

| 编号 | 注入内容 | 目标文件 |
|---|---|---|
| I01 | 删除文件 | `proposal.schema.json` |
| I02 | 删除文件 | `template_proposal.md` |
| I03 | 删除文件 | `docs/field_mapping.md` |
| I04 | 删除文件 | `examples/02_change_sla.json` |
| I05 | 删除文件 | `examples/invalid/03_bad_pattern.json` |
| I06 | 截断到 200 字节（空壳） | `template_proposal.md` |
| I07 | 把 `"change_form_field",⏎        "othe` 改成 `"other"` | `proposal.schema.json` |
| I08 | 把 ``proposal_no` — 提案编号` 改成 ``proposal_num` — 提案编号` | `template_proposal.md` |
| I09 | 把 `"title": "太短了"` 改成 `"title": "这是一个长度完全合法的标题文本"` | `examples/invalid/04_title_too_short.json` |
| I10 | 把 `E.TITLE_MIN <= len(ti) <= E.TITLE_` 改成 `E.TITLE_MIN <= len(ti)` | `pkg/validator.py` |
| I11 | 把 `    worst, report = 0, {}` 改成 `    return 0  # 注入：CLI 恒成功` | `validate_proposal.py` |
| I12 | 把 `    v = jsonschema.Draft202012Vali` 改成 `    return []  # 注入：第二条路径恒报通过` | `pkg/checks.py` |

## 四、口径变异清单（16 处）

变异改的是**口径代码**（pkg/*.py），改完先重跑 `tools/gen.py` 让产物跟上再断言；注入改的是**已生成的交付物**，改完绝不能 regen（否则注入被覆盖）。两者分工不可互换。

| 编号 | 目标文件 | 改法 |
|---|---|---|
| M01 | `pkg/validator.py` | `def validate(doc):⏎    errs = []` → `def validate(doc):⏎    return []  # 变异：恒` |
| M02 | `pkg/engine.py` | `    ("other", "其他（需说明）", "before 与 after` → `    # 变异：删掉 other，只剩 7 个值` |
| M03 | `pkg/engine.py` | `           "criteria": ["仅涉及表述、表单提示或界面细节` → `           "criteria": ["触及合规、数据安全或对外承诺（` |
| M04 | `pkg/engine.py` | `TITLE_MIN, TITLE_MAX = 10, 60` → `TITLE_MIN, TITLE_MAX = 0, 60` |
| M05 | `pkg/engine.py` | `           "sla_hours": 24, "need_linked` → `           "sla_hours": 24, "need_linked` |
| M06 | `pkg/engine.py` | `TEXT_MIN = 10` → `TEXT_MIN = 0` |
| M07 | `pkg/validator.py` | `            if ct == "add_step":⏎       ` → `            if ct == "add_step":⏎       ` |
| M08 | `pkg/engine.py` | `           "sla_hours": 168, "need_linke` → `           "sla_hours": 12, "need_linked` |
| M09 | `pkg/validator.py` | `        if len(sites) < 1:⏎            e` → `        if False:⏎            err("/affe` |
| M10 | `pkg/schema.py` | `    if name == "change_type":⏎        re` → `    if name == "change_type":⏎        re` |
| M11 | `pkg/engine.py` | `    ("linked_review_no", "关联复盘编号", "stri` → `    # 变异：删掉 linked_review_no 字段，只剩 13 个` |
| M12 | `pkg/validator.py` | `    if pr in ("P1", "P2") and doc.get("l` → `    if False and pr in ("P1", "P2") and ` |
| M13 | `pkg/schema.py` | `    "modify_step": _nonempty_items(NONEM` → `    # 变异：删掉 modify_step 的 then 分支（before` |
| M14 | `pkg/validator.py` | `            elif ct in ("modify_step", "` → `            elif ct in ("modify_step", "` |
| M15 | `pkg/validator.py` | `                if not _present(it, k):` → `                if not it.get(k):` |
| M16 | `pkg/schema.py` | `            "required": ["step_no", "bef` → `            "required": ["step_no"],` |

## 五、阈值与处置

- 通过线：verify 100% PASS 且 0 SKIP；mutate CAUGHT 全部、MISSED 0、INVALID 0；inject 抓全部、未抓 0、注入失效 0；PII hits=0。
- 任一 MISSED / INVALID：视为判据失效，先补断言或补定向输入，再重新全跑；不得只重跑一次就宣布通过。
- 交付树只读：mutate 与 inject 全程比对交付树 sha256，差异必须为 0（防变异残留进包）。
- 跨平台：Windows 与 Ubuntu 各自跑一遍，两侧 verify 日志随包在 `report/`。
