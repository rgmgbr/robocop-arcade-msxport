"""chk3.py DUMPDIR LABELS CONV OUT [PREFIX]: tools/checkframe.py on every dump of DUMPDIR whose name starts with PREFIX
(6 at a time); the whole output into OUT.full, each verdict line into OUT; prints the counts (exact = the verdict line
ends in "): exact"; "NOT grade" anywhere in a dump's output counts)."""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repository holding this script
d, lab, conv, out = sys.argv[1:5]; pre = sys.argv[5] if len(sys.argv) > 5 else ""
names = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".vram") and f.startswith(pre) and " " not in f)
py = os.path.expanduser("~/.venvs/msxports/bin/python3")
def one(n):
    r = subprocess.run([py, "tools/checkframe.py", os.path.join(d, n), lab, "auto", conv], capture_output=True, text=True,
                       cwd=REPO)
    return n, r.stdout + r.stderr
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(one, names))
ex_n = ng = 0; bad = []; xg = 0
with open(out + ".full", "w") as f, open(out, "w") as g:
    for n, t in res:
        f.write(f"=== {n}\n{t}\n")
        first = t.splitlines()[0] if t.strip() else "?"
        g.write(first + "\n")
        ok = first.rstrip().endswith("): exact")
        ex_n += ok; ng += "NOT grade" in t
        xg += "extra layer given way in" in t and "given way in 0 of" not in t
        if not ok: bad.append(n)
print(f"{pre or d}: dumps {len(res)}, exact {ex_n}, NOT grade {ng}, extra layer given way in {xg}; not exact: {bad[:12]}")
