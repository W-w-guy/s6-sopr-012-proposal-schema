# -*- coding: utf-8 -*-
"""一条命令跑完整条管线（买家视角）：
gen → verify → pytest → mutate → inject → build_matrix → build_docs → make_zip
→ 解压到全新空目录 → 校验和 → 再跑一遍 gen 与校验和。任何一步非零即失败。
"""
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pack as PK  # noqa: E402

ZIP = os.path.join(os.path.dirname(ROOT), os.path.basename(ROOT) + ".zip")
STEPS = [["tools/gen.py"], ["tools/verify.py"], ["-m", "pytest", "tests", "-q"],
         ["tools/mutate.py"], ["tools/inject.py"], ["tools/build_matrix.py"],
         ["tools/build_docs.py"], ["tools/make_zip.py"]]


def py(root, args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable] + args, cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in (r.stdout or "").strip().splitlines() if l.strip()][-1:]
    return r.returncode, (tail[0] if tail else ""), (r.stdout or "") + (r.stderr or "")


def main():
    bad = []
    for st in STEPS:
        rc, tail, full = py(ROOT, st)
        print("[%s] %-24s %s" % (" OK " if rc == 0 else "FAIL", " ".join(st), tail[:120]))
        if rc != 0:
            bad.append(" ".join(st))
            print(full[-1200:])
    if bad:
        print("SELFCHECK FAIL（%d 步失败）：%s" % (len(bad), bad))
        return 1

    tmp = tempfile.mkdtemp(prefix="fresh_")
    with zipfile.ZipFile(ZIP) as z:
        z.extractall(tmp)
    n, badsum = PK.verify_sums(tmp)
    print("[%s] 解压到全新空目录后校验和 %d 条，不一致 %d 条"
          % (" OK " if not badsum else "FAIL", n, len(badsum)))
    rc = 0 if not badsum else 1
    rc2, tail2, _ = py(tmp, ["tools/gen.py"])
    n2, bad2 = PK.verify_sums(tmp)
    print("[%s] 全新目录重跑 gen 后校验和 %d 条，不一致 %d 条（%s）"
          % (" OK " if rc2 == 0 and not bad2 else "FAIL", n2, len(bad2), ",".join(bad2) or "无"))
    return rc or rc2 or (1 if bad2 else 0)


if __name__ == "__main__":
    sys.exit(main())
