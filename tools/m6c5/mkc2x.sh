#!/bin/sh
# mkc2x.sh OUT: tools/m6c2c/c2.tcl with M6c5's two edits (tools/m6c5/k5.tcl): the poll cap $::c5_cap, and the PC and
# A000h's bank (sh_a, 0xF241) at each write-watch line's head.
HERE=$(cd "$(dirname "$0")/../.." && pwd)
sed -e 's/\$::f_k > 20000/$::f_k > $::c5_cap/' \
    -e 's/puts \$::f_ww "\$::f_k \$nm \$why |/puts $::f_ww "$::f_k $nm $why pc [format %04x [reg pc]] bk [debug read memory 0xf241] |/' \
    "$HERE/tools/m6c2c/c2.tcl" > "$1"
grep -c 'c5_cap' "$1"; grep -c 'reg pc' "$1"
