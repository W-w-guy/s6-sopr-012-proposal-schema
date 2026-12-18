# SOP 改进提案格式规范与 JSON Schema（S6-SOPR-012）

会员空间平台的 SOP 改进提案统一格式：JSON Schema、人工填写模板、逐字段校验脚本、3 个虚构示例、5 个错误样例、字段对照表。

## 快速开始

```bash
python validate_proposal.py examples/01_add_step.json      # 通过 → 退出码 0
python validate_proposal.py examples/invalid              # 5 个错误样例 → 退出码 1
python tools/verify.py                                    # 全部 73 条断言
python tools/mutate.py                                    # 16 处口径改坏，必须全部变红
python tools/inject.py                                    # 12 处交付物注入，必须全部变红
python tools/selfcheck.py                                 # 一条命令跑完全套（买家视角）
```

依赖：Python 3.11+。校验主路径零第三方依赖；`jsonschema`（可选）用于**第二条独立验证路径**——装了就用官方库按 draft 2020-12 再判一遍，未装时该条断言记 SKIP 并单列，不冒充通过。

## 交付物

| 文件 | 说明 |
|---|---|
| `proposal.schema.json` | JSON Schema（draft 2020-12），14 个字段全部必填 |
| `template_proposal.md` | 面向人工填写的模板，与 Schema 同源生成 |
| `validate_proposal.py` | 逐字段校验脚本，输出 JSON 指针 + 错误码 |
| `examples/*.json` | 3 个虚构示例（增加步骤 / 调整 SLA / 更换负责角色） |
| `examples/invalid/*.json` | 5 个错误样例，各只坏一处 |
| `docs/field_mapping.md` | 字段对照表（模板 ↔ Schema ↔ 校验器） |

## change_detail：逐步骤写变更前与变更后（Schema 与校验器同表）

`$defs/change_item` 的 required 是 `step_no` / `before` / `after` 三个键 —— 每一步都必须写出变更前与变更后；值能否为空**只由 change_type 决定**：

| change_type | before | after | 其它 |
|---|---|---|---|
| `add_step` | 必须为空（null 或 ""） | 必须非空 | — |
| `remove_step` | 必须非空 | 必须为空 | — |
| `modify_step` | 必须非空 | 必须非空 | 两者不得完全相同（仅校验器可判） |
| `reorder_steps` | 必须非空 | 必须非空 | 至少 2 项 |
| `change_sla` | 非空对象 | 非空对象 | 两侧都要 `sla_hours` > 0 |
| `change_owner_role` | 非空对象 | 非空对象 | 两侧都要非空 `owner_role` |
| `change_form_field` | 必须非空 | 非空对象 | `after.form_field` 必填 |
| `other` | 必须非空 | 必须非空 | `description` 必填且 >= 10 字 |

「非空」在 draft 2020-12 里能表达（`$defs/nonempty_value` = string minLength 1 或 object minProperties 1），所以这些约束**真的写进了 Schema**；唯一表达不了的是「before 与 after 不相同」，属表达力边界（见 `docs/field_mapping.md`）。

## evidence：取值 0 不是缺失

校验器判「键存在且值不为 null」（不是真值判定），因此 `value: 0`（如「投诉数 0」）两条路径都判通过；`value` 缺失或为 null 两条路径都判拒绝。

## 为什么模板与 Schema 一定能对上

两者都由 `pkg/engine.py` 的同一份字段清单生成（`tools/gen.py`），`verify` 再用一条断言做**双向包含**核对；`tools/inject.py` 的 I08 把模板里一个字段名改掉后，该断言立刻变红——证明它不是恒绿。

## 目录

```
proposal.schema.json / template_proposal.md / validate_proposal.py
pkg/      engine.py（口径） validator.py（逐字段校验） schema.py（Schema 生成） checks.py（断言）
tools/    gen / verify / mutate / inject / build_docs / pii_scan / make_zip / selfcheck
examples/ 3 个示例 + invalid/ 5 个错误样例 + expected_errors.json
docs/     field_mapping.md + VERIFICATION_MATRIX.md
report/   双平台实跑日志
```
