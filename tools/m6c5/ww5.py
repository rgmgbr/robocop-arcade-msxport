"""ww5.py DIR TAG T_CLEAR T_FG: the write watch's FOREIGN lines (c2.tcl's verdicts) split into the fight (before the
clear's time), the clear (to fg_next) and after; each fight FOREIGN line with its poll's time, PC and bank; the k log's
explosion slots and x_b6_wo count."""
import sys, collections
from pathlib import Path
d, tag, tcl, tfg = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
tm = {}
for ln in (d / f"{tag}_f.txt").read_text().splitlines():
    t = ln.split(); tm[int(t[0])] = float(t[1])
cnt = collections.Counter(); fl = []
for ln in (d / f"{tag}_ww.txt").read_text().splitlines():
    head = ln.split(" | ")[0].split()
    k, nm = int(head[0]), head[1]
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m6c2c"))
    from an2 import kv
    o, n = kv(ln.split(" | ")[1].split()), kv(ln.split(" | ")[2].split())
    if nm == "c2body":
        fo = 1 not in (o["lk"][0], n["lk"][0]) and o["lf"][1] == n["lf"][1]
    elif nm == "page3":
        fo = (o["sus"][0] == 1 and n["sus"][0] == 1 and not ({0, 2} & {o["lk"][0], n["lk"][0]})
              and o["lf"][0] == n["lf"][0] and o["lf"][2] == n["lf"][2])
    else:
        fo = o["ex"][0] == 0 and n["ex"][0] == 0 and o["d0"] == n["d0"] and o["d1"] == n["d1"]
    why = "FOREIGN" if fo else "ok"
    t = tm.get(k, 0.0)
    seg = "fight" if t < tcl else ("clear" if t < tfg else "after")
    cnt[(seg, nm, why)] += 1
    if why == "FOREIGN" and seg in ("fight", "clear"):
        fl.append((k, t, nm, " ".join(head[3:]), ln.split(" | ")[1][:60], ln.split(" | ")[2][:60]))
print(" ".join(f"{a}/{b}/{c}={v}" for (a, b, c), v in sorted(cnt.items())))
for f in fl[:12]:
    print("FOREIGN", f)
# the k log: VN_WO, the slots, x_b6_wo
wo = vw = None; ex0 = collections.Counter(); first = {}
for ln in (d / f"{tag}_k.txt").read_text().splitlines():
    t = ln.split()
    if "vw" not in t: continue
    kv = {t[i]: t[i + 1] for i in range(len(t) - 1) if t[i] in ("vw", "s0", "s1", "wo", "rl", "rd", "map", "fm", "ph")}
    s0 = kv["s0"]
    if s0[:4] == "010e": ex0[s0[2:4]] += 1
    for key in ("vw", "wo"):
        first.setdefault((key, kv[key]), t[0])
    wo, vw = kv["wo"], kv["vw"]
    if kv["ph"] == "3" and "clear" not in first: first["clear"] = (t[0], s0, kv["s1"])
print("vw values first seen:", {k[1]: v for k, v in first.items() if isinstance(k, tuple) and k[0] == "vw"})
print("x_b6_wo count at the end:", wo, "; polls with an explosion in slot 0:", sum(ex0.values()), "; at the clear:", first.get("clear"))
