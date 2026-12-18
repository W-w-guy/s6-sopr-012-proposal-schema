# -*- coding: utf-8 -*-
"""生成 docs/VERIFICATION_MATRIX.md：AC → 断言编号 → 硬阈值 → 复核命令；按 AC 分组的注入清单。"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def main():
    r = subprocess.run([sys.executable, "tools/verify.py"], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    rows = []
    for i, ln in enumerate(out.splitlines(), 1):
        m = re.match(r"^\[(PASS|FAIL|SKIP)\] \[(AC\d|交付物|范围)\] (.+)$", ln)
        if not m:
            continue
        detail = re.sub(r"^\S+?\|.*$", "", "")
        rows.append((i, m.group(1), m.group(2), m.group(3)[:110]))

    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import inject as INJ   # noqa: E402

    L = ["# 验证矩阵（VERIFICATION MATRIX）", "",
         "本表由 `tools/build_matrix.py` 从**实跑输出**生成：断言行来自 `python tools/verify.py` 的 stdout，"
         "注入行来自 `tools/inject.py` 的 INJECTIONS 清单。不是手工誊写。", "",
         "## 一、逐条 AC 的断言与阈值", ""]
    cur = None
    for lineno, st, ac, name in rows:
        if ac != cur:
            L += ["", "### %s" % ac, "", "| 状态 | 断言 |", "|---|---|"]
            cur = ac
        L.append("| %s | %s |" % (st, name.replace("|", "/")))
    L += ["", "## 二、交付物存在性（工单【交付物】6 项）", "",
          "见上表 `[交付物]` 行：schema / 模板 / 脚本 / 对照表各带最小字节数阈值，"
          "示例与错误样例按**文件名逐个点名**（缺一即红），空壳（截断到 200 字节）也判红。", "",
          "## 三、按 AC 分组的缺陷注入清单（%d 处）" % len(INJ.INJECTIONS), "",
          "任一未被抓到即视为该组判据失效，与交付件缺陷同等严重。", "",
          "| 编号 | 注入内容 | 目标文件 |", "|---|---|---|"]
    for iid, rel, old, new in INJ.INJECTIONS:
        if old == "" and new == "__DEL__":
            what = "删除文件"
        elif old == "" and new.startswith("__TRUNC__:"):
            what = "截断到 %s 字节（空壳）" % new.split(":")[1]
        else:
            what = "把 `%s` 改成 `%s`" % (old.replace("\n", "⏎")[:34], new.replace("\n", "⏎")[:34])
        L.append("| %s | %s | `%s` |" % (iid, what, rel))
    L += ["", "## 四、口径变异清单（%d 处）" % len(__import__("mutate").MUTATIONS), "",
          "变异改的是**口径代码**（pkg/*.py），改完先重跑 `tools/gen.py` 让产物跟上再断言；"
          "注入改的是**已生成的交付物**，改完绝不能 regen（否则注入被覆盖）。两者分工不可互换。", "",
          "| 编号 | 目标文件 | 改法 |", "|---|---|---|"]
    for mid, rel, old, new in __import__("mutate").MUTATIONS:
        L.append("| %s | `%s` | `%s` → `%s` |" % (mid, rel,
                 old.replace("\n", "⏎")[:40], new.replace("\n", "⏎")[:40]))
    L += ["", "## 五、阈值与处置", "",
          "- 通过线：verify 100% PASS 且 0 SKIP；mutate CAUGHT 全部、MISSED 0、INVALID 0；"
          "inject 抓全部、未抓 0、注入失效 0；PII hits=0。",
          "- 任一 MISSED / INVALID：视为判据失效，先补断言或补定向输入，再重新全跑；不得只重跑一次就宣布通过。",
          "- 交付树只读：mutate 与 inject 全程比对交付树 sha256，差异必须为 0（防变异残留进包）。",
          "- 跨平台：Windows 与 Ubuntu 各自跑一遍，两侧 verify 日志随包在 `report/`。", ""]

    p = os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    print("WROTE docs/VERIFICATION_MATRIX.md %d bytes ｜ 断言行 %d 条 ｜ 注入 %d ｜ 变异 %d"
          % (os.path.getsize(p), len(rows), len(INJ.INJECTIONS), len(__import__("mutate").MUTATIONS)))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
