; msx/far4.asm: the fourth far bank (FAR4_BANK: tools/mkrom.py's fourth --far), the set-up bank: code
; that runs once a game or a map (later x_map_set and the per-map palettes: docs/F5_DESIGN.md), mapped
; at A000h while it runs as msx/far.asm's. Its jump table first, in msx/equ.inc's order (mkrom checks
; it).
        include "main_labels.inc"
        org FAR_AT
j_scr_init:  jp screen_init       ; (x_game_init, FAR2, through the fixed code's far4_go: msx/isr.asm)
j_spr_init:  jp sprites_init
        include "scrinit_far.asm"   ; (the screen's set-up, FAR2's until room r1)
        include "sprinit_far.asm"   ; (the sprite tables, FAR2's until room r1)
