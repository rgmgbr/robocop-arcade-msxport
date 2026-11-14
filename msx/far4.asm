; msx/far4.asm: the fourth far bank (FAR4_BANK: tools/mkrom.py's fourth --far), the set-up bank: code
; that runs once a game or a map (later x_map_set and the per-map palettes: docs/F5_DESIGN.md), mapped
; at A000h while it runs as msx/far.asm's. Its jump table first, in msx/equ.inc's order (mkrom checks
; it).
        include "main_labels.inc"
        org FAR_AT
x_far4:      ret                 ; (FAR_AT: no entry yet)
