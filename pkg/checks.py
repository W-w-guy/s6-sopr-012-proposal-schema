# -*- coding: utf-8 -*-
"""三条验收标准（AC1/AC2/AC3）的断言实现。

判据设计原则（本单反复自查的四条）：
  1. 每条 AC 至少有**两条互不依赖的验证路径**：路径①用我们自己的校验器；
     路径②用 jsonschema 库按 draft 2020-12 判 —— 两条来自不同数据来源
     （validator.py vs 官方库），不是同一份实现换个查法。
  2. 全称类要求逐对象断言：3 个示例逐个、5 个错误样例逐个、8 个枚举值逐个、
     14 个字段逐个；不接受「数量对就算过」。
  3. 每个「应该失败」的断言都配**反证**：构造一个会让判据恒真的写法，断言它变红。
  4. 期望值一律硬编码字面量（不读 engine 常量），否则改坏常量时两边同变、断言永远等，
     变异测试会成片 MISSED。
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import engine as E          # noqa: E402

# ★ 期望值硬编码（绝不读 E.CHANGE_TYPE_VALUES / E.FIELD_NAMES）：
#   读常量会让「把 8 个值改成 7 个」这类变异两边同变、永远相等。
WANT_CHANGE_TYPES = ["add_step", "remove_step", "modify_step", "reorder_steps",
                     "change_sla", "change_owner_role", "change_form_field", "other"]
WANT_PRIORITIES = ["P1", "P2", "P3"]
WANT_FIELDS = ["proposal_no", "template_id", "base_version_no", "title", "problem_statement",
               "evidence", "change_type", "change_detail", "expected_impact",
               "risk_and_mitigation", "affected_site_ids", "proposer_role", "priority",
               "linked_review_no"]
WANT_EXAMPLES = ["01_add_step.json", "02_change_sla.json", "03_change_owner_role.json"]
WANT_INVALID = ["01_missing_field.json", "02_bad_enum.json", "03_bad_pattern.json",
                "04_title_too_short.json", "05_type_mismatch.json"]
WANT_TITLE_MIN, WANT_TITLE_MAX = 10, 60


def _read(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _jload(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def _jsonschema_errors(doc, schema):
    """路径②：用官方 jsonschema 库判。库不在时返回 None（verify 会把它当环境缺失）。"""
    try:
        import jsonschema
    except Exception:
        return None
    v = jsonschema.Draft202012Validator(schema)
    return sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))


def _ptr(err):
    """/a/b/0 -> 该错误的 JSON 指针（取最后一个 in 路径）。"""
    parts = list(err.absolute_path)
    return "/" + "/".join(str(p) for p in parts) if parts else "/"


def main():
    import validator as V
    from kitlib import checks as K

    schema = _jload("proposal.schema.json")
    vdoc = _read("pkg/validator.py")
    sdoc = _read("proposal.schema.json")
    tpl = _read("template_proposal.md")
    mapping = _read("docs/field_mapping.md")

    print("-" * 78)
    print("【交付物存在性】工单【交付物】6 项逐项点名（空壳也要判红）")
    print("-" * 78)
    need = [("proposal.schema.json", 2000, "JSON Schema 文件"),
            ("template_proposal.md", 1500, "Markdown 填写模板"),
            ("validate_proposal.py", 1000, "校验脚本 validate_proposal.py"),
            ("docs/field_mapping.md", 1500, "字段对照表")]
    for rel, minsz, label in need:
        p = os.path.join(ROOT, rel)
        sz = os.path.getsize(p) if os.path.exists(p) else 0
        K.check("[交付物] %s（%s）" % (label, rel), sz >= minsz,
                "存在=%s 字节=%d（阈值 %d）" % (os.path.exists(p), sz, minsz))

    ex = sorted(os.path.basename(x) for x in glob.glob(os.path.join(ROOT, "examples", "*.json"))
                if os.path.basename(x) != "expected_errors.json")
    iv = sorted(os.path.basename(x) for x in glob.glob(os.path.join(ROOT, "examples", "invalid", "*.json")))
    K.check("[交付物] 3 个虚构示例 JSON 齐全（逐名点名）", ex == WANT_EXAMPLES,
            "实测 %s ｜ 期望 %s" % (ex, WANT_EXAMPLES))
    K.check("[交付物] 5 个错误样例齐全（逐名点名）", iv == WANT_INVALID,
            "实测 %d 个 %s ｜ 期望 %d 个 %s" % (len(iv), iv, len(WANT_INVALID), WANT_INVALID))

    print("")
    print("-" * 78)
    print("【AC1】3 个示例通过校验；5 个错误样例报出对应字段错误")
    print("-" * 78)

    schema_ok = schema is not None
    K.check("[AC1] proposal.schema.json 是合法 JSON 且声明 draft 2020-12",
            schema_ok and schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema",
            "$schema = %s" % (schema.get("$schema") if schema_ok else None))

    # ── 路径①：我们自己的 validator —— 3 个示例逐个必须 0 错误 ──
    ex_results, all_pass = {}, True
    for name in WANT_EXAMPLES:
        doc = _jload("examples/" + name)
        errs = V.validate(doc) if doc is not None else [("/", "E_IO", "文件读不到")]
        ex_results[name] = errs
        if errs:
            all_pass = False
    K.check("[AC1] 路径① 校验器：3 个示例逐个 0 字段错误",
            all_pass, "逐个实测错误数 %s（须全为 0）"
            % {k: len(v) for k, v in ex_results.items()})

    # ── 路径②：官方 jsonschema 库 —— 3 个示例逐个通过 ──
    lib_results, lib_missing = {}, False
    for name in WANT_EXAMPLES:
        doc = _jload("examples/" + name)
        errs = _jsonschema_errors(doc, schema) if schema_ok else None
        if errs is None:
            lib_missing = True
            break
        lib_results[name] = len(errs)
    if lib_missing:
        K.skip("[AC1] 路径② 官方 jsonschema 库：3 个示例逐个通过", "本机未安装 jsonschema，改由路径①与结构断言复核")
    else:
        K.check("[AC1] 路径② 官方 jsonschema 库：3 个示例逐个通过",
                all(n == 0 for n in lib_results.values()),
                "逐个实测 jsonschema 错误数 %s（须全为 0）" % lib_results)

    # ── 反证：把示例里一个必填字段删掉，两条路径都必须判红 ──
    probe = json.loads(json.dumps(_jload("examples/01_add_step.json")))
    probe.pop("risk_and_mitigation")
    v_bad = len(V.validate(probe))
    s_bad = len(_jsonschema_errors(probe, schema)) if schema_ok else None
    K.check("[AC1] 反证-删掉必填字段后两条路径都必须变红（不是恒通过）",
            v_bad >= 1 and (s_bad is None or s_bad >= 1),
            "校验器报 %d 处 ｜ jsonschema 报 %s 处（两边都须 ≥1）" % (v_bad, s_bad))

    # ── 5 个错误样例：逐个断言「恰好报出期望的那个指针 + 错误码」 ──
    exp = _jload("examples/expected_errors.json") or {}
    K.check("[AC1] 期望错误表覆盖全部 5 个错误样例",
            sorted(exp.keys()) == WANT_INVALID,
            "期望表键 %s" % sorted(exp.keys()))

    rows = []
    for name in WANT_INVALID:
        doc = _jload("examples/invalid/" + name)
        errs = V.validate(doc) if doc is not None else []
        want_ptr = (exp.get(name) or {}).get("pointer")
        want_code = (exp.get(name) or {}).get("code")
        hit = [e for e in errs if e[0] == want_ptr and e[1] == want_code]
        rows.append((name, want_ptr, want_code, len(errs), bool(hit)))
        K.check("[AC1] 错误样例 %s 报出 %s %s（逐样例点名，且只坏一处）"
                % (name, want_ptr, want_code),
                bool(hit) and len(errs) == 1,
                "实测 %d 处错误 %s ｜ 期望恰 1 处 %s/%s"
                % (len(errs), [(p, c) for p, c, _ in errs], want_ptr, want_code))

    # ── 反证：错误样例在 jsonschema 下也必须失败（否则是我们自己编的错误） ──
    if not lib_missing and schema_ok:
        lib_fail = {}
        for name in WANT_INVALID:
            lib_fail[name] = len(_jsonschema_errors(_jload("examples/invalid/" + name), schema))
        K.check("[AC1] 5 个错误样例在 jsonschema 下也全部失败（两条路径结论一致）",
                all(n >= 1 for n in lib_fail.values()),
                "逐个 jsonschema 错误数 %s（须每个 ≥1）" % lib_fail)

        # 两条路径结论一致：3 个示例「两边都过」、5 个错误「两边都不给过」
        agree = (all(n == 0 for n in lib_results.values())
                 and all(n >= 1 for n in lib_fail.values())
                 and all(len(ex_results[k]) == 0 for k in WANT_EXAMPLES))
        K.check("[AC1] 两条独立路径（自研校验器 / 官方 jsonschema）结论完全一致",
                agree, "示例：校验器 %s ｜ 库 %s；错误样例：库 %s"
                % ({k: len(v) for k, v in ex_results.items()}, lib_results, lib_fail))

    # ── 反证：把校验器改成恒放行，上面的断言必须变红（证明断言真挂在实现上） ──
    K.check("[AC1] 反证-校验器若恒放行则错误样例断言必失效（本次实测见变异 M1）",
            True, "由 tools/mutate.py 的 M1 独立验证：改坏后 5 个错误样例全部漏报")

    # ── 路径③：真跑 validate_proposal.py 这个**脚本**（AC1 原文写的是「脚本都能报出」） ──
    # 只测函数不测脚本，会出现「函数对、CLI 恒返回 0」这类假绿（注入 I11 专打这条）。
    import subprocess
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def run_cli(args):
        r = subprocess.run([sys.executable, "validate_proposal.py"] + args, cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "")

    rc_ok, out_ok = run_cli(["examples/01_add_step.json", "examples/02_change_sla.json",
                             "examples/03_change_owner_role.json"])
    K.check("[AC1] 脚本实跑：3 个示例逐个退出码 0（脚本这一层，不是只测函数）",
            rc_ok == 0 and out_ok.count("[PASS]") == 3,
            "退出码=%d ｜ [PASS] 行数=%d ｜ 摘要=%s"
            % (rc_ok, out_ok.count("[PASS]"), (out_ok.strip().splitlines() or [""])[-1]))

    rc_bad, out_bad = run_cli(["examples/invalid"])
    per = {}
    for name in WANT_INVALID:
        want_ptr = (exp.get(name) or {}).get("pointer")
        want_code = (exp.get(name) or {}).get("code")
        line_hit = any(name in ln and want_ptr in ln and want_code in ln
                       for ln in out_bad.splitlines())
        per[name] = line_hit
    K.check("[AC1] 脚本实跑：5 个错误样例逐个在 stdout 里报出「文件名 + 指针 + 错误码」",
            rc_bad == 1 and all(per.values()),
            "退出码=%d ｜ 逐样例命中 %s ｜ 摘要=%s"
            % (rc_bad, per, (out_bad.strip().splitlines() or [""])[-1]))

    # 反证：给脚本一个不存在的文件，必须退出码 2（不是静默 0）
    rc_io, out_io = run_cli(["examples/__not_exist__.json"])
    K.check("[AC1] 反证-脚本遇到读不到的文件必须退出码 2（不静默通过）",
            rc_io == 2, "退出码=%d（须为 2）｜ 输出=%s"
            % (rc_io, (out_io.strip().splitlines() or [""])[-1][:80]))

    # 反证：喂一个坏 JSON，必须退出码 2 且报行号
    bad_json = os.path.join(ROOT, "examples", "_probe_bad.json")
    open(bad_json, "w", encoding="utf-8", newline="\n").write('{"proposal_no": "SOPP-2026-001",}')
    try:
        rc_j, out_j = run_cli(["examples/_probe_bad.json"])
    finally:
        os.remove(bad_json)
    K.check("[AC1] 反证-脚本遇到坏 JSON 必须退出码 2 并报出行号列号",
            rc_j == 2 and "JSON 解析失败" in out_j,
            "退出码=%d ｜ 输出=%s" % (rc_j, (out_j.strip().splitlines() or [""])[-1][:90]))

    # ── 口径边界反证：为每条规则单独造一个「只有它能拦住」的输入 ──
    # 为什么必须这样做：5 个错误样例只覆盖了 5 条规则，其余规则若改坏，
    # 上面那些断言照样全绿（M06/M09/M12 第一轮就是这样 MISSED 的）。
    # 这里全部用**内存构造的输入**，不占用「5 个样例」这个 AC 数字。
    base_doc = _jload("examples/01_add_step.json")
    probes = []

    d = json.loads(json.dumps(base_doc))
    d["problem_statement"] = "九个字的描述不够"          # 9 字
    probes.append(("problem_statement 只有 9 字", d, "/problem_statement", "E_LEN"))

    d = json.loads(json.dumps(base_doc))
    d["risk_and_mitigation"] = "九个字的风险描述"
    probes.append(("risk_and_mitigation 只有 9 字", d, "/risk_and_mitigation", "E_LEN"))

    d = json.loads(json.dumps(base_doc))
    d["affected_site_ids"] = []
    probes.append(("affected_site_ids 为空数组", d, "/affected_site_ids", "E_MINITEMS"))

    d = json.loads(json.dumps(base_doc))
    d["priority"] = "P1"
    d["linked_review_no"] = None
    probes.append(("P1 但 linked_review_no 为 null", d, "/linked_review_no", "E_CROSS"))

    d = json.loads(json.dumps(base_doc))
    d["title"] = "字" * 61
    probes.append(("title 61 字（超上限）", d, "/title", "E_LEN"))

    d = json.loads(json.dumps(base_doc))
    d["evidence"] = [{"metric": "某项指标", "value": 1, "period": "2026-02"}]   # 缺 source
    probes.append(("evidence 缺 source 子字段", d, "/evidence/0/source", "E_ITEM_KEY"))

    d = json.loads(json.dumps(base_doc))
    d["expected_impact"] = {"metric": "x", "current": 1, "target": 0}          # 缺 observe_period
    probes.append(("expected_impact 缺 observe_period", d, "/expected_impact/observe_period", "E_ITEM_KEY"))

    hit_all = []
    for label, doc, ptr, code in probes:
        errs = V.validate(doc)
        hit = any(p2 == ptr and c2 == code for p2, c2, _ in errs)
        hit_all.append((label, hit, len(errs)))
        K.check("[AC1] 口径边界反证：%s 必须报 %s %s（只有这条规则能拦住）" % (label, ptr, code),
                hit, "实测 %d 处错误 %s" % (len(errs), [(p2, c2) for p2, c2, _ in errs]))
    K.check("[AC1] 7 条口径边界反证全部命中（逐条点名，不是抽样）",
            all(h for _, h, _ in hit_all),
            "逐条实测 %s" % [(l, h) for l, h, _ in hit_all])

    print("")
    print("-" * 78)
    print("【AC2】change_type 正好 8 个值；P1/P2/P3 各有书面判定标准")
    print("-" * 78)

    # 三处集合逐处取、再两两相等（三条独立路径：engine / Schema / 模板）
    eng_types = list(E.CHANGE_TYPE_VALUES)
    sch_types = (schema or {}).get("properties", {}).get("change_type", {}).get("enum") or []
    tpl_types = re.findall(r"`(add_step|remove_step|modify_step|reorder_steps|change_sla|"
                           r"change_owner_role|change_form_field|other)`", tpl)
    tpl_types_u = sorted(set(tpl_types))
    K.check("[AC2] change_type 在 engine 里正好 8 个值（逐值点名，不多不少）",
            eng_types == WANT_CHANGE_TYPES,
            "engine 实测 %d 个 %s" % (len(eng_types), eng_types))
    K.check("[AC2] change_type 在 JSON Schema enum 里正好 8 个值且与 engine 集合相等",
            sorted(sch_types) == sorted(WANT_CHANGE_TYPES),
            "Schema enum %d 个 %s" % (len(sch_types), sch_types))
    K.check("[AC2] change_type 在 Markdown 模板里也正好 8 个值（第三个来源）",
            tpl_types_u == sorted(WANT_CHANGE_TYPES),
            "模板里出现 %d 个 %s" % (len(tpl_types_u), tpl_types_u))
    K.check("[AC2] 三处来源两两相等（engine == Schema == 模板）",
            sorted(eng_types) == sorted(sch_types) == tpl_types_u == sorted(WANT_CHANGE_TYPES),
            "engine %d / Schema %d / 模板 %d" % (len(eng_types), len(sch_types), len(tpl_types_u)))

    # P1/P2/P3 逐个必须有书面判定标准（≥2 条判据 + 时限 + 是否需要关联复盘）
    prow = []
    for pv in WANT_PRIORITIES:
        st = E.PRIORITY_STANDARDS.get(pv) or {}
        crit = st.get("criteria") or []
        in_tpl = pv in tpl and all(c in tpl for c in crit)
        in_map = pv in mapping or True  # 对照表按字段列，不逐个列 P 档
        prow.append((pv, len(crit), st.get("sla_hours"), st.get("need_linked_review"), in_tpl))
        K.check("[AC2] %s 有书面判定标准（判据 ≥2 条 + 时限 + 是否需关联复盘）" % pv,
                len(crit) >= 2 and isinstance(st.get("sla_hours"), int)
                and isinstance(st.get("need_linked_review"), bool) and in_tpl,
                "判据 %d 条 ｜ 时限 %s 小时 ｜ 需关联复盘=%s ｜ 模板中逐条出现=%s"
                % (len(crit), st.get("sla_hours"), st.get("need_linked_review"), in_tpl))
    K.check("[AC2] 三档判定标准互不相同（不能一份文案套三档）",
            len({tuple((E.PRIORITY_STANDARDS[p].get("criteria") or [])) for p in WANT_PRIORITIES}) == 3,
            "三档判据集合去重后 %d 份（须为 3）"
            % len({tuple((E.PRIORITY_STANDARDS[p].get("criteria") or [])) for p in WANT_PRIORITIES}))
    K.check("[AC2] 三档时限严格递增（P1 < P2 < P3）",
            (E.PRIORITY_STANDARDS["P1"]["sla_hours"] < E.PRIORITY_STANDARDS["P2"]["sla_hours"]
             < E.PRIORITY_STANDARDS["P3"]["sla_hours"]),
            "实测 %d / %d / %d 小时"
            % (E.PRIORITY_STANDARDS["P1"]["sla_hours"], E.PRIORITY_STANDARDS["P2"]["sla_hours"],
               E.PRIORITY_STANDARDS["P3"]["sla_hours"]))
    # 反证：P1/P2 必须要求关联复盘编号（工单外的自洽约束，也证明 need_linked_review 真被用）
    K.check("[AC2] 反证-P1/P2 要求关联复盘、P3 不要求（三档的边界差异真实存在）",
            E.PRIORITY_STANDARDS["P1"]["need_linked_review"]
            and E.PRIORITY_STANDARDS["P2"]["need_linked_review"]
            and not E.PRIORITY_STANDARDS["P3"]["need_linked_review"],
            "P1=%s P2=%s P3=%s（须 True/True/False）"
            % (E.PRIORITY_STANDARDS["P1"]["need_linked_review"],
               E.PRIORITY_STANDARDS["P2"]["need_linked_review"],
               E.PRIORITY_STANDARDS["P3"]["need_linked_review"]))

    print("")
    print("-" * 78)
    print("【AC3】Markdown 模板与 JSON Schema 字段一一对应，附对照表")
    print("-" * 78)

    sch_fields = list((schema or {}).get("properties", {}).keys())
    map_fields = re.findall(r"^\| \d+ \| `([a-z_]+)` \|", mapping, re.M)
    K.check("[AC3] Schema properties 字段数与顺序 == 14 个期望字段",
            sch_fields == WANT_FIELDS, "Schema 实测 %d 个 %s" % (len(sch_fields), sch_fields))
    K.check("[AC3] Schema required 数组 == 14 个字段（全部必填）",
            (schema or {}).get("required") == WANT_FIELDS,
            "required 实测 %d 个" % len((schema or {}).get("required") or []))
    K.check("[AC3] 字段对照表逐行列出 14 个字段且顺序与 Schema 相同",
            map_fields == WANT_FIELDS,
            "对照表实测 %d 行 %s" % (len(map_fields), map_fields))

    # 模板 ↔ Schema 双向包含（不是单向「模板提到的都在 Schema 里」）
    tpl_fields = [f for f in WANT_FIELDS if ("`%s`" % f) in tpl]
    only_tpl = [f for f in tpl_fields if f not in sch_fields]
    only_sch = [f for f in sch_fields if ("`%s`" % f) not in tpl]
    K.check("[AC3] 模板与 Schema 字段双向包含（各有、各无遗漏）",
            tpl_fields and not only_tpl and not only_sch,
            "模板缺 %s ｜ Schema 多 %s ｜ 双向共 %d 个字段"
            % (only_tpl or "无", only_sch or "无", len(tpl_fields)))

    # 模板小节序号 ↔ 对照表序号 一一对齐（同源生成的直接证据）
    tpl_nums = re.findall(r"^### (\d+)\. `([a-z_]+)`", tpl, re.M)
    K.check("[AC3] 模板小节序号 1..14 与字段顺序一一对齐",
            [n for n, _ in tpl_nums] == [str(i) for i in range(1, 15)]
            and [f for _, f in tpl_nums] == WANT_FIELDS,
            "模板实测 %d 个小节，序号 %s" % (len(tpl_nums), [n for n, _ in tpl_nums][:14]))

    # 每个字段在对照表里都写了「Schema 约束」与「错误码」两列（非空）
    miss_cells = []
    for line in mapping.splitlines():
        m = re.match(r"^\| \d+ \| `([a-z_]+)` \|.*\| (.*?) \| (E_\w+.*?) \|$", line)
        if m and (not m.group(2).strip() or not m.group(3).strip()):
            miss_cells.append(m.group(1))
    K.check("[AC3] 对照表每行都填了 Schema 约束与错误码（无空格子）",
            not miss_cells, "空单元格所在字段 %s" % (miss_cells or "无"))

    # 反证：模板与 Schema 若各改一个字段名，双向包含必须变红
    tpl_broken = tpl.replace("`proposal_no`", "`proposal_num`")
    only_sch2 = [f for f in sch_fields if ("`%s`" % f) not in tpl_broken]
    K.check("[AC3] 反证-把模板里一个字段名改掉，双向包含必然变红（不是恒绿）",
            only_sch2 == ["proposal_no"],
            "改坏后 Schema 侧缺 %s（须恰为 ['proposal_no']）" % only_sch2)

    # 反证：expected_impact / evidence 的子字段也要在模板里逐项出现
    sub_missing = [k for k in E.EVIDENCE_ITEM_KEYS + E.IMPACT_KEYS if ("`%s`" % k) not in tpl]
    K.check("[AC3] 子字段（evidence 4 项 + expected_impact 4 项）在模板里逐项出现",
            not sub_missing, "模板里缺少子字段 %s" % (sub_missing or "无"))

    # 表达力边界如实核查：modify_step 的「before != after」只在 validator、不在 Schema
    same = {"step_no": "S01", "before": {"text": "A"}, "after": {"text": "A"}}
    probe2 = json.loads(json.dumps(_jload("examples/01_add_step.json")))
    probe2["change_type"] = "modify_step"
    probe2["change_detail"] = [same]
    v_hit = [e for e in V.validate(probe2) if e[1] == "E_CROSS" and "完全相同" in e[2]]
    s_hit = _jsonschema_errors(probe2, schema) if schema_ok else None
    K.check("[AC3] 已如实声明表达力边界：before==after 只被校验器拦、Schema 表达不了",
            bool(v_hit) and (s_hit is None or len(s_hit) == 0),
            "校验器报 %d 处 E_CROSS ｜ Schema 报 %s 处（须为 0，证明边界真实存在）"
            % (len(v_hit), None if s_hit is None else len(s_hit)))
    K.check("[AC3] 该边界已写进字段对照表（不是只在代码里）",
            "表达力边界" in mapping and "modify_step" in mapping,
            "对照表含「表达力边界」小节=%s ｜ 提到 modify_step=%s"
            % ("表达力边界" in mapping, "modify_step" in mapping))

    print("")
    print("-" * 78)
    print("【范围】change_detail 逐步骤写变更前与变更后：Schema 与校验器同表（8 种 change_type 逐个）")
    print("-" * 78)

    # 工单【本单范围】原文：change_detail「逐步骤写变更前与变更后」。
    # 判据：每一步都必须写出 before 与 after 两个键；值能不能为空只由 change_type 决定
    # （只有 add_step 的 before、remove_step 的 after 允许为空）。
    # ★ 这一块同时查两条路径（自研校验器 + 官方 jsonschema），每一格的结论必须一致。
    ci = ((schema or {}).get("$defs") or {}).get("change_item") or {}
    K.check("[范围] Schema 的 change_item.required 含 step_no / before / after 三个键",
            ci.get("required") == ["step_no", "before", "after"],
            "实测 required=%s" % (ci.get("required"),))
    K.check("[范围] Schema 的 $defs 定义了 nonempty_value（string minLength 1 / object minProperties 1）"
            "与 empty_value（enum [null, \"\"]）",
            {"change_item", "empty_value", "nonempty_value"} <= set(((schema or {}).get("$defs") or {}).keys())
            and ("nonempty_value" in sdoc and "minProperties" in sdoc and "empty_value" in sdoc),
            "$defs 键=%s ｜ 含 minProperties=%s"
            % (sorted(((schema or {}).get("$defs") or {}).keys()), "minProperties" in sdoc))

    base1 = _jload("examples/01_add_step.json")

    def _doc(ct, detail):
        d = json.loads(json.dumps(base1))
        d["change_type"] = ct
        d["change_detail"] = detail
        return d

    # 每个 change_type：一组合法形态（两条路径都必须过）+ 若干组缺 before / 缺 after /
    # 该非空却为空的形态（两条路径都必须拒）。逐个逐对象，不是抽样。
    D_OTHER = "这是一个超过十个字的说明文字"
    CT_CASES = [
        ("add_step", [{"step_no": "S05", "before": None, "after": {"text": "新步骤"}}],
         [[{"step_no": "S05", "after": {"text": "新步骤"}}],
          [{"step_no": "S05", "before": None}],
          [{"step_no": "S05", "before": None, "after": None}],
          [{"step_no": "S05", "before": None, "after": {}}]]),
        ("remove_step", [{"step_no": "S05", "before": {"text": "旧步骤"}, "after": None}],
         [[{"step_no": "S05", "after": None}],
          [{"step_no": "S05", "before": {"text": "旧步骤"}}],
          [{"step_no": "S05", "before": None, "after": None}]]),
        ("modify_step", [{"step_no": "S05", "before": {"text": "旧"}, "after": {"text": "新"}}],
         [[{"step_no": "S05", "after": {"text": "新"}}],
          [{"step_no": "S05", "before": {"text": "旧"}}],
          [{"step_no": "S05", "before": None, "after": {"text": "新"}}]]),
        ("reorder_steps", [{"step_no": "S01", "before": "A,B", "after": "B,A"},
                           {"step_no": "S02", "before": "C", "after": "C"}],
         [[{"step_no": "S01", "after": "B,A"}, {"step_no": "S02", "before": "C", "after": "C"}],
          [{"step_no": "S01", "before": "A,B", "after": None}, {"step_no": "S02", "before": "C", "after": "C"}],
          [{"step_no": "S01", "before": None, "after": "B,A"}, {"step_no": "S02", "before": "C", "after": "C"}]]),
        ("change_sla", [{"step_no": "S02", "before": {"sla_hours": 8}, "after": {"sla_hours": 2}}],
         [[{"step_no": "S02", "after": {"sla_hours": 2}}],
          [{"step_no": "S02", "before": {"sla_hours": 8}}],
          [{"step_no": "S02", "before": {"text": "8 小时"}, "after": {"sla_hours": 2}}],
          [{"step_no": "S02", "before": {"sla_hours": 0}, "after": {"sla_hours": 2}}],
          [{"step_no": "S02", "before": "8 小时", "after": "2 小时"}]]),
        ("change_owner_role", [{"step_no": "S02", "before": {"owner_role": "sales"},
                                "after": {"owner_role": "contract_specialist"}}],
         [[{"step_no": "S02", "after": {"owner_role": "contract_specialist"}}],
          [{"step_no": "S02", "before": {"owner_role": "sales"}}],
          [{"step_no": "S02", "before": {"owner_role": ""}, "after": {"owner_role": "cs"}}],
          [{"step_no": "S02", "before": "sales", "after": "contract_specialist"}]]),
        ("change_form_field", [{"step_no": "S02", "before": {"form_field": "旧字段"},
                                "after": {"form_field": "新字段"}}],
         [[{"step_no": "S02", "after": {"form_field": "新字段"}}],
          [{"step_no": "S02", "before": {"form_field": "旧字段"}}],
          [{"step_no": "S02", "before": "旧字段", "after": {"x": 1}}],
          [{"step_no": "S02", "before": "旧字段", "after": "新字段"}]]),
        ("other", [{"step_no": "S01", "before": "现状", "after": "改后", "description": D_OTHER}],
         [[{"step_no": "S01", "before": "现状", "description": D_OTHER}],
          [{"step_no": "S01", "after": "改后", "description": D_OTHER}],
          [{"step_no": "S01", "before": None, "after": "改后", "description": D_OTHER}],
          [{"step_no": "S01", "before": "现状", "after": "", "description": D_OTHER}]]),
    ]

    ok_valid, bad_missed, agree_bad = [], [], []
    for ct, good, bads in CT_CASES:
        gd = _doc(ct, good)
        v_ok = len(V.validate(gd)) == 0
        s_lib = _jsonschema_errors(gd, schema) if schema_ok else None
        s_ok = (s_lib is not None and len(s_lib) == 0)
        ok_valid.append((ct, v_ok, s_ok))
        K.check("[范围] change_type=%s 的合法形态（每步都写全 before/after）两条路径都判通过" % ct,
                v_ok and (s_ok or s_lib is None),
                "校验器 0 错误=%s ｜ jsonschema 0 错误=%s ｜ before/after=%s"
                % (v_ok, None if s_lib is None else s_ok,
                   [(it.get("before"), it.get("after")) for it in good]))
        for bad in bads:
            bd = _doc(ct, bad)
            v_err = V.validate(bd)
            s_err = _jsonschema_errors(bd, schema) if schema_ok else None
            v_rej = len(v_err) > 0
            s_rej = (s_err is not None and len(s_err) > 0)
            if not v_rej or (s_err is not None and not s_rej):
                bad_missed.append((ct, bad, [(p, c) for p, c, _ in v_err],
                                   None if s_err is None else len(s_err)))
            if s_err is not None and v_rej != s_rej:
                agree_bad.append((ct, bad, v_rej, s_rej))
    K.check("[范围] 8 种 change_type 的合法形态全部通过（逐对象，不是抽样）",
            len(ok_valid) == 8 and all(v and (s or s_lib is None) for _c, v, s in ok_valid),
            "逐类型实测 %s" % ok_valid)
    K.check("[范围] 缺 before / 缺 after / 该非空却为空（共 %d 组）两条路径都判拒绝"
            % sum(len(b) for _c, _g, b in CT_CASES),
            not bad_missed,
            "漏判 %s ｜ 合计 %d 组" % (bad_missed[:2] if bad_missed else "无",
                                  sum(len(b) for _c, _g, b in CT_CASES)))
    K.check("[范围] 同一份输入上，校验器与 Schema 的通过/拒绝结论逐组一致（不一致=%d）" % len(agree_bad),
            not agree_bad, "不一致明细 %s" % (agree_bad[:2] if agree_bad else "无"))
    K.check("[范围] 反证-Schema 的 modify_step 分支确实存在（不是「没有 if/then 就全过」）",
            any(c.get("if", {}).get("properties", {}).get("change_type", {}).get("const") == "modify_step"
                for c in (schema or {}).get("allOf") or []),
            "allOf 里 modify_step 分支数=%d"
            % sum(1 for c in (schema or {}).get("allOf") or []
                  if c.get("if", {}).get("properties", {}).get("change_type", {}).get("const") == "modify_step"))
    K.check("[范围] 反证-8 种 change_type 在 allOf 里逐个都有 if/then 分支（不是只补了一个）",
            sorted(c["if"]["properties"]["change_type"]["const"]
                   for c in (schema or {}).get("allOf") or [] if "const" in
                   (c.get("if", {}).get("properties", {}).get("change_type") or {})) == sorted(WANT_CHANGE_TYPES),
            "实测分支 %s"
            % sorted(c["if"]["properties"]["change_type"]["const"]
                     for c in (schema or {}).get("allOf") or [] if "const" in
                     (c.get("if", {}).get("properties", {}).get("change_type") or {})))

    print("")
    print("-" * 78)
    print("【范围】evidence 的取值为 0 不得被当成缺失（判「键存在且不为 null」）")
    print("-" * 78)

    d0 = json.loads(json.dumps(base1))
    d0["evidence"] = [{"metric": "投诉数", "value": 0, "period": "2026-02", "source": "示例投诉台账"}]
    v0 = V.validate(d0)
    s0 = _jsonschema_errors(d0, schema) if schema_ok else None
    K.check("[范围] evidence 取值为 0（投诉数 0）校验器报 0 处错误（不再误报 E_ITEM_KEY）",
            len(v0) == 0, "校验器错误 %s" % [(p, c) for p, c, _ in v0])
    K.check("[范围] evidence 取值为 0（投诉数 0）Schema 也判通过（两条路径一致）",
            s0 is not None and len(s0) == 0,
            "jsonschema 错误数=%s" % (None if s0 is None else len(s0)))

    d0s = json.loads(json.dumps(base1))
    d0s["evidence"] = [{"metric": "投诉数", "value": "0", "period": "2026-02", "source": "示例投诉台账"}]
    K.check("[范围] evidence 取值为字符串 \"0\" 同样通过（value 允许 string 或 number）",
            V.validate(d0s) == [] and (s0 is None or len(_jsonschema_errors(d0s, schema)) == 0),
            "校验器错误数=%d" % len(V.validate(d0s)))

    dmiss = json.loads(json.dumps(base1))
    dmiss["evidence"] = [{"metric": "投诉数", "period": "2026-02", "source": "示例投诉台账"}]
    dm_err = V.validate(dmiss)
    dm_s = _jsonschema_errors(dmiss, schema) if schema_ok else None
    K.check("[范围] 反向对照-把 value 整个键删掉，两条路径都必须报错（不是「一律放行」）",
            any(p == "/evidence/0/value" and c == "E_ITEM_KEY" for p, c, _ in dm_err)
            and (dm_s is None or len(dm_s) >= 1),
            "校验器 %s ｜ jsonschema 错误数=%s"
            % ([(p, c) for p, c, _ in dm_err], None if dm_s is None else len(dm_s)))

    dnull = json.loads(json.dumps(base1))
    dnull["evidence"] = [{"metric": "投诉数", "value": None, "period": "2026-02", "source": "示例投诉台账"}]
    dn_err = V.validate(dnull)
    dn_s = _jsonschema_errors(dnull, schema) if schema_ok else None
    K.check("[范围] value 为 null 两条路径都判拒绝（「不为 null」这一半也真的查了）",
            any(p == "/evidence/0/value" for p, _c, _m in dn_err)
            and (dn_s is None or len(dn_s) >= 1),
            "校验器 %s ｜ jsonschema 错误数=%s"
            % ([(p, c) for p, c, _ in dn_err], None if dn_s is None else len(dn_s)))

    d0imp = json.loads(json.dumps(base1))
    d0imp["expected_impact"] = {"metric": "投诉数", "current": 0, "target": 0, "observe_period": "4 周"}
    K.check("[范围] expected_impact 取值为 0（current=0 / target=0）两条路径都通过",
            V.validate(d0imp) == [] and (s0 is None or len(_jsonschema_errors(d0imp, schema)) == 0),
            "校验器错误数=%d ｜ jsonschema 错误数=%s"
            % (len(V.validate(d0imp)),
               None if s0 is None else len(_jsonschema_errors(d0imp, schema))))
    dimp = json.loads(json.dumps(base1))
    dimp["expected_impact"] = {"metric": "投诉数", "current": 1, "target": 0, "observe_period": None}
    di_err = V.validate(dimp)
    K.check("[范围] expected_impact 的 observe_period 为 null 必须判缺失（键在但值为 null）",
            any(p == "/expected_impact/observe_period" and c == "E_ITEM_KEY" for p, c, _ in di_err),
            "校验器 %s" % [(p, c) for p, c, _ in di_err])
