# M6c2b step 1: the tile cache at 7F (RAM dump), the tiles the 7F band and lift 2's ride need (stage6.map), and the
# ring under each robot's walk against a tile-only picture (VRAM dump, stage6.til)
import sys
W, C = sys.argv[1], sys.argv[2]
ram = open(f"{W}/h/h_pre_ram.bin", "rb").read()      # C000h-FFFFh
vram = open(f"{W}/h/h_pre_vram.bin", "rb").read()
m = open(f"{C}/stage6.map", "rb").read(); til = open(f"{C}/stage6.til", "rb").read()
cells = [m[i] | m[i+1] << 8 for i in range(0, len(m), 2)]
COLS = 32; ROWS = len(cells) // COLS
r = lambda a: ram[a - 0xC000]
TS = 255; tc_slot = 0xD100; tc_tile = tc_slot + 512; tc_ref = tc_tile + 2 * TS
tiles = [r(tc_tile + 2*s) | r(tc_tile + 2*s + 1) << 8 for s in range(TS)]
refs = [r(tc_ref + s) for s in range(TS)]
held = [s for s in range(TS) if refs[s] == 2]; empty = [s for s in range(TS) if tiles[s] == 0xFFFF and refs[s] != 2]
print(f"map {ROWS} rows x {COLS} cols, {len(til)//128} tiles; slots: {TS}, held {len(held)} ({held[0] if held else '-'}..{held[-1] if held else '-'}), empty {len(empty)}, with a tile {TS-len(held)-len(empty)}")
need = lambda r0, r1: set(cells[r * COLS + c] for r in range(r0, r1) for c in range(COLS))
n7 = need(0, 16); n76 = need(0, 32); n7all = need(0, 40)
print(f"distinct tiles: 7F band (map rows 0-15) {len(n7)}; rows 0-31 (7F + lift 2's ride to 6F) {len(n76)}; rows 0-39 {len(n7all)}")
inc = set(t for t in tiles if t != 0xFFFF)
print(f"cache at 7F holds {len(inc)} tiles; of the ride's {len(n76)}: {len(n76 & inc)} in it")
cage_slots = [ (656 - 512)//16 * 16 + c for rr in range(7) for c in range(9)]
cage_slots = [((656 - 512)//16 + rr) * 16 + c for rr in range(7) for c in range(9)]
print("cage area slots held?", sum(1 for s in cage_slots if s < TS and refs[s] == 2), "of", len(cage_slots))
print("spare (I) = slots usable by the cache", TS - len(held), "- the ride's tiles", len(n76), "=", TS - len(held) - len(n76))
# the ring under the walks: V9958 ring x = world x - 256 (pages 0-1 side by side), ring line = world y - 256
def ring(x, y):
    page = x // 256; b = vram[page * 32768 + y * 128 + (x % 256) // 2]
    return b >> 4 if x % 2 == 0 else b & 15
def tilepix(wx, wy):
    mx, my = wx - 256, wy - 256; t = cells[(my // 16) * COLS + mx // 16]
    b = til[t * 128 + (my % 16) * 8 + (mx % 16) // 2]
    return b >> 4 if mx % 2 == 0 else b & 15
for name, x0, x1 in (("$2C", 287 - 56, 431 + 56), ("$2A", 591 - 56, min(735 + 56, 767))):
    diff = {}
    for wy in range(480 - 100, 481):
        for wx in range(x0, x1 + 1):
            if ring(wx - 256, wy - 256) != tilepix(wx, wy):
                diff.setdefault(wx // 16 * 16, set()).add(wy // 16 * 16)
    tot = sum(len(v) for v in diff.values())
    print(f"{name} walk box x {x0}-{x1}, y 380-480: cells (16 x 16) differing from tiles: {tot}")
    for cx in sorted(diff): print(f"   x {cx}-{cx+15}: y {sorted(diff[cx])}")
