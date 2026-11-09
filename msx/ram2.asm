; msx/ram2.asm: the code run from RAM, at RAM2_AT up to RAM2_END (msx/equ.inc): the room the fixed code
; banks (16 KiB, full) no longer have. tools/mkrom.py assembles it after msx/game.asm, with that build's
; labels (main_labels.inc), into the ROM bank RAM2_BANK; game.asm's init copies it to RAM2_AT. Its entry
; points are the jump table below, in the order msx/equ.inc names them (mkrom checks: j_NAME at NAME).

        include "main_labels.inc"

        org RAM2_AT
j_cr_init:   jp x_cr_init
j_cr_tick:   jp x_cr_tick
j_cr_feed:   jp x_cr_feed
j_cr_move:   jp x_cr_move
j_cr_airx:   jp x_cr_airx
j_cr_land:   jp x_cr_land

        include "crates.asm"

x_end:
