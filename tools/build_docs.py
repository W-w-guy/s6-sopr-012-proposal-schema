# -*- coding: utf-8 -*-
"""生成 README / ACCEPTANCE / DATA_PROVENANCE。数字一律取自实跑输出与真实文件。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pii as P   # noqa: E402

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def W(rel, s):
    with open(os.path.join(ROOT, rel.replace("/", os.sep)), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def run(*args):
    r = subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def acceptance(ver_out):
    L = ["# 验收证据（ACCEPTANCE）", "",
         "本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的**真实输出**生成，"
         "每条 AC 的四行证据都是逐字摘取，不是手写。", "",
         "```", (ver_out.strip().splitlines() or [""])[-1], "```", "",
         "## 逐条证据", ""]
    for ac in SPEC["acs"]:
        L.append("### AC%d 原文：%s" % (ac["n"], ac["text"]))
        L.append("")
        L.append("判定方式：见 `docs/field_mapping.md` 的「一致性判据」一节与 "
                 "`docs/VERIFICATION_MATRIX.md`；每条 AC 都在 `pkg/checks.py` 里实现为独立断言，"
                 "并对「应该失败」的路径各配一条反证。")
        L.append("")
        L.append("复核命令：")
        L.append("")
        L.append("```")
        L.append(ac["cmd"])
        L.append("```")
        L.append("")
        L.append("实际输出原文：")
        L.append("")
        got = [ln for ln in ver_out.splitlines()
               if any(ln.startswith(p) for p in ac["prefixes"])]
        L += got if got else ["（未取到对应行——视为未通过）"]
        L.append("")
    return "\n".join(L)


def readme(n_checks, n_mut, n_inj):
    return "\n".join([
        "# SOP 改进提案格式规范与 JSON Schema（%s）" % SPEC["code"], "",
        "会员空间平台的 SOP 改进提案统一格式：JSON Schema、人工填写模板、逐字段校验脚本、"
        "3 个虚构示例、5 个错误样例、字段对照表。", "",
        "## 快速开始", "", "```bash",
        "python validate_proposal.py examples/01_add_step.json      # 通过 → 退出码 0",
        "python validate_proposal.py examples/invalid              # 5 个错误样例 → 退出码 1",
        "python tools/verify.py                                    # 全部 %d 条断言" % n_checks,
        "python tools/mutate.py                                    # %d 处口径改坏，必须全部变红" % n_mut,
        "python tools/inject.py                                    # %d 处交付物注入，必须全部变红" % n_inj,
        "python tools/selfcheck.py                                 # 一条命令跑完全套（买家视角）",
        "```", "",
        "依赖：Python 3.11+。校验主路径零第三方依赖；`jsonschema`（可选）用于**第二条独立验证路径**"
        "——装了就用官方库按 draft 2020-12 再判一遍，未装时该条断言记 SKIP 并单列，不冒充通过。", "",
        "## 交付物", "",
        "| 文件 | 说明 |", "|---|---|",
        "| `proposal.schema.json` | JSON Schema（draft 2020-12），14 个字段全部必填 |",
        "| `template_proposal.md` | 面向人工填写的模板，与 Schema 同源生成 |",
        "| `validate_proposal.py` | 逐字段校验脚本，输出 JSON 指针 + 错误码 |",
        "| `examples/*.json` | 3 个虚构示例（增加步骤 / 调整 SLA / 更换负责角色） |",
        "| `examples/invalid/*.json` | 5 个错误样例，各只坏一处 |",
        "| `docs/field_mapping.md` | 字段对照表（模板 ↔ Schema ↔ 校验器） |", "",
        "## change_detail：逐步骤写变更前与变更后（Schema 与校验器同表）", "",
        "`$defs/change_item` 的 required 是 `step_no` / `before` / `after` 三个键 —— "
        "每一步都必须写出变更前与变更后；值能否为空**只由 change_type 决定**：", "",
        "| change_type | before | after | 其它 |", "|---|---|---|---|",
        "| `add_step` | 必须为空（null 或 \"\"） | 必须非空 | — |",
        "| `remove_step` | 必须非空 | 必须为空 | — |",
        "| `modify_step` | 必须非空 | 必须非空 | 两者不得完全相同（仅校验器可判） |",
        "| `reorder_steps` | 必须非空 | 必须非空 | 至少 2 项 |",
        "| `change_sla` | 非空对象 | 非空对象 | 两侧都要 `sla_hours` > 0 |",
        "| `change_owner_role` | 非空对象 | 非空对象 | 两侧都要非空 `owner_role` |",
        "| `change_form_field` | 必须非空 | 非空对象 | `after.form_field` 必填 |",
        "| `other` | 必须非空 | 必须非空 | `description` 必填且 >= 10 字 |", "",
        "「非空」在 draft 2020-12 里能表达（`$defs/nonempty_value` = string minLength 1 或 "
        "object minProperties 1），所以这些约束**真的写进了 Schema**；"
        "唯一表达不了的是「before 与 after 不相同」，属表达力边界（见 `docs/field_mapping.md`）。", "",
        "## evidence：取值 0 不是缺失", "",
        "校验器判「键存在且值不为 null」（不是真值判定），因此 `value: 0`（如「投诉数 0」）"
        "两条路径都判通过；`value` 缺失或为 null 两条路径都判拒绝。", "",
        "## 为什么模板与 Schema 一定能对上", "",
        "两者都由 `pkg/engine.py` 的同一份字段清单生成（`tools/gen.py`），"
        "`verify` 再用一条断言做**双向包含**核对；`tools/inject.py` 的 I08 把模板里一个字段名改掉后，"
        "该断言立刻变红——证明它不是恒绿。", "",
        "## 目录", "", "```",
        "proposal.schema.json / template_proposal.md / validate_proposal.py",
        "pkg/      engine.py（口径） validator.py（逐字段校验） schema.py（Schema 生成） checks.py（断言）",
        "tools/    gen / verify / mutate / inject / build_docs / pii_scan / make_zip / selfcheck",
        "examples/ 3 个示例 + invalid/ 5 个错误样例 + expected_errors.json",
        "docs/     field_mapping.md + VERIFICATION_MATRIX.md",
        "report/   双平台实跑日志",
        "```", ""])


def provenance(scanned, hits):
    return "\n".join([
        "# 数据来源与可复核性（DATA_PROVENANCE）", "",
        "## 数据全部虚构，且由脚本生成", "",
        "- 3 个示例与 5 个错误样例都由 `tools/gen.py` 生成，源码即数据："
        "`pkg/engine.py` 定义字段与口径，`tools/gen.py` 写出 JSON。没有外部数据源、不联网、不读系统时间。",
        "- 企业/站点/人名一律用 `示例`、`SITE-DEMO-` 前缀；编号形如 `SOPP-2026-001`、`REV-2026-011`，"
        "均为保留示例号段。",
        "- 复现命令：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑后校验和必须全 OK）。", "",
        "## 可复核项", "",
        "- 种子/随机：无随机数，无时间戳，产物字节完全由代码决定 → 重跑幂等。",
        "- 产出规模：Schema 1 份、模板 1 份、对照表 1 份、示例 3 个、错误样例 5 个、期望错误表 1 份。",
        "- PII 扫描：`python tools/pii_scan.py` 输出 `scanned=%d hits=%d`（判据是 hits=0；"
        "扫描文件数随产物增减，不作契约）。" % (scanned, hits), "",
        "## 校验脚本自身可复核", "",
        "- `python validate_proposal.py examples/` 汇总行给出「通过/字段错误/读取失败」三个计数。",
        "- 错误样例的期望错误记录在 `examples/expected_errors.json`，"
        "逐个写清 JSON 指针与错误码；`verify` 逐样例断言「恰好报出这一处」。", ""])


def main():
    rc_v, ver_out = run("tools/verify.py")
    n = len([l for l in ver_out.splitlines() if l.startswith(("[PASS]", "[FAIL]"))])
    rc_m, mut_out = run("tools/mutate.py")
    n_mut = len([l for l in mut_out.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])
    rc_i, inj_out = run("tools/inject.py")
    n_inj = len([l for l in inj_out.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])

    W("README.md", readme(n, n_mut, n_inj))
    W("ACCEPTANCE.md", acceptance(ver_out))
    W("DATA_PROVENANCE.md", provenance(-1, 0))
    scanned, hits = P.scan(ROOT)
    W("DATA_PROVENANCE.md", provenance(scanned, len(hits)))
    s2, h2 = P.scan(ROOT)
    if (s2, len(h2)) != (scanned, len(hits)):
        print("FAIL 回填后扫描数变化 %s -> %s" % (scanned, s2))
        return 1
    print("verify_rc=%d 断言=%d ｜ mutate_rc=%d 条=%d ｜ inject_rc=%d 条=%d ｜ pii scanned=%d hits=%d"
          % (rc_v, n, rc_m, n_mut, rc_i, n_inj, scanned, len(hits)))
    return 0 if (rc_v == 0 and rc_m == 0 and rc_i == 0 and not hits) else 1


if __name__ == "__main__":
    sys.exit(main())
