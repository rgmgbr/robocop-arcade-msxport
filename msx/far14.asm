; msx/far14.asm: the fourteenth far bank (FAR14_BANK: tools/mkrom.py's fourteenth --far; F7t1e), mapped at A000h while its
; code runs: map 4's types of its own, the room FAR7, FAR8 and FAR11 no longer have for them (FAR11 full at the MSX
; Pico+ rule's 6,144 bytes; FAR7 and FAR8 hold map 2's pieces and boss). Its jump table first, in msx/equ.inc's order
; (mkrom checks it). Its caller: msx/isr.asm mg_w (msx/frame.asm's tick after en_update), which maps it and puts the
; caller's bank back. Nothing here maps A000h; the code ends below B800h (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_mg_tick:   jp x_mg_tick       ; map 4's magnets $21 (msx/magnet.asm)
        include "magnet.asm"
        if $ > 0B800h
        error "msx/far14.asm: code at B800h on (the MSX Pico+ rule)"
        endif
