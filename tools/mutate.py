# -*- coding: utf-8 -*-
"""变异测试：把**口径**改坏，先重跑 gen 让产物跟上，再断言 verify 必须变红。

为什么必须先 gen：schema / 模板 / 对照表 / 示例都从 engine 派生，
只改 engine 不重生成，验证读到的还是旧产物 —— 变异会「安静通过」（板上 #3244 教训）。

每条变异 = (编号, 相对路径, 原文整行, 改成, 是否重跑 gen)
★ 原文必须是文件里的**完整一行**（含行尾注释），否则锚点会命不中，
  且会被误记成「变异本身失效」而不是「断言没咬住」。
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = [
    ("M01", "pkg/validator.py",
     'def validate(doc):\n    errs = []',
     'def validate(doc):\n    return []  # 变异：恒放行\n    errs = []'),
    ("M02", "pkg/engine.py",
     '    ("other", "其他（需说明）", "before 与 after 都必须非空；必须给出 description，长度 >= 10 字"),',
     '    # 变异：删掉 other，只剩 7 个值'),
    ("M03", "pkg/engine.py",
     '           "criteria": ["仅涉及表述、表单提示或界面细节，不改变结论与责任归属",\n'
     '                        "不满足 P1、P2 的任一条件"],',
     '           "criteria": ["触及合规、数据安全或对外承诺（含合同条款）",\n'
     '                        "同一问题在连续 2 个复盘周期仍未闭合",\n'
     '                        "已造成客户可见的交付延误或金额差异"],'),
    ("M04", "pkg/engine.py",
     'TITLE_MIN, TITLE_MAX = 10, 60',
     'TITLE_MIN, TITLE_MAX = 0, 60'),
    ("M05", "pkg/engine.py",
     '           "sla_hours": 24, "need_linked_review": True},',
     '           "sla_hours": 24, "need_linked_review": False},'),
    ("M06", "pkg/engine.py",
     'TEXT_MIN = 10',
     'TEXT_MIN = 0'),
    ("M07", "pkg/validator.py",
     '            if ct == "add_step":\n'
     '                if b not in (None, ""):\n'
     '                    err(base + "/before", "E_CROSS", "add_step 的 before 必须为空")',
     '            if ct == "add_step":\n'
     '                pass  # 变异：不再检查 add_step 的 before 必须为空'),
    ("M08", "pkg/engine.py",
     '           "sla_hours": 168, "need_linked_review": False},',
     '           "sla_hours": 12, "need_linked_review": False},'),
    ("M09", "pkg/validator.py",
     '        if len(sites) < 1:\n'
     '            err("/affected_site_ids", "E_MINITEMS", "affected_site_ids 至少 1 项")',
     '        if False:\n'
     '            err("/affected_site_ids", "E_MINITEMS", "affected_site_ids 至少 1 项")'),
    ("M10", "pkg/schema.py",
     '    if name == "change_type":\n        return {"type": "string", "enum": E.CHANGE_TYPE_VALUES}',
     '    if name == "change_type":\n        return {"type": "string", "enum": E.CHANGE_TYPE_VALUES[:-1]}'),
    ("M11", "pkg/engine.py",
     '    ("linked_review_no", "关联复盘编号", "string|null", "REV-YYYY-NNN 或 null", r"^REV-\\d{4}-\\d{3}$"),',
     '    # 变异：删掉 linked_review_no 字段，只剩 13 个'),
    ("M12", "pkg/validator.py",
     '    if pr in ("P1", "P2") and doc.get("linked_review_no") in (None, ""):',
     '    if False and pr in ("P1", "P2") and doc.get("linked_review_no") in (None, ""):'),
    # ---- 本轮返工新增：change_detail 的 before/after 口径 + evidence 取值 0 ----
    ("M13", "pkg/schema.py",
     '    "modify_step": _nonempty_items(NONEMPTY, NONEMPTY),',
     '    # 变异：删掉 modify_step 的 then 分支（before/after 不再受约束）'),
    ("M14", "pkg/validator.py",
     '            elif ct in ("modify_step", "reorder_steps", "change_sla", "change_owner_role",\n'
     '                        "change_form_field", "other"):',
     '            elif ct in ("modify_step", "change_sla", "change_owner_role",\n'
     '                        "change_form_field"):'),
    ("M15", "pkg/validator.py",
     '                if not _present(it, k):',
     '                if not it.get(k):'),
    ("M16", "pkg/schema.py",
     '            "required": ["step_no", "before", "after"],',
     '            "required": ["step_no"],'),
]


def _sh(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = \
                hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _run(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if True:  # 全部变异都改口径代码，产物由 engine 派生，必须先重跑 gen
        subprocess.run([sys.executable, os.path.join("tools", "gen.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    fails = [l for l in lines if l.startswith("[FAIL]")]
    return r.returncode, fails, (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sh(root)
    tmp = tempfile.mkdtemp(prefix="mut_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=shutil.ignore_patterns(
        "__pycache__", "*.zip", "report", ".pytest_cache", ".git"))
    rc, fails, tail = _run(base)
    ok = rc == 0
    print("[%s] 原件必须全绿：%s" % ("OK" if ok else "FAIL", tail))
    if not ok:
        print("  失败示例 %s" % fails[:2])
        return 1

    caught = missed = invalid = 0
    for mid, rel, old, new in MUTATIONS:
        d = tempfile.mkdtemp(prefix="mut1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=shutil.ignore_patterns(
            "__pycache__", "*.zip", "report", ".pytest_cache", ".git"))
        fp = os.path.join(cand, rel.replace("/", os.sep))
        src = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
        if old not in src:
            print("[INVALID] %s 锚点没命中：%s" % (mid, rel))
            invalid += 1
            continue
        open(fp, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
        if open(fp, encoding="utf-8").read() == src:
            print("[INVALID] %s 写入后内容未变：%s" % (mid, rel))
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s -> 测试正确地变红了：%s" % (mid, fails2[0][:130]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s 非零退出但没有用例级 FAIL：%s" % (mid, tail2))
            missed += 1
        else:
            print("[MISSED] %s 改坏后仍然全绿：%s" % (mid, tail2))
            missed += 1

    after = _sh(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验（变异全程不得改动交付树）差异=%d %s"
          % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("MUTATION SUMMARY  CAUGHT %d / MISSED %d / INVALID %d（共 %d 条）"
          % (caught, missed, invalid, len(MUTATIONS)))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
