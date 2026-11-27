"""verd.py FULL...: checkframe's whole outputs (chk3.py's OUT.full): per file the dumps, the exact verdicts (the dump's
own verdict line ends in "): exact"), "NOT grade" anywhere, the dumps with the extra layer drawn and given way."""
import re, sys
for path in sys.argv[1:]:
    txt = open(path).read().split("\n=== ")
    n = ex = ng = xd = xg = xb = 0; bad = []
    for block in txt:
        block = block.removeprefix("=== ")
        if not block.strip():
            continue
        name, _, out = block.partition("\n")
        v = next((l for l in out.splitlines() if f"/{name}: " in l), "")
        n += 1; ok = v.rstrip().endswith("): exact"); ex += ok; ng += "NOT grade" in out
        m = re.findall(r"extra layer given way in (\d+) of (\d+) bands(, (\d+) pairs beyond)?", out)
        if m:
            xd += 1; xg += any(int(a) > 0 for a, *_ in m); xb += any(c for *_, c in m)
        if not ok:
            diff = [l.strip() for l in out.splitlines() if "differ" in l][:1]
            bad.append(f"{name} [{v[-90:]}] {diff[0][:120] if diff else ''}")
    print(f"{path.split('/')[-1]}: dumps {n}, exact {ex}, NOT grade {ng}; $08's extra layer drawn in {xd}, given way in {xg}, pairs beyond it in {xb}")
    for b in bad[:6]:
        print("   not exact:", b)
