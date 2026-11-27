#!/usr/bin/env python3
"""ed25port.py LOG: map 7's $25 and $26 in the port against tools/ed25sim.py, tick by tick (F12b1, 2026-11-27).

LOG is a driver's log (SP/f12b1/boss/b1.tcl): a line "B n rx .. ry .. cx .. cy .. ed .. on .. e5 HEX" at each tick's start
(tk_go: the state the last tick left; HEX is $25's block, msx/ed25.asm E5O, 124 bytes), "EB n hl .. de .. a .. c .." at
each eb_fire (in tick n's logic, as "SFX n") made from FAR22 (c 5 a shell, 7 the lob) and "SFX n a XX" at each sfx call from FAR22. The model is
ed25sim's Boss and Missile with the port's places (msx/ed25.asm's tables: the arcade's at 80 % about the feet, the
user's rule for every ED-209), fed each tick with the port's RoboCop (his x and y as $25's tick saw them) and camera
(cam_x + 256, cam_y). The missiles end on the port's floor (y 480 on, msx/ed25.asm M26_FLOOR: their touch is F12b2's)
or at 256 ticks. Prints one verdict line a check; exits 1 when one fails.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ed25sim as S  # noqa: E402

S.GUN_AT = [(28, -59), (28, -62), (28, -64), (28, -64), (28, -59), (28, -62), (28, -64), (28, -64)]
S.MUZZLE = [(14, 4), (7, 18), (-5, 30)]
S.TUBES = [(-29, -11), (-37, -11), (-45, -11)]
S.LOB = (-32, -27)
FLOOR = 480


def w(b, o, signed=False):
    v = b[o] | b[o + 1] << 8
    return v - 65536 if signed and v >= 32768 else v


def load(path):
    ticks, eb, sfx = {}, [], []
    for ln in Path(path).read_text().splitlines():
        p = ln.split()
        if not p:
            continue
        if p[0] == "B":
            d = dict(zip(p[2::2], p[3::2]))
            ticks[int(p[1])] = (int(d["rx"]), int(d["ry"]), int(d["cx"]), int(d["cy"]), int(d["on"]),
                                bytes.fromhex(d["e5"]), int(d.get("trun", -1)), int(d.get("mq", -1)))
        elif p[0] == "EB":
            d = dict(zip(p[2::2], p[3::2]))
            eb.append((int(p[1]), int(d["hl"], 0), int(d["de"], 0), int(d["a"], 0), int(d["c"])))
        elif p[0] == "SFX":
            sfx.append((int(p[1]), int(p[3], 16)))
    return ticks, eb, sfx


def run(path, lag):
    """lag 0: $25's tick saw RoboCop where the next tick's line has him; 1: where its own line has him."""
    ticks, eb, sfx = load(path)
    ns = sorted(ticks)
    k0 = next(n for n in ns if ticks[n][4] == 2)        # the first line after the spawn's tick
    boss, ms = S.Boss(), []
    boss.in_view = lambda x, y: True              # (eb_fire's own gate decides: every call is compared)
    res = {"walk": [0, []], "gun": [0, []], "stomp": [0, []], "m26": [0, []], "energy": [0, []], "death": [0, []]}
    sfxset, kill_m, gone_m, nh = set(sfx), None, None, []
    shells, sounds = [], []
    n = k0
    while n in ticks and n + 1 in ticks:
        rx, ry, cx, cy, on = (ticks[n - lag] if lag else ticks[n])[:5]
        t = n - 1                                     # the tick whose logic the line n shows
        b, pb = ticks[n][5], ticks[n - 1][5] if n - 1 in ticks else ticks[n][5]
        hit = b[19] == 2 and pb[19] != 2              # (F12b5) the port's hits fed in: its flash's start (e5_fl 2)
        ev = boss.tick(rx, ry, (cx + 256, cy))
        alive = not boss.dying
        if hit:                                       # after its own tick (the port's order: e5_fight, then
            nh.append(4 if (t, 0x0B) in sfxset else 1)    # e5_hits): a punch ($0B) 4, a shot 1
            boss.hit(nh[-1])
            if boss.dying and kill_m is None:         # the kill: every enemy projectile gone, and the death
                kill_m, ms, alive = t, [], False      # script's first pair in the same tick
                ev += boss.death_tick()
        for kind, data in ev:
            if kind == "snd":
                sounds.append((t, data))
            elif kind in ("shell", "lob"):
                shells.append((t, kind, data))
            elif kind == "m26":
                ms.append(S.Missile(data[0], data[1], 1, t, rx, ry))
        for m in ms:
            if m.alive:
                for s in m.tick(rx, ry, 0):
                    sounds.append((t, s))
                if m.age >= S.LIFE26 or (m.y >> 16) >= FLOOR:
                    m.alive = False
        b = ticks[n][5]
        got = (w(b, 0), b[4], b[5], b[6])
        want = (boss.x, boss.f, boss.face, boss.act)
        res["walk"][0] += alive
        if alive and got != want:
            res["walk"][1].append((t, want, got))
        got = (b[12], b[13], b[14]) if boss.act else None
        want = (boss.gc, boss.gf, boss.sdir) if boss.act else None
        res["gun"][0] += alive
        if alive and got != want:
            res["gun"][1].append((t, want, got))
        res["stomp"][0] += alive
        if alive and (b[58], b[59]) != (boss.stop, boss.tube):
            res["stomp"][1].append((t, (boss.stop, boss.tube), (b[58], b[59])))
        live = [m for m in ms if m.alive]
        port = []
        for i in range(3):
            o = 64 + 20 * i
            if b[o]:
                port.append((w(b, o + 2, True), w(b, o + 5, True), b[o + 11]))
        model = [(m.x >> 16, m.y >> 16, m.dir) for m in live]
        if model or port:
            res["m26"][0] += 1
            if sorted(model) != sorted(port):
                res["m26"][1].append((t, model, port))
        res["energy"][0] += 1                         # (F12b5) the energy, then the death script's pair and ticks
        if b[15] != boss.hp:
            res["energy"][1].append((t, boss.hp, b[15]))
        if boss.dying:
            want, got = (255 if boss.gone else boss.act + 1, boss.dwait), (b[62], b[63])
            res["death"][0] += 1
            if want != got:
                res["death"][1].append((t, want, got))
            if boss.gone and gone_m is None:
                gone_m = t
        n += 1
    t_end = n - 1
    fired = [(t, "shell" if c == 5 else "lob", (hl, de, a)) for t, hl, de, a, c in eb if t < t_end]
    out = []
    for k, (cnt, bad) in res.items():
        out.append((not bad, f"{k}: {cnt - len(bad)} of {cnt} ticks exact" + (f"; first miss {bad[0]}" if bad else "")))
    sh_ok = sorted(fired) == sorted(shells)
    out.append((sh_ok, f"eb_fire calls (shells and lobs, before its view gate): model {len(shells)} ({sum(k == 'lob' for _, k, _ in shells)} lobs), port "
                f"{len(fired)}" + ("" if sh_ok else f"; model {sorted(shells)[:3]} port {sorted(fired)[:3]}")))
    for code in (0x20, 0x21):               # ($28 and $14 are eb_fire's, after its view gate: not in the log)
        a = [t for t, c in sfx if c == code and t < t_end]
        m = [t for t, c in sounds if c == code]
        out.append((a == m, f"sound ${code:02X}: model {len(m)}, port {len(a)}" + ("" if a == m else f"; model {m[:5]} port {a[:5]}")))
    pk = [n for n in ns if n > k0 and ticks[n][5][15] == 0]   # (F12b5) the port's kill, gone, e5_on 3 and tune 9
    kp = pk[0] - 1 if pk else None
    gp = next((n - 1 for n in ns if n > k0 and ticks[n][5][62] == 255), None)
    o3 = next((n - 1 for n in ns if ticks[n][4] == 3), None)
    tq = next((n - 1 for n in ns if n > k0 and ticks[n][7] == 9), None)
    clk = kp is not None and all(ticks[n][6] == (0 if n - 1 >= kp else 1) for n in ns if n > k0)
    out.append((kp == kill_m, f"the kill (the hits fed in: {len(nh)}, costing {sum(nh)}): model tick {kill_m}, port {kp}"))
    out.append((gp == gone_m and o3 == tq == (gone_m or 0) + 1, f"gone: model {gone_m}, port {gp}; e5_on 3 at {o3}, "
                f"tune 9 asked at {tq} (gone + 1)"))
    out.append((clk, f"t_run: 1 from the spawn to the kill, 0 from the kill to the line {ns[-1]}: {'yes' if clk else 'no'}"))
    return k0, t_end, out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    best = None
    for lag in (0, 1):
        k0, t_end, out = run(argv[1], lag)
        nbad = sum(not ok for ok, _ in out)
        if best is None or nbad < best[0]:
            best = (nbad, lag, k0, t_end, out)
    nbad, lag, k0, t_end, out = best
    print(f"ed25port: ticks {k0 - 1}-{t_end} (spawn's tick {k0 - 1}), RoboCop as $25 saw him: lag {lag}")
    for ok, text in out:
        print(("PASS " if ok else "FAIL ") + text)
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
