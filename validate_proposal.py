#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_proposal.py —— 逐字段校验一份 SOP 改进提案 JSON。

用法：
    python validate_proposal.py examples/01_add_step.json
    python validate_proposal.py examples/invalid/*.json --json      # 机器可读输出
    python validate_proposal.py examples/            # 目录：逐个文件校验

退出码：0 全部通过；1 有字段错误；2 用法/IO 错误。
输出：每个字段错误一行 `[FAIL] <JSON 指针> <错误码> <说明>`；通过则 `[PASS] <文件> 14 个字段全部通过`。
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pkg"))
sys.path.insert(0, HERE)

try:
    import validator as V
    import engine as E
except Exception as e:  # 包不完整时必须报出来，不能静默通过
    print("[FATAL] 无法载入 pkg/validator.py 或 pkg/engine.py：%s: %s" % (type(e).__name__, e))
    sys.exit(2)


def check_one(path):
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except FileNotFoundError:
        return 2, [("<io>", "E_IO", "文件不存在：%s" % path)]
    except json.JSONDecodeError as e:
        return 2, [("<json>", "E_JSON", "JSON 解析失败（第 %d 行第 %d 列）：%s"
                    % (e.lineno, e.colno, e.msg))]
    errs = V.validate(doc)
    return (0 if not errs else 1), errs


def main(argv=None):
    ap = argparse.ArgumentParser(description="逐字段校验 SOP 改进提案 JSON")
    ap.add_argument("paths", nargs="+", help="JSON 文件或目录")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--quiet", action="store_true", help="只输出汇总行")
    a = ap.parse_args(argv)

    files = []
    for p in a.paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.json")))
        else:
            files.append(p)
    if not files:
        print("[FATAL] 没有找到任何 .json 文件（参数：%s）" % " ".join(a.paths))
        return 2

    worst, report = 0, {}
    for f in files:
        rc, errs = check_one(f)
        worst = max(worst, rc)
        report[f] = {"rc": rc, "errors": [{"pointer": p, "code": c, "message": m} for p, c, m in errs]}
        if a.json:
            continue
        if rc == 0:
            if not a.quiet:
                print("[PASS] %s  %d 个字段全部通过" % (f, len(E.FIELDS)))
        elif rc == 2:
            for _, c, m in errs:
                print("[FAIL] %s  %s  %s" % (f, c, m))
        else:
            if not a.quiet:
                print("[FAIL] %s  %d 处字段错误" % (f, len(errs)))
            for p, c, m in errs:
                print("[FAIL] %s  %s  %s  %s" % (f, p, c, m))

    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))

    nfail = sum(1 for v in report.values() if v["rc"] == 1)
    nio = sum(1 for v in report.values() if v["rc"] == 2)
    print("[SUMMARY] 文件 %d ｜ 通过 %d ｜ 字段错误 %d ｜ 读取失败 %d"
          % (len(files), len(files) - nfail - nio, nfail, nio))
    return worst


if __name__ == "__main__":
    sys.exit(main())
