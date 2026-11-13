#!/bin/sh
# labrom.sh OUTDIR NAME [MAKEVAR=VALUE ...]: a lab ROM, OUTDIR/game_NAME.rom, without touching build/rom.
#
# Runs the ROM step only (tools/spawnlist.py and tools/mkrom.py, as `make -n rom` prints them) from the
# checkout this script is in, a git worktree included. The converters' outputs (conv/, arcade/) come
# from LABROM_BUILD, by default the main checkout's build/ (the first entry of `git worktree list`).
# Everything the step writes goes to OUTDIR: the ROM, its .labels and .bin files, and the generated
# includes (rom.inc, stages.inc, camlocks.inc, lifts.inc, main_labels.inc, spawn<N>.inc and .bin), so
# two checkouts can build at the same time, each into its own OUTDIR.
#
#   tools/labrom.sh build/m2/room/rom a1 TAG=93            the product's options, tag TEST93
#   tools/labrom.sh /abs/out ctl TAG=93 CAD=1,8,5,1        any of the Makefile's rom variables
#   LABROM_BUILD=/abs/scratch/build tools/labrom.sh ...    converters' outputs from another build tree
#
# The converters are not run: change a converter, run it into a build tree of your own and point
# LABROM_BUILD there. The build tree is reached through the link .labbuild in the checkout (made here,
# listed in the repository's info/exclude): the Makefile's recipes do not quote paths, and this
# project's own path has spaces. Prints mkrom's summary line and the ROM's SHA-256; exit 1 on failure.
set -e
if [ $# -lt 2 ]; then
    echo "usage: tools/labrom.sh OUTDIR NAME [MAKEVAR=VALUE ...]" >&2
    exit 2
fi
HERE=$(cd "$(dirname "$0")/.." && pwd)
OUT=$1
NAME=$2
shift 2
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
cd "$HERE"
if [ -z "$LABROM_BUILD" ]; then
    MAIN=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
    LABROM_BUILD="$MAIN/build"
fi
if [ ! -d "$LABROM_BUILD/conv" ]; then
    echo "labrom.sh: no conv/ in $LABROM_BUILD" >&2
    exit 1
fi
rm -f .labbuild
ln -s "$LABROM_BUILD" .labbuild
EXCL=$(git rev-parse --git-path info/exclude)
grep -qx '/.labbuild' "$EXCL" 2>/dev/null || echo '/.labbuild' >> "$EXCL"
# the spawn lists mkrom takes as they are (it makes none of its own): the build tree's
for f in .labbuild/rom/spawn*.inc .labbuild/rom/spawn*.bin; do
    [ -f "$f" ] && cp "$f" "$OUT/"
done
make -n rom BUILD=.labbuild "$@" 2>/dev/null \
    | sed -e ':a' -e '/\\$/N; s/\\\n//; ta' \
    | grep -E 'tools/(spawnlist|mkrom)\.py' > "$OUT/labrom_cmds.txt"
if ! grep -q 'tools/mkrom.py' "$OUT/labrom_cmds.txt"; then
    echo "labrom.sh: make -n rom printed no mkrom step" >&2
    exit 1
fi
# every path under the build tree's rom/ goes to OUTDIR; the ROM's own name becomes game_NAME.rom
python3 - "$OUT/labrom_cmds.txt" ".labbuild/rom/" "$OUT/" "$NAME" <<'EOF' > "$OUT/labrom_run.sh"
import re
import shlex
import sys

cmds, rom_dir, out_dir, name = sys.argv[1:5]
print("set -e")
for line in open(cmds):
    new = []
    for w in shlex.split(line):
        if rom_dir in w:
            w = w.replace(rom_dir, out_dir)
            w = re.sub(r"game(_test\d+)?(_cheat)?\.rom$", "game_%s.rom" % name, w)
        new.append(w)
    print(" ".join(shlex.quote(w) for w in new))
EOF
sh "$OUT/labrom_run.sh" > "$OUT/labrom_$NAME.log" 2>&1 || {
    tail -5 "$OUT/labrom_$NAME.log" >&2
    exit 1
}
tail -1 "$OUT/labrom_$NAME.log" | cut -c1-200
shasum -a 256 "$OUT/game_$NAME.rom"
