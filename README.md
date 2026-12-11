# SOP 改进提案格式规范与 JSON Schema（S6-SOPR-012）

会员空间平台的 SOP 改进提案统一格式：JSON Schema、人工填写模板、逐字段校验脚本、3 个虚构示例、5 个错误样例、字段对照表。

## 快速开始

```bash
python validate_proposal.py examples/01_add_step.json      # 通过 → 退出码 0
python validate_proposal.py examples/invalid              # 5 个错误样例 → 退出码 1
python tools/verify.py                                    # 全部 51 条断言
python tools/mutate.py                                    # 12 处口径改坏，必须全部变红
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
