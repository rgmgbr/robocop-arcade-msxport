"""Reader of tools/mamerefute.lua's trace.txt (the refuter's runs of map 2).

A trace line is the state after a logic tick. load(run) gives a list of Line objects; an object's
72 bytes, a projectile's 40, a shot's 16 and a solid's 22 are decoded by the offsets the truth
sheets name (build/archive/m2/arcade/*.md), nothing more: every number the checks print is read
from the machine's RAM as MAME ran it.
"""
import os
import re


def s16(v):
    return v - 0x10000 if v >= 0x8000 else v


def s32(v):
    return v - 0x100000000 if v >= 0x80000000 else v


def bcd(v):
    """A BCD long (the score) as a number."""
    return int("%x" % v)


class Obj:
    """An object of the table $FF8FC8 (72 bytes)."""

    def __init__(self, slot, b):
        self.slot, self.b = slot, b
        self.type, self.variant = b[0], b[1]
        self.x, self.y = s16(b[2] << 8 | b[3]), s16(b[6] << 8 | b[7])
        self.fx = s32(int.from_bytes(b[2:6], "big")) / 65536
        self.fy = s32(int.from_bytes(b[6:10], "big")) / 65536
        self.vx = s32(int.from_bytes(b[0x0A:0x0E], "big")) / 65536
        self.vy = s32(int.from_bytes(b[0x0E:0x12], "big")) / 65536
        self.frame, self.pal, self.face = b[0x12], b[0x13], b[0x14]
        self.dying, self.energy, self.act = b[0x16], b[0x17], b[0x18]
        self.tmr = b[0x1A] << 8 | b[0x1B]
        self.gun, self.b20, self.b23 = b[0x1E], b[0x20], b[0x23]
        self.age = b[0x24] << 8 | b[0x25]
        self.pair, self.hit, self.list, self.drawn = b[0x26], b[0x27], b[0x28], b[0x29]
        self.b2a, self.flash, self.air, self.wall = b[0x2A], b[0x2B], b[0x2C], b[0x2D]
        self.bounce = s32(int.from_bytes(b[0x32:0x36], "big")) / 65536
        self.pause = b[0x36]
        self.st = b[0x38]
        self.b46 = b[0x46]

    def __repr__(self):
        return "<%d:%02x.%d (%.2f,%.2f) f%d e%d a%02x h%02x age%d%s>" % (
            self.slot, self.type, self.variant, self.fx, self.fy, self.frame, self.energy,
            self.act, self.hit, self.age, " dying" if self.dying else "")


class Proj:
    """An enemy projectile of the table $FF983C (40 bytes)."""

    def __init__(self, slot, b):
        self.slot, self.b = slot, b
        self.type, self.state = b[0], b[1]
        self.x, self.y = s16(b[2] << 8 | b[3]), s16(b[6] << 8 | b[7])
        self.fx = s32(int.from_bytes(b[2:6], "big")) / 65536
        self.fy = s32(int.from_bytes(b[6:10], "big")) / 65536
        self.vx = s32(int.from_bytes(b[0x0A:0x0E], "big")) / 65536
        self.vy = s32(int.from_bytes(b[0x0E:0x12], "big")) / 65536
        self.dir, self.speed, self.age = b[0x16], b[0x17], b[0x1F]

    def __repr__(self):
        return "<p%d:%d (%.2f,%.2f) v(%.3f,%.3f)>" % (self.slot, self.type, self.fx, self.fy, self.vx, self.vy)


class Shot:
    """One of RoboCop's shots ($FFB286, 16 bytes)."""

    def __init__(self, slot, b):
        self.slot, self.b = slot, b
        self.flags = b[0]
        self.x, self.y = s16(b[2] << 8 | b[3]), s16(b[6] << 8 | b[7])
        self.fx = s32(int.from_bytes(b[2:6], "big")) / 65536
        self.fy = s32(int.from_bytes(b[6:10], "big")) / 65536

    def __repr__(self):
        return "<h%d %02x (%.2f,%.2f) %s>" % (self.slot, self.flags, self.fx, self.fy, self.b.hex())


class Solid:
    """A solid (crate, drum, pickup; $FFB3D6, 22 bytes)."""

    def __init__(self, slot, b):
        self.slot, self.b = slot, b
        self.flags, self.type = b[0], b[1]
        self.x, self.y = s16(b[2] << 8 | b[3]), s16(b[6] << 8 | b[7])
        self.next, self.flash = b[0x0A], b[0x0B]
        self.timer = b[0x12] << 8 | b[0x13]      # a pickup's countdown ($0140, then $80C0 blinking)

    def __repr__(self):
        return "<c%d f%02x t%02x (%d,%d) n%02x tm%04x>" % (self.slot, self.flags, self.type, self.x, self.y, self.next, self.timer)


def _table(text, cls):
    out = {}
    for item in text.split():
        k, h = item.split(":")
        out[int(k)] = cls(int(k), bytes.fromhex(h))
    return out


class Line:
    def __init__(self, text):
        parts = [p.strip() for p in text.rstrip("\n").split(" | ")]
        head = parts[0].split()
        kv = dict(zip(head[0::2], head[1::2]))
        self.tick, self.frame, self.passno, self.lag = int(kv["T"]), int(kv["f"]), int(kv["p"]), int(kv["lg"])
        self.a, self.b, self.q, self.r = int(kv["a"]), int(kv["b"]), int(kv["q"]), kv["r"]
        self.keys = kv["k"]
        j = head[head.index("j") + 1:]
        self.joy, self.joy_new = int(j[0], 16), int(j[1], 16)
        self.objs, self.projs, self.shots, self.solids = {}, {}, {}, {}
        self.sounds, self.events, self.notes = [], [], []
        for p in parts[1:]:
            tag, _, body = p.partition(" ")
            if tag == "G":
                g = body.split()
                i = g.index
                self.cam_x, self.cam_y = int(g[i("cam") + 1]), int(g[i("cam") + 2])
                self.lock, self.lock2 = int(g[i("lk") + 1], 16), int(g[i("lk") + 2], 16)
                self.score = bcd(int(g[i("pt") + 1], 16))
                ck = g[i("ck") + 1].split(".")
                self.clock, self.clock_frames, self.clock_flags = int(ck[0], 16), int(ck[1]), int(ck[2], 16)
                self.spawn_ptr = int(g[i("sp") + 1], 16)
                self.nobj, self.nproj = int(g[i("no") + 1]), int(g[i("np") + 1])
                self.ff800a, self.ff8008 = int(g[i("ia") + 1], 16), int(g[i("i8") + 1], 16)
                self.scroll_y = (int(g[i("sy") + 1]), int(g[i("sy") + 2]))
                self.shake, self.voice_count, self.pairs = int(g[i("sk") + 1]), int(g[i("vc") + 1]), int(g[i("pr") + 1])
                self.tune_step = int(g[i("tn") + 1])
                self.bar = tuple(int(v) for v in g[i("eb") + 1:i("eb") + 4])
            elif tag == "R":
                r = bytes.fromhex(body)
                self.R = r                      # $FFB234...
                self.dead, self.endst, self.flags = r[0], r[1], r[2]
                self.x, self.y = s16(r[4] << 8 | r[5]), s16(r[8] << 8 | r[9])
                self.fx = s32(int.from_bytes(r[4:8], "big")) / 65536
                self.fy = s32(int.from_bytes(r[8:12], "big")) / 65536
                self.state = r[12]
                self.energy, self.energy_max = r[14], r[15]
                self.dir, self.aim = r[16], r[17]
                self.weapon, self.ammo, self.nshots = r[19], r[20], r[21]
                self.green = r[0x28]            # $FFB25C
            elif tag == "B":
                b = bytes.fromhex(body)         # $FFB3C0...
                self.B = b
                self.hits, self.push, self.script = b[6], b[7], b[10]
                self.boss, self.boss_seq, self.fade, self.boss_point = b[12], b[13], b[14], b[17]
            elif tag == "V":
                v = bytes.fromhex(body)         # $FFB540...
                self.V = v
                self.grace = v[15]
            elif tag == "W":
                w = bytes.fromhex(body)         # $FFB750...
                self.W = w
                self.rider1, self.rider2 = int.from_bytes(w[8:12], "big"), int.from_bytes(w[12:16], "big")
                self.van_gun, self.van_man, self.van_anim, self.van_out = w[0x1C], w[0x1D], w[0x1E], w[0x1F]
            elif tag == "O":
                self.objs = _table(body, Obj)
            elif tag == "P":
                self.projs = _table(body, Proj)
            elif tag == "H":
                self.shots = _table(body, Shot)
            elif tag == "C":
                self.solids = _table(body, Solid)
            elif tag == "S":
                for it in body.split():
                    c, pc = it.split("@")
                    self.sounds.append((int(c, 16), int(pc, 16)))
            elif tag == "E":
                self.events = body.split()
            elif tag == "N":
                self.notes = body.split("; ")

    def find(self, typ, variant=None):
        return [o for o in self.objs.values() if o.type == typ and (variant is None or o.variant == variant)]


def load(run):
    path = os.path.join(run, "trace.txt") if os.path.isdir(run) else run
    lines, header = [], []
    with open(path) as f:
        for text in f:
            if text.startswith("T "):
                lines.append(Line(text))
            elif text.startswith("#"):
                header.append(text.rstrip("\n"))
    return lines, header


def sounds(run):
    """sound.txt: (frame, tick, cmd, pc)."""
    out = []
    with open(os.path.join(run, "sound.txt")) as f:
        for text in f:
            if text.startswith("#"):
                continue
            a = text.split()
            out.append((int(a[0]), int(a[1]), int(a[2], 16), int(a[3], 16)))
    return out


EVENT = re.compile(r"([+\-~])(\d+):([0-9a-f]{2})(?:\.(\d+))?(?:>([0-9a-f]{2}))?/([0-9a-f]+)(?:/rec([0-9a-f]+))?")


def events(lines):
    """(tick, kind, slot, type, variant, new type, pc, record address) of every object-table event."""
    out = []
    for ln in lines:
        for e in ln.events:
            m = EVENT.match(e)
            if not m:
                continue
            kind, slot, typ, var, new, pc, rec = m.groups()
            out.append((ln.tick, kind, int(slot), int(typ, 16), int(var) if var else None,
                        int(new, 16) if new else None, int(pc, 16), int(rec, 16) if rec else None))
    return out


def lives(lines):
    """Every object's life: a list of dicts {slot, type, variant, first, last, states:[(tick, Obj)]},
    cut at each +slot event (a slot's type byte going from 0)."""
    cur, out = {}, []
    for ln in lines:
        born = set()
        for e in ln.events:
            m = EVENT.match(e)
            if m and m.group(1) == "+":
                born.add(int(m.group(2)))
        for slot in list(cur):
            if slot not in ln.objs or slot in born:
                out.append(cur.pop(slot))
        for slot, o in ln.objs.items():
            if slot not in cur:
                cur[slot] = {"slot": slot, "type": o.type, "variant": o.variant, "first": ln.tick, "states": []}
            cur[slot]["states"].append((ln.tick, o))
            cur[slot]["last"] = ln.tick
    out.extend(cur.values())
    out.sort(key=lambda d: (d["first"], d["slot"]))
    return out


def spawn_records(prog, base=0xDFD8):
    """The spawn list's records read from the program (24 bytes each, to the $FFFF mark)."""
    with open(prog, "rb") as f:
        data = f.read()
    recs, a = [], base
    while True:
        b = data[a:a + 24]
        tx = b[2] << 8 | b[3]
        if tx == 0xFFFF:
            break
        ty = b[4] << 8 | b[5]
        dx, dy = s16(b[6] << 8 | b[7]), s16(b[8] << 8 | b[9])
        recs.append({"n": len(recs), "addr": a, "type": b[0], "variant": b[1], "tx": tx, "ty": ty,
                     "x": tx + dx, "y": ty + dy, "gun": b[10], "b20": b[11], "pal": b[12], "energy": b[13],
                     "delay": b[14] << 8 | b[15], "act": b[16], "list": b[17], "raw": b})
        a += 24
    return recs
