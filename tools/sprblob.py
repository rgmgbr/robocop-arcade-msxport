#!/usr/bin/env python3
"""The sprite blobs' formats in plain Python (stdlib only: the converters, tools/mkrom.py, the checks
and the unit tests share it). Nothing here reads the arcade's data.

RECORDS AND POOL (RoboCop's blob SPR, tools/msxsprites.py FORMAT; the enemies' ENE and EN2,
tools/msxenemies.py). Banks of 8 KiB, counted from the blob's first:
- an index, 3 bytes a picture id: bank, offset (word) of its record;
- a record, none crossing a bank: db n, m; n main entries of 6 bytes in attribute-table order: db dy,
  dx (signed), db bank, dw offset of the sprite's 48 bytes, db link (0: one layer; 80h + t: the A of
  an OR pair, its one-layer version the tail's entry t; 40h: the B of the pair before); m tail
  entries of 5 bytes: db bank, dw offset, db its band's dy (signed), db its rank in the band;
- the pool: 48-byte entries (pattern 32, colour rows 16), each distinct one once, in the order the
  records first use them (a pair's one-layer version, its A, its B), 170 a bank, from the bank after
  the records (SPR and ENE); EN2's pool is tight: it starts at the 16-byte boundary after the last
  record and its entries follow one another, none crossing a bank (an entry's place is always a
  multiple of 16, so each of its three 16-byte parts lies within one 256-byte page: the mirrored
  upload's rule, docs/F5_DESIGN.md 2.2).
pack() lays a blob out from its head and its records exactly as the converters do, so that
pack(head, at, records(blob, at, n)) gives the blob back.

EN2, the enemies of maps 2-7 (docs/F5_DESIGN.md 2.3; tools/msxenemies.py --en2):
- 0000h: ty_ix, 64 bytes: per type $00-$3F the number of its first entry (FFh: none);
- 0040h: word, the picture index's offset; 0042h: word, the entries' count (under 256);
- 0044h: the entries, 7 bytes each: type, pal (the +$13 its pictures carry; FFh: any), gun (0, or 2:
  the bursts' gun pictures of frames 1..frames), flags (bit 0: one facing stored; bit 1: the stored
  facing is the left one, +$14 bit 0 set), frames, first id (word). A type's entries are together,
  its gun-2 entries first, an any-palette entry last among those of its gun; then one byte FFh ends
  the list (no type is FFh: a search past a type's last entry stops there);
- the picture index, the records and the pool as above (the tight pool).
A picture's id: first + (frame - 1) with one facing stored, shown mirrored when the object's facing
is the other one (bit 15 of the engine's DR_PIC, so ids stay under 8000h); first + 2 (frame - 1) +
facing with both. en2_find() is the engine's search (er2).

ROBOCOP'S MAPS 2-7 DELTA (tools/msxsprites.py --m27; the blob beside stage 1's SPR). Maps 2-7 change
only his muzzle flash and the shots: the delta holds what differs and points into stage 1's blob for
the rest. Banks are still counted from stage 1's blob's first bank (SPR_BANK); the delta's first bank
is REL banks after it (SPD_REL: 12 when the delta follows SPR in the ROM):
- its bank 0 is a whole head with stage 1's layout (SPR_LOOK, SPR_BODY and SPR_SHOTS at the same
  offsets): the composition index, an unchanged composition's entry being stage 1's own (bank under
  REL: its record in stage 1's blob), a changed one's pointing into the delta (bank REL or more); the
  lookups (stage 1's, byte for byte); the 18 shot, bullet and grenade sprites in maps 2-7's colours
  (their patterns are stage 1's);
- the changed compositions' records, none crossing a bank, each sprite's (bank, offset) either an
  entry of stage 1's pool or (bank REL or more) one of the delta's;
- the delta's pool: the 48-byte entries stage 1's pool lacks, from a 16-byte boundary, none crossing
  a bank.
The engine's change: where it maps SPR_BANK to read the index (msx/robosprites.asm rec_of) or the
shots' colour rows (msx/bullets.asm eb_colours, sh_colours) it maps the head's bank instead, a RAM
byte holding SPR_BANK in map 1 and SPR_BANK + SPD_REL in maps 2-7; every `add a,SPR_BANK` stays.
delta_apply() rebuilds the whole maps 2-7 set from stage 1's blob and the delta.
"""
from __future__ import annotations

import struct

BANK = 0x2000
ENTRY = 48                      # a pool entry: 32 pattern bytes, 16 colour rows
POOL_PER_BANK = BANK // ENTRY   # 170
SPR_NSHOTS = 18                 # RoboCop's blob: his 5 shots, the 9 bullets, the grenade's 4 (48 bytes each)


def equates(text: str) -> dict[str, int]:
    """A generated .inc file's equates: {name: value} (decimal, or hex as 0NNh)."""
    out = {}
    for line in text.splitlines():
        f = line.split(";", 1)[0].split()
        if len(f) >= 3 and f[0].endswith(":") and f[1].lower() == "equ":
            v = f[2].lower()
            out[f[0][:-1]] = int(v[:-1], 16) if v.endswith("h") else int(v)
    return out


# --- records and pool

def raw_record(blob: bytes, at: int):
    """The record at a blob's offset as stored: (main [(dy, dx, bank, offset, link)], tail [(bank,
    offset, band, rank)])."""
    n, m = blob[at], blob[at + 1]
    main = [struct.unpack_from("<bbBHB", blob, at + 2 + 6 * k) for k in range(n)]
    tail = [struct.unpack_from("<BHbB", blob, at + 2 + 6 * n + 5 * k) for k in range(m)]
    return main, tail


def record_size(rec) -> int:
    return 2 + 6 * len(rec[0]) + 5 * len(rec[1])


def index(blob: bytes, index_at: int, n: int) -> list[tuple[int, int]]:
    """The index's entries: [(bank, offset)]."""
    return [struct.unpack_from("<BH", blob, index_at + 3 * i) for i in range(n)]


def records(blob: bytes, index_at: int, n: int) -> list:
    """Every picture's record with its sprites' bytes in place of their addresses: (main [(dy, dx,
    entry, link)], tail [(entry, band, rank)])."""
    def entry(bank: int, off: int) -> bytes:
        at = bank * BANK + off
        if at + ENTRY > len(blob):
            raise ValueError(f"a pool entry at bank {bank}, offset {off}: past the blob's end")
        return blob[at:at + ENTRY]
    out = []
    for bank, off in index(blob, index_at, n):
        main, tail = raw_record(blob, bank * BANK + off)
        out.append(([(dy, dx, entry(b, o), link) for dy, dx, b, o, link in main],
                    [(entry(b, o), band, rank) for b, o, band, rank in tail]))
    return out


def first_use(recs) -> list[bytes]:
    """The distinct pool entries in the order the records first use them: per main entry, a pair's
    one-layer version before its A (the converters' own order)."""
    seen, order = set(), []
    def use(e: bytes) -> None:
        if len(e) != ENTRY:
            raise ValueError(f"a pool entry of {len(e)} bytes")
        if e not in seen:
            seen.add(e)
            order.append(e)
    for main, tail in recs:
        used = [False] * len(tail)
        for _dy, _dx, e, link in main:
            if link & 0x80:
                t = link & 0x3F
                use(tail[t][0])
                used[t] = True
            use(e)
        if not all(used):
            raise ValueError("a tail entry no pair's A points at")
    return order


def pack(head: bytes, index_at: int, recs, tight: bool = False) -> bytes:
    """A blob: the head with its index filled in, the records after it (none crossing a bank), the pool
    from the next bank on, 170 entries a bank (the converters' layout of SPR and ENE, byte for byte);
    tight (EN2): the pool from the 16-byte boundary after the records, none of its entries crossing a
    bank."""
    order = first_use(recs)
    pos, rec_pos = len(head), []
    for rec in recs:
        size = record_size(rec)
        if pos // BANK != (pos + size - 1) // BANK:
            pos = (pos // BANK + 1) * BANK
        rec_pos.append(pos)
        pos += size
    place = {}                                  # each entry's offset in the blob
    if tight:
        pos = -(-pos // 16) * 16
        for e in order:
            if pos // BANK != (pos + ENTRY - 1) // BANK:
                pos = (pos // BANK + 1) * BANK
            place[e] = pos
            pos += ENTRY
        size = -(-pos // BANK) * BANK
    else:
        pool_bank0 = -(-pos // BANK)
        for i, e in enumerate(order):
            place[e] = (pool_bank0 + i // POOL_PER_BANK) * BANK + (i % POOL_PER_BANK) * ENTRY
        size = (pool_bank0 + -(-len(order) // POOL_PER_BANK)) * BANK
    data = bytearray(size)
    data[:len(head)] = head

    def ref(e: bytes) -> tuple[int, int]:
        return place[e] // BANK, place[e] % BANK
    for i, ((main, tail), at) in enumerate(zip(recs, rec_pos)):
        r = bytearray([len(main), len(tail)])
        for dy, dx, e, link in main:
            r += struct.pack("<bbBHB", dy, dx, *ref(e), link)
        for e, band, rank in tail:
            r += struct.pack("<BHbB", *ref(e), band, rank)
        data[at:at + len(r)] = r
        struct.pack_into("<BH", data, index_at + 3 * i, at // BANK, at % BANK)
    for e, at in place.items():
        data[at:at + ENTRY] = e
    return bytes(data)


# --- EN2

EN2_IX = 64                 # ty_ix's bytes: types $00-$3F
EN2_INDEX_AT = 0x40         # word: the picture index's offset
EN2_COUNT_AT = 0x42         # word: the entries' count
EN2_ENTRIES = 0x44
EN2_ENTRY = 7
ANY_PAL = 0xFF
F_ONE = 1                   # flags: one facing stored
F_LEFT = 2                  # the stored facing is the left one (+$14 bit 0 set)
MAX_ROWS = 14               # an enemy's rows (msx/ram.inc MAXEN)
MAX_TAIL = 8                # its pairs (the engine's en_cut has 8 bits)
MAX_BANDS = 8               # its bands (the budget's tables)
MIRROR_DX = 114             # one facing: a row's dx mirrors to -dx - 14 (msx/budget.asm en_rows: cpl, sub
                            # 13), a signed byte for dx up to this (the wheels' farthest row is at 111)
LINE = 8                    # the VDP's sprites a line
# A picture's rows by type: the pattern slots of the sprite slot that shows it (msx/ram.inc: the
# street's ENE_SLOT0 has 12, the one up high ENE_SLOT1 14: the gunman $02 and whoever falls as him;
# the wheels $06 are one object of 4).
PIC_ROWS = {0x02: 14, 0x06: 4}
PIC_ROWS_DEFAULT = 12
# Boxes (rows less the pairs' Bs) in a band of 16 lines: the budget cuts pairs on a full line, never a
# box, and RoboCop has up to 5 sprites on a line, so 3 is the converter's aim (tools/msxenemies.py
# BOB_CAP); stage 1's approved pictures reach 4 on their widest bands (4 boxes in one of the
# motorcycle's), and maps 2-7's may not pass that.
BAND_BOXES = 4


def en2_pics(entry) -> int:
    """The pictures an entry holds: its frames, twice with both facings."""
    _typ, _pal, _gun, flags, frames, _first = entry
    return frames if flags & F_ONE else 2 * frames


def en2_order(entries) -> list[str]:
    """The faults of an entry list against the format's rules (none: [])."""
    out, seen, done = [], set(), set()
    last = None
    for k, (typ, pal, gun, flags, frames, first) in enumerate(entries):
        where = f"entry {k} (type {typ:02X}, pal {pal}, gun {gun})"
        if not 0 <= typ < EN2_IX:
            out.append(f"{where}: its type is not $00-$3F")
        if gun not in (0, 2):
            out.append(f"{where}: its gun is not 0 or 2")
        if flags & ~(F_ONE | F_LEFT) or (flags & F_LEFT and not flags & F_ONE):
            out.append(f"{where}: flags {flags:02X}")
        if not 1 <= frames <= 255:
            out.append(f"{where}: {frames} frames")
        if not 0 <= first <= 0x7FFF or first + en2_pics(entries[k]) - 1 > 0x7FFF:
            out.append(f"{where}: its ids pass 7FFFh (bit 15 is the mirror's)")
        if (typ, pal, gun) in seen:
            out.append(f"{where}: twice in the list")
        seen.add((typ, pal, gun))
        if last is not None and typ != last[0]:
            done.add(last[0])
        if typ in done:
            out.append(f"{where}: its type's entries are not together")
        if last is not None and typ == last[0]:
            if gun == 2 and last[2] == 0:
                out.append(f"{where}: a gun-2 entry after the type's plain ones")
            if gun == last[2] and last[1] == ANY_PAL:
                out.append(f"{where}: after an any-palette entry of its gun, never reached")
        last = (typ, pal, gun)
    return out


def en2_head(entries, npics: int) -> tuple[bytearray, int]:
    """EN2's head for its entries and npics pictures: (the head, its index's offset)."""
    faults = en2_order(entries)
    if faults:
        raise ValueError("; ".join(faults))
    if len(entries) > 254:
        raise ValueError(f"{len(entries)} entries: ty_ix holds a byte each, FFh none")
    index_at = EN2_ENTRIES + EN2_ENTRY * len(entries) + 1
    head = bytearray(index_at + 3 * npics)
    head[:EN2_IX] = b"\xff" * EN2_IX
    struct.pack_into("<HH", head, EN2_INDEX_AT, index_at, len(entries))
    for k, (typ, pal, gun, flags, frames, first) in enumerate(entries):
        if head[typ] == 0xFF:
            head[typ] = k
        struct.pack_into("<BBBBBH", head, EN2_ENTRIES + EN2_ENTRY * k, typ, pal, gun, flags, frames, first)
    head[index_at - 1] = 0xFF                   # the end mark
    return head, index_at


def en2_pack(entries, recs) -> bytes:
    """The EN2 blob of the entries [(type, pal, gun, flags, frames, first id)] and the pictures'
    records [(main, tail)] in id order."""
    npics = len(recs)
    spans = sorted((e[5], e[5] + en2_pics(e)) for e in entries)
    at = 0
    for a, b in spans:
        if a != at:
            raise ValueError(f"the entries' ids leave {at}-{a - 1} out or overlap there")
        at = b
    if at != npics:
        raise ValueError(f"the entries hold {at} pictures, the records {npics}")
    head, index_at = en2_head(entries, npics)
    return pack(bytes(head), index_at, recs, tight=True)


def en2_entries(blob: bytes) -> tuple[list, int]:
    """A blob's entries and its index's offset."""
    index_at, count = struct.unpack_from("<HH", blob, EN2_INDEX_AT)
    return [struct.unpack_from("<BBBBBH", blob, EN2_ENTRIES + EN2_ENTRY * k) for k in range(count)], index_at


def en2_find(blob: bytes, typ: int, pal: int, gun: int, frame: int, facing: int):
    """The engine's search (er2): the picture of an object of this type, palette (+$13), gun (+$1E),
    frame (1 on) and facing (+$14 bit 0): (its id, 1 when shown mirrored, the entry's number), or
    None when the blob has no picture for it. Read from the blob's bytes as the Z80 reads them."""
    if not 0 <= typ < EN2_IX or blob[typ] == 0xFF:
        return None
    k = blob[typ]
    while True:
        at = EN2_ENTRIES + EN2_ENTRY * k
        etyp, epal, egun, flags, frames, first = struct.unpack_from("<BBBBBH", blob, at)
        if etyp != typ:                         # (the next type's first entry, or the end mark)
            return None
        if epal in (ANY_PAL, pal) and (egun == 0 or (gun == 2 and frame - 1 < frames)):
            if flags & F_ONE:
                return first + frame - 1, (facing & 1) ^ (1 if flags & F_LEFT else 0), k
            return first + 2 * (frame - 1) + (facing & 1), 0, k
        k += 1


def en2_check(blob: bytes) -> list[str]:
    """The faults of an EN2 blob against its format and the engine's limits (none: [])."""
    out = []
    if len(blob) % BANK or len(blob) < BANK:
        return [f"{len(blob)} bytes: not whole banks"]
    entries, index_at = en2_entries(blob)
    out += en2_order(entries)
    if index_at != EN2_ENTRIES + EN2_ENTRY * len(entries) + 1 or blob[index_at - 1] != 0xFF:
        out.append("no end mark between the entries and the index")
    firsts = {}
    for k, e in enumerate(entries):
        firsts.setdefault(e[0], k)
    for t in range(EN2_IX):
        if blob[t] != firsts.get(t, 0xFF):
            out.append(f"ty_ix[{t:02X}] is {blob[t]}, its first entry {firsts.get(t, 0xFF)}")
    if out:
        return out
    npics = max(e[5] + en2_pics(e) for e in entries)
    owner = {}
    for k, e in enumerate(entries):
        for pid in range(e[5], e[5] + en2_pics(e)):
            if pid in owner:
                out.append(f"picture {pid} is in entries {owner[pid]} and {k}")
            owner[pid] = k
    if len(owner) != npics:
        out.append(f"{npics - len(owner)} picture ids below {npics} in no entry")
    banks = len(blob) // BANK
    if index_at + 3 * npics > BANK:
        out.append("the head passes its bank")
        return out
    for pid, (bank, off) in enumerate(index(blob, index_at, npics)):
        typ, _pal, _gun, flags = entries[owner[pid]][:4] if pid in owner else (0xFF, 0, 0, 0)
        where = f"picture {pid} (type {typ:02X})"
        at = bank * BANK + off
        if bank >= banks or off + 2 > BANK:
            out.append(f"{where}: its record is past the blob")
            continue
        main, tail = raw_record(blob, at)
        if off + record_size((main, tail)) > BANK:
            out.append(f"{where}: its record crosses a bank")
            continue
        rows = PIC_ROWS.get(typ, PIC_ROWS_DEFAULT)
        if not 1 <= len(main) <= min(rows, MAX_ROWS):
            out.append(f"{where}: {len(main)} rows, its slot holds {rows}")
        if len(tail) > MAX_TAIL:
            out.append(f"{where}: {len(tail)} pairs, over {MAX_TAIL}")
        bands, prev = [], None                   # (dy, rows, boxes), the entries band by band
        for k, (dy, dx, b, o, link) in enumerate(main):
            if dy != prev:
                if dy in [d for d, _r, _b in bands]:
                    out.append(f"{where}: its band {dy} comes twice")
                bands.append([dy, 0, 0])
                prev = dy
            bands[-1][1] += 1
            bands[-1][2] += link != 0x40
            if link == 0x40 and (k == 0 or not main[k - 1][4] & 0x80 or main[k - 1][:2] != (dy, dx)):
                out.append(f"{where}: row {k} is a pair's B without its A before it")
            if link & 0x80 and (link & 0x3F >= len(tail) or k + 1 >= len(main) or main[k + 1][4] != 0x40):
                out.append(f"{where}: row {k} is a pair's A without its B or its one-layer version")
            if link not in (0, 0x40) and not link & 0x80:
                out.append(f"{where}: row {k}'s link {link:02X}")
            if flags & F_ONE and dx > MIRROR_DX:
                out.append(f"{where}: row {k}'s dx {dx} cannot be mirrored (-dx - 14 passes a signed byte)")
            if b >= banks or o % 16 or o + ENTRY > BANK:
                out.append(f"{where}: row {k}'s sprite at bank {b}, offset {o}")
        for b, o, band, _rank in tail:
            if b >= banks or o % 16 or o + ENTRY > BANK:
                out.append(f"{where}: a one-layer sprite at bank {b}, offset {o}")
            if band not in [d for d, _r, _b in bands]:
                out.append(f"{where}: a one-layer sprite of the band {band} it does not have")
        if len(bands) > MAX_BANDS:
            out.append(f"{where}: {len(bands)} bands, over {MAX_BANDS}")
        for dy, nrows, boxes in bands:
            if nrows > LINE:
                out.append(f"{where}: {nrows} sprites in its band {dy}, the VDP shows {LINE} a line")
            if boxes > BAND_BOXES:
                out.append(f"{where}: {boxes} boxes in its band {dy}, over {BAND_BOXES}")
    return out


# --- RoboCop's maps 2-7 delta

def _spr_checks(base: bytes, other: bytes, n: int, head_len: int, what: str) -> None:
    shots_at = head_len - ENTRY * SPR_NSHOTS
    if base[3 * n:shots_at] != other[3 * n:shots_at]:
        raise ValueError(f"{what}: its lookups are not stage 1's")
    for k in range(SPR_NSHOTS):
        at = shots_at + ENTRY * k
        if base[at:at + 32] != other[at:at + 32]:
            raise ValueError(f"{what}: shot {k}'s pattern is not stage 1's")


def delta_make(base: bytes, full: bytes, n: int, head_len: int, rel: int) -> bytes:
    """The delta that turns stage 1's blob (base) into the maps 2-7 set (full), n compositions each,
    their heads head_len bytes (SPR_SHOTS + 48 x 18), for a delta whose first bank is rel banks after
    stage 1's first."""
    if rel < len(base) // BANK:
        raise ValueError(f"the delta at {rel} banks: inside stage 1's {len(base) // BANK}")
    _spr_checks(base, full, n, head_len, "the maps 2-7 set")
    base_recs, full_recs = records(base, 0, n), records(full, 0, n)
    where = {}                                  # stage 1's pool: entry -> (bank, offset)
    for i, (bank, off) in enumerate(index(base, 0, n)):
        main, tail = raw_record(base, bank * BANK + off)
        for (_dy, _dx, b, o, _l), (_dy2, _dx2, e, _l2) in zip(main, base_recs[i][0]):
            where.setdefault(e, (b, o))
        for (b, o, _band, _rank), (e, _b2, _r2) in zip(tail, base_recs[i][1]):
            where.setdefault(e, (b, o))
    changed = [i for i in range(n) if full_recs[i] != base_recs[i]]
    new = [e for e in first_use([full_recs[i] for i in changed]) if e not in where]
    pos, rec_pos = head_len, {}
    for i in changed:
        size = record_size(full_recs[i])
        if pos // BANK != (pos + size - 1) // BANK:
            pos = (pos // BANK + 1) * BANK
        rec_pos[i] = pos
        pos += size
    pos = -(-pos // 16) * 16                    # the pool: from a 16-byte boundary, none crossing a bank
    for e in new:
        if pos // BANK != (pos + ENTRY - 1) // BANK:
            pos = (pos // BANK + 1) * BANK
        where[e] = (rel + pos // BANK, pos % BANK)
        pos += ENTRY
    banks = -(-pos // BANK)
    if rel + banks > 256:
        raise ValueError(f"the delta's {banks} banks at {rel} pass a byte's bank numbers")
    data = bytearray(banks * BANK)
    data[:head_len] = full[:head_len]
    for e in new:
        b, o = where[e]
        at = (b - rel) * BANK + o
        data[at:at + ENTRY] = e
    base_index = index(base, 0, n)
    for i in range(n):
        if i not in rec_pos:
            struct.pack_into("<BH", data, 3 * i, *base_index[i])
            continue
        at = rec_pos[i]
        main, tail = full_recs[i]
        r = bytearray([len(main), len(tail)])
        for dy, dx, e, link in main:
            r += struct.pack("<bbBHB", dy, dx, *where[e], link)
        for e, band, rank in tail:
            r += struct.pack("<BHbB", *where[e], band, rank)
        data[at:at + len(r)] = r
        struct.pack_into("<BH", data, 3 * i, rel + at // BANK, at % BANK)
    return bytes(data)


def delta_records(base: bytes, delta: bytes, n: int, rel: int) -> tuple[list, list[int]]:
    """Maps 2-7's records read as the engine reads them, stage 1's blob and the delta side by side:
    (every composition's record, the ids whose record is in the delta)."""
    def entry(bank: int, off: int) -> bytes:
        src, at = (delta, (bank - rel) * BANK + off) if bank >= rel else (base, bank * BANK + off)
        if at + ENTRY > len(src):
            raise ValueError(f"a pool entry at bank {bank}, offset {off}: past its blob's end")
        return src[at:at + ENTRY]
    recs, own = [], []
    for i, (bank, off) in enumerate(index(delta, 0, n)):
        if bank >= rel:
            main, tail = raw_record(delta, (bank - rel) * BANK + off)
            own.append(i)
        else:
            main, tail = raw_record(base, bank * BANK + off)
        recs.append(([(dy, dx, entry(b, o), link) for dy, dx, b, o, link in main],
                     [(entry(b, o), band, rank) for b, o, band, rank in tail]))
    return recs, own


def delta_apply(base: bytes, delta: bytes, n: int, head_len: int, rel: int) -> bytes:
    """The whole maps 2-7 set rebuilt from stage 1's blob and the delta."""
    _spr_checks(base, delta, n, head_len, "the delta")
    recs, _own = delta_records(base, delta, n, rel)
    return pack(delta[:head_len], 0, recs)


def pool_where(base: bytes, delta: bytes, n: int, rel: int) -> dict[bytes, tuple[int, int]]:
    """(F7h1) Every pool entry maps 2-7's records use: entry -> (bank, offset), banks counted from stage 1's
    first (stage 1's blob under rel, the delta's from it)."""
    def src(bank: int, off: int):
        return (delta, (bank - rel) * BANK + off) if bank >= rel else (base, bank * BANK + off)
    where = {}
    for bank, off in index(delta, 0, n):
        main, tail = raw_record(*src(bank, off))
        for b, o in [(m[2], m[3]) for m in main] + [(t[0], t[1]) for t in tail]:
            blob, at = src(b, o)
            where.setdefault(bytes(blob[at:at + ENTRY]), (b, o))
    return where


def delta_rebase(delta: bytes, n: int, rel: int, new_rel: int, s3_at: int | None = None,
                 w3_at: int | None = None) -> bytes:
    """The delta for another place in the ROM: its first bank new_rel banks after stage 1's first
    instead of rel (tools/mkrom.py may call this once it has placed the blobs). s3_at (F7h1): the delta's
    banks from it are state 3's heads (tools/msxsprites.py), each an index of n + 3 ids like bank 0's.
    w3_at (F7r): the rifle's head, an index of n ids like bank 0's (state 3's heads end before it); the
    banks after it hold its records and sprites.""" 
    banks = len(delta) // BANK
    if new_rel + banks > 256 or new_rel < 0:
        raise ValueError(f"the delta's {banks} banks at {new_rel} pass a byte's bank numbers")
    data = bytearray(delta)
    done = set()
    s3_end = w3_at if w3_at is not None else banks
    heads = ([(0, n)] + ([(h, n + 3) for h in range(s3_at, s3_end)] if s3_at is not None else [])
             + ([(w3_at, n)] if w3_at is not None else []))
    for h, i, (bank, off) in [(h, i, e) for h, k in heads for i, e in enumerate(index(delta, h * BANK, k))]:
        if bank < rel:
            continue
        data[h * BANK + 3 * i] = bank - rel + new_rel
        at = (bank - rel) * BANK + off
        if at in done:
            continue
        done.add(at)
        main, tail = raw_record(delta, at)
        for k, (_dy, _dx, b, _o, _l) in enumerate(main):
            if b >= rel:
                data[at + 2 + 6 * k + 2] = b - rel + new_rel
        for k, (b, _o, _band, _rank) in enumerate(tail):
            if b >= rel:
                data[at + 2 + 6 * len(main) + 5 * k] = b - rel + new_rel
    return bytes(data)
