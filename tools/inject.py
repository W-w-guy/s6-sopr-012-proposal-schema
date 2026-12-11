# -*- coding: utf-8 -*-
"""注入测试：往**交付物**里注入缺陷，每处都必须让 verify 变红。

与 tools/mutate.py 的分工（板上 #2597 / #2809 两条教训）：
  · mutate 改**口径**（pkg/*.py），改完必须重跑 gen 让产物跟上；
  · inject 改**已生成的交付物**（schema / 模板 / 示例 / 脚本），所以**绝不能先 gen**
    —— 否则注入被重新生成覆盖，会成片 MISSED（#2809 的 I06~I08 就是这样漏的）。

★ 含两类「让检查器本身失明」的注入（正向断言抓不到，只有冗余路径能抓）。
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

IGNORE = shutil.ignore_patterns("__pycache__", "*.zip", "report", ".pytest_cache", ".git")

# (编号, 说明, 相对路径, 方式, 参数)
#   d=删除  z=截断到 N 字节  r=文本替换（"旧|||新"，旧必须是文件里的完整片段）
INJECTIONS = [
    ("I01", "proposal.schema.json", "", "__DEL__"),
    ("I02", "template_proposal.md", "", "__DEL__"),
    ("I03", "docs/field_mapping.md", "", "__DEL__"),
    ("I04", "examples/02_change_sla.json", "", "__DEL__"),
    ("I05", "examples/invalid/03_bad_pattern.json", "", "__DEL__"),
    ("I06", "template_proposal.md", "", "__TRUNC__:200"),
    ("I07", "proposal.schema.json",
     '"change_form_field",\n        "other"', '"other"'),
    ("I08", "template_proposal.md",
     "`proposal_no` — 提案编号", "`proposal_num` — 提案编号"),
    ("I09", "examples/invalid/04_title_too_short.json",
     '"title": "太短了"', '"title": "这是一个长度完全合法的标题文本"'),
    ("I10", "pkg/validator.py",
     "E.TITLE_MIN <= len(ti) <= E.TITLE_MAX", "E.TITLE_MIN <= len(ti)"),
    ("I11", "validate_proposal.py",
     "    worst, report = 0, {}", "    return 0  # 注入：CLI 恒成功"),
    ("I12", "pkg/checks.py",
     "    v = jsonschema.Draft202012Validator(schema)\n    return sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))",
     "    return []  # 注入：第二条路径恒报通过"),
]


def _sha(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = \
                hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _run(root):
    """跑 verify。★ 不跑 gen：注入改的就是 gen 的产物，先 gen 会把注入覆盖掉。"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    fails = [l for l in lines if l.startswith("[FAIL]")]
    return r.returncode, fails, (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sha(root)
    tmp = tempfile.mkdtemp(prefix="inj_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=IGNORE)
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1

    caught = missed = invalid = 0
    for iid, rel, old, new in INJECTIONS:
        d = tempfile.mkdtemp(prefix="inj1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=IGNORE)
        fp = os.path.join(cand, rel.replace("/", os.sep))
        changed = False
        if old == "" and new == "__DEL__":
            if os.path.exists(fp):
                os.remove(fp)
                changed = True
        elif old == "" and new.startswith("__TRUNC__:"):
            n = int(new.split(":")[1])
            if os.path.exists(fp):
                raw = open(fp, "rb").read()[:n]
                open(fp, "wb").write(raw)
                changed = len(raw) == n
        elif os.path.exists(fp):
            src = open(fp, encoding="utf-8").read()
            if old in src:
                open(fp, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
                changed = open(fp, encoding="utf-8").read() != src
        if not changed:
            print("[INVALID] %s 注入没生效：%s" % (iid, rel))
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s %s -> 测试正确地变红了：%s" % (iid, rel, fails2[0][:110]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s %s 非零退出但无用例级 FAIL：%s" % (iid, rel, tail2))
            missed += 1
        else:
            print("[MISSED] %s %s 注入后仍然全绿：%s" % (iid, rel, tail2))
            missed += 1

    after = _sha(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验（注入全程不得改动交付树）差异=%d %s"
          % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("INJECT SUMMARY  抓到 %d/%d，未抓 %d，失效 %d"
          % (caught, len(INJECTIONS), missed, invalid))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
