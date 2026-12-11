# 数据来源与可复核性（DATA_PROVENANCE）

## 数据全部虚构，且由脚本生成

- 3 个示例与 5 个错误样例都由 `tools/gen.py` 生成，源码即数据：`pkg/engine.py` 定义字段与口径，`tools/gen.py` 写出 JSON。没有外部数据源、不联网、不读系统时间。
- 企业/站点/人名一律用 `示例`、`SITE-DEMO-` 前缀；编号形如 `SOPP-2026-001`、`REV-2026-011`，均为保留示例号段。
- 复现命令：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑后校验和必须全 OK）。

## 可复核项

- 种子/随机：无随机数，无时间戳，产物字节完全由代码决定 → 重跑幂等。
- 产出规模：Schema 1 份、模板 1 份、对照表 1 份、示例 3 个、错误样例 5 个、期望错误表 1 份。
- PII 扫描：`python tools/pii_scan.py` 输出 `scanned=38 hits=0`（判据是 hits=0；扫描文件数随产物增减，不作契约）。

## 校验脚本自身可复核

- `python validate_proposal.py examples/` 汇总行给出「通过/字段错误/读取失败」三个计数。
- 错误样例的期望错误记录在 `examples/expected_errors.json`，逐个写清 JSON 指针与错误码；`verify` 逐样例断言「恰好报出这一处」。
